"""Локальная проверка мебели в IFC. XYZ модели в миллиметрах, Z направлена вверх.

Запуск из корня бюро:
.buro/env/bin/python -IB Bureau/space/measure_ifc.py item.ifc --out report.json

--expected-mm X Y Z применяется к каждой позиции в её текущей ориентации.
--pivot-mm X Y задаёт единую вертикальную ось в мировых координатах модели.
Без неё берём для каждой позиции центр XY-габаритов верхней детали. При
одинаковой верхней отметке выбираем наибольшую площадь XY-габаритов.
Это гипотеза о повороте всей мебели на месте, а не расчёт кинематики частей.
Выход 0 — в пределах допуска, 1 — расхождение, 2 — недостаточно данных
или ошибка. Без --expected-mm измерения доступны, сравнение заблокировано.
"""
import argparse
import json
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from geometry import digest, compare_extent

import ifcopenshell
import ifcopenshell.geom as geom
from ifcopenshell.util import element, shape, unit
import numpy as np


def identity(obj):
    return dict(step_id=obj.id(), global_id=obj.GlobalId, ifc_class=obj.is_a(), name=obj.Name)


def body_representation(obj, placed):
    if placed:
        reps = obj.Representation.Representations if obj.Representation else ()
    else:
        reps = [m.MappedRepresentation for m in obj.RepresentationMaps or ()]
    bodies = [rep for rep in reps if rep.RepresentationIdentifier == "Body"]
    if len(bodies) != 1:
        raise ValueError(f"Нужно одно представление Body, найдено {len(bodies)}")
    return bodies[0]


def body_items(rep, path=()):
    """Unwrap mapped representations to audit individual triangulated items."""
    if rep.id() in path or len(path) >= 64 or not rep.Items:
        raise ValueError("Циклическая, слишком глубокая или пустая карта геометрии")
    ids = set()
    for item in rep.Items:
        if item.is_a("IfcMappedItem"):
            ids.update(body_items(item.MappingSource.MappedRepresentation, path + (rep.id(),)))
        else:
            ids.add(item.id())
    return ids


def bounds(points):
    low, high = points.min(axis=0), points.max(axis=0)
    return dict(min_mm=low.round(6).tolist(), max_mm=high.round(6).tolist(),
                size_mm=(high - low).round(6).tolist())


def rotation(points, parts, pivot):
    if pivot is None:
        # Compare elevations at the reported precision so floating point noise
        # does not change which of two coplanar top parts supplies the pivot.
        upper = max(parts, key=lambda p: (p["max_mm"][2], p["size_mm"][0] * p["size_mm"][1],
                                          -p["item_id"]))
        pivot = [(a + b) / 2 for a, b in zip(upper["min_mm"][:2], upper["max_mm"][:2])]
        item_id = upper["item_id"]
        method = "Гипотеза — центр XY-габаритов верхней детали, при равном Z выбрана наибольшая площадь габаритов"
    else:
        item_id = None
        method = "Ось задана пользователем в мировых XY модели"
    # A closed disk is convex. If all vertices fit, every triangular face fits
    # at every angle around this vertical axis. Round the diameter outwards.
    radius = np.hypot(points[:, 0] - pivot[0], points[:, 1] - pivot[1]).max()
    return dict(method=method, pivot_item_id=item_id, pivot_xy_mm=pivot,
                diameter_mm=math.ceil(2 * float(radius) * 1000) / 1000,
                basis="Полный оборот сетки вокруг вертикали. Без запаса на зазоры и погрешность изготовления.")


def measure(obj, placed, settings, expected, tolerance, pivot):
    result = dict(**identity(obj), frame="world" if placed else "type_local",
                  status="blocked", issues=[], parts=[])
    try:
        if placed:
            linked = element.get_type(obj)
            result["type"] = identity(linked) if linked else None
            if not obj.ObjectPlacement:
                result["frame"] = "unplaced"
                result["issues"].append("Не задана привязка экземпляра")
        else:
            result["issues"].append("Тип без экземпляра. Габариты только в локальных осях карты типа")
        if not obj.GlobalId:
            result["issues"].append("Отсутствует GlobalId")
        rep = body_representation(obj, placed)
        declared = body_items(rep)
        # Hold the owner alive while NumPy arrays view the IfcOpenShell buffers.
        owner = geom.create_shape(settings, obj, repr=rep) if placed else geom.create_shape(settings, rep)
        mesh = owner.geometry if placed else owner
        xyz = shape.get_vertices(mesh) * 1000.0  # IfcOpenShell outputs SI with convert-back-units=False.
        faces = shape.get_faces(mesh)
        ids = shape.get_faces_representation_item_ids(mesh)
        if (len(faces) == 0 or len(faces) != len(ids) or not np.isfinite(xyz).all()
                or faces.min() < 0 or faces.max() >= len(xyz) or ids.min() <= 0):
            raise ValueError("Пустая сетка, некорректные координаты или неполные item_ids")
        found = set(map(int, np.unique(ids)))
        if found != declared:
            raise ValueError(f"Не совпадают элементы Body и сетки — {sorted(declared ^ found)}")
        for item_id in sorted(found):
            triangles = faces[ids == item_id]
            pts = xyz[np.unique(triangles)]
            result["parts"].append(dict(item_id=item_id, triangles=len(triangles), **bounds(pts)))
        points = xyz[np.unique(faces)]
        if np.any(np.ptp(points, axis=0) <= 0):
            raise ValueError("Геометрия не имеет положительных размеров по трём осям")
        result.update(bounds(points), triangles=len(faces), vertices=len(points))
        if placed and not result["issues"]:
            result["rotation"] = rotation(points, result["parts"], pivot)
            comparison = compare_extent(np.ptp(points, axis=0).tolist(), expected, tolerance)
            result["comparison"] = comparison
            if comparison["status"] == "incomplete":
                result["issues"].append("Нет независимых ожидаемых габаритов XYZ для сравнения")
            else:
                result["status"] = comparison["status"]
    except (ifcopenshell.Error, RuntimeError, ValueError, TypeError, IndexError, AttributeError, OverflowError) as exc:
        result["issues"].append(str(exc))
    return result


