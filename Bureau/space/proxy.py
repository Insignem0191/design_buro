"""Черновой бокс из JSON, X=ширина, Y=глубина, Z=высота. Входные размеры в мм.

./Bureau/blender --background --python-exit-code 1 --python Bureau/space/proxy.py \
    -- products.json --sku SAMPLE --out draft.blend
"""
import argparse
import json
import math
import os
from pathlib import Path
import sys
import tempfile


AXES = ["width", "depth", "height"]
STATES = ("draft", "review")
WARNING = "ПРОВЕРИТЬ"


def unique_fields(pairs):
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("Повтор поля JSON")
    return data


def text(value, field):
    if (not isinstance(value, str) or not value.isprintable()
            or value.strip().casefold() in {"", "-", "—", "?", "null", "unknown", "неизвестно", "n/a"}):
        raise ValueError(f"Уточните поле {field}")
    return value.strip()


def select_card(path, sku):
    sku = text(sku, "sku")
    data = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_fields)
    if not isinstance(data, dict) or not isinstance(data.get("items"), list):
        raise ValueError("Ожидается объект JSON со списком items")
    if data.get("status", "draft") not in STATES or data.get("issues"):
        raise ValueError("Файл заблокирован или содержит нерешённые замечания")
    catalog = {}
    for entry in data["items"]:
        if not isinstance(entry, dict):
            raise ValueError("Неизвестный формат записи items")
        key = text(entry.get("sku"), "sku")
        if key in catalog:
            raise ValueError(f"Повтор SKU {key}")
        catalog[key] = entry
    if sku not in catalog:
        raise ValueError(f"Нет SKU {sku}")
    item = catalog[sku]
    if item.get("status") not in STATES or item.get("issues"):
        raise ValueError("Нужна карточка draft или review без нерешённых замечаний")
    if any(record.get("size_order", AXES) != AXES for record in (data, item)):
        raise ValueError("Ожидается порядок width, depth, height")
    size = item.get("size_mm")
    if (not isinstance(size, list) or len(size) != 3 or
            not all(type(v) in (float, int) and v > 0 and math.isfinite(v) for v in size)):
        raise ValueError("Нужны три конечных положительных числа в size_mm")
    variant = item.get("variant")
    if isinstance(variant, dict) and variant:
        values = {text(k, "variant"): text(v, "variant") for k, v in variant.items()}
        variant = json.dumps(values, ensure_ascii=False, sort_keys=True)
    else:
        variant = text(variant, "variant")
    return dict(sku=sku, size_mm=[float(v) for v in size], variant=variant,
                source=text(item.get("source"), "source"), status=item["status"])


def make_scene(bpy, card):
    # Called only in the clean, unsaved background session guarded in main().
    scene = bpy.context.scene
    # Never reset the extension manager. The two Mac profiles share Bonsai.
    if not set(bpy.data.objects.keys()).issubset({"Cube", "Camera", "Light"}) or len(bpy.data.scenes)!=1:
        raise RuntimeError("Нужна новая стандартная сцена")
    for starter in list(bpy.data.objects):
        bpy.data.objects.remove(starter, do_unlink=True)
    scene.name = "Габариты · " + WARNING
    units = scene.unit_settings
    units.system = "METRIC"
    units.scale_length = 1.0
    units.length_unit = "MILLIMETERS"
    collection = bpy.data.collections.new("Черновики · " + WARNING)
    scene.collection.children.link(collection)
    label = WARNING + " · " + card["sku"]
    w, d, h = (n / 1000 for n in card["size_mm"])
    x, y = w / 2, d / 2
    verts = [(a, b, z) for z in (0, h) for a, b in ((-x, -y), (x, -y), (x, y), (-x, y))]
    faces = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5),
             (2, 3, 7, 6), (3, 0, 4, 7)]
    mesh = bpy.data.meshes.new(label)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    uv = mesh.uv_layers.new(name="UVMap")
    for face in mesh.polygons:
        row, col = divmod(face.index, 3)
        for loop, (u, v) in zip(face.loop_indices, ((0, 0), (1, 0), (1, 1), (0, 1))):
            uv.data[loop].uv = ((col + .04 + u * .92) / 3, (row + .04 + v * .92) / 2)
    obj = bpy.data.objects.new(label, mesh)
    collection.objects.link(obj)
    obj.show_name = True
    obj.color = (1.0, .32, .03, 1.0)
    material = bpy.data.materials.new("Черновой габарит · " + WARNING)
    material.diffuse_color = obj.color
    if material.node_tree:
        for node in material.node_tree.nodes:
            if node.type == "BSDF_PRINCIPLED":
                node.inputs["Base Color"].default_value = obj.color
    mesh.materials.append(material)
    for key, value in card.items():
        obj[key] = value
    obj["warning"] = WARNING
    obj["requires_confirmation"] = True
    obj["is_proxy"] = True
    obj["axes"] = "X=width, Y=depth, Z=height (mm)"
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.context.view_layer.update()
    if any(actual <= 0 or not math.isclose(actual * 1000, expected, rel_tol=1e-6)
           for actual, expected in zip(obj.dimensions, card["size_mm"])):
        raise ValueError("Габариты сетки расходятся с карточкой")


def main():
    import bpy
    if not bpy.app.background or bpy.data.filepath or bpy.data.is_dirty:
        raise RuntimeError("Нужен новый фоновый процесс без открытого проекта")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--sku", required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    dest = args.out.absolute()
    if dest.suffix != ".blend" or dest.is_symlink() or dest.exists():
        raise ValueError("Укажите новое имя файла .blend")
    card = select_card(args.input, args.sku)
    make_scene(bpy, card)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        staged = Path(tmp) / "proxy.blend"
        if bpy.ops.wm.save_as_mainfile(filepath=str(staged), copy=True) != {"FINISHED"}:
            raise OSError("Не удалось сохранить сцену")
        if not staged.stat().st_size:
            raise OSError("Blender сохранил пустой файл")
        # A concurrent creator or a dangling symlink must never be overwritten.
        os.link(staged, dest)
    print(json.dumps({"out": str(dest), "sku": card["sku"], "size_mm": card["size_mm"],
                      "warning": WARNING, "blender": bpy.app.version_string}, ensure_ascii=False))


if __name__ == "__main__":
    main()