def inspect_ifc(path, expected, tolerance, pivot):
    report = dict(file=path.name, sha256=digest(path), ifcopenshell=ifcopenshell.version,
                  unit="mm", expected_mm=expected, tolerance_mm=tolerance,
                  status="blocked", installation_approved=False, issues=[], items=[])
    try:
        model = ifcopenshell.open(str(path))
        report["schema"] = model.schema
        projects = model.by_type("IfcProject")
        units = projects[0].UnitsInContext if len(projects) == 1 else None
        if not units or sum(getattr(u, "UnitType", None) == "LENGTHUNIT" for u in units.Units) != 1:
            raise ValueError("Нет однозначного проекта с единицами длины")
        scale = unit.calculate_unit_scale(model)
        if not math.isfinite(scale) or scale <= 0:
            raise ValueError("Некорректная единица длины IFC")
        report["source_unit_to_m"] = scale
        settings = geom.settings()
        settings.set("use-world-coords", True)
        settings.set("convert-back-units", False)
        # by_type includes subclasses (IfcFurniture in IFC4, IfcFurnitureType in IFC2x3/4).
        instances = model.by_type("IfcFurnishingElement")
        linked_ids = {t.id() for obj in instances if (t := element.get_type(obj))}
        standalone = [t for t in model.by_type("IfcFurnishingElementType") if t.id() not in linked_ids]
        for objects, placed in ((instances, True), (standalone, False)):
            for obj in sorted(objects, key=lambda o: o.id()):
                report["items"].append(measure(obj, placed, settings, expected, tolerance, pivot))
        items = report["items"]
        if not items:
            raise ValueError("Не найдена мебель или типы мебели IFC")
        if len({item["global_id"] for item in items}) != len(items):
            raise ValueError("Совпадают GlobalId разных записей")
        if digest(path) != report["sha256"]:
            raise ValueError("Файл изменился во время проверки")
        statuses = {item["status"] for item in items}
        if "blocked" not in statuses:
            report["status"] = "discrepancy" if "discrepancy" in statuses else "within_tolerance"
    except (ifcopenshell.Error, OSError, RuntimeError, ValueError, TypeError, IndexError, AttributeError) as exc:
        report["issues"].append(str(exc))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("ifc", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--expected-mm", nargs=3, type=float, metavar=("X", "Y", "Z"))
    parser.add_argument("--tolerance-mm", type=float, default=0.0)
    parser.add_argument("--pivot-mm", nargs=2, type=float, metavar=("X", "Y"))
    args = parser.parse_args()
    if args.ifc.suffix.lower() != ".ifc" or not args.ifc.is_file():
        parser.error("Нужен локальный файл .ifc")
    if args.out.suffix.lower() != ".json" or args.out.is_symlink() or (
            args.out.exists() and args.ifc.samefile(args.out)):
        parser.error("Нужен отдельный выходной файл .json")
    if not math.isfinite(args.tolerance_mm) or args.tolerance_mm < 0:
        parser.error("Допуск должен быть конечным и неотрицательным")
    if args.expected_mm and not all(math.isfinite(v) and v > 0 for v in args.expected_mm):
        parser.error("Ожидаемые размеры должны быть конечными и положительными")
    if args.pivot_mm and not all(math.isfinite(v) for v in args.pivot_mm):
        parser.error("Нужны конечные координаты оси поворота")
    report = inspect_ifc(args.ifc, args.expected_mm or [None] * 3, args.tolerance_mm, args.pivot_mm)
    raw = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(raw + "\n", encoding="utf-8")
    print(f"{report['status']} — позиций {len(report['items'])}. {args.out}")
    return {"within_tolerance": 0, "discrepancy": 1, "blocked": 2}[report["status"]]


if __name__ == "__main__":
    sys.exit(main())
