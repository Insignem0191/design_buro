"""Read the six model-space plans of the Options classroom DXF. No source writes."""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[2] /
                    ".buro/extensions/.local/lib/python3.13/site-packages"))
from shapely.geometry import LineString, Point, Polygon, box


def require(condition, message):
    if not condition:
        raise ValueError(message)


def entities(path):
    """Read group codes in this flat UTF-8 export. Never expand external references."""
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    require(len(lines) % 2 == 0, "Оборванная пара кодов DXF")
    pairs = list(zip(map(int, lines[::2]), lines[1::2]))
    unit = pairs.index((9, "$INSUNITS"))
    require(pairs[unit + 1] == (70, "4"), "Требуются миллиметры в $INSUNITS")
    start = pairs.index((2, "ENTITIES")) + 1
    end = pairs.index((0, "ENDSEC"), start)
    indices = [i for i in range(start, end) if pairs[i][0] == 0] + [end]
    for i, j in zip(indices, indices[1:]):
        row = pairs[i:j]
        d = dict(row)
        if int(d.get(67, 0)):
            continue
        kind = d[0]
        if kind == "TEXT":
            yield "TEXT", d[1]
            continue
        if d.get(8) not in {"WALL", "OPEN", "FINISH", "ROUTE", "JOINERY",
                             "FURN", "ABOVE", "DIM", "SWING"}:
            continue
        pts = [(float(x), float(y)) for x, y in zip(
            (v for k, v in row if k == 10), (v for k, v in row if k == 20), strict=True)]
        if kind == "LINE":
            shape = LineString([pts[0], (float(d[11]), float(d[21]))])
        elif kind == "LWPOLYLINE":
            require(not any(k == 42 and float(v) for k, v in row), "Дуги в полилинии не поддержаны")
            shape = Polygon(pts) if int(d[70]) & 1 else LineString(pts)
        elif kind == "CIRCLE":
            shape = Point(pts[0]).buffer(float(d[40]), quad_segs=64)
        else:
            raise ValueError(f"Неизвестный тип {kind} на слое {d[8]}")
        require(shape.is_valid, f"Неверная геометрия на строке {i * 2 + 1}")
        yield d[8], shape


def plans(path):
    """The exporter emits one group after each title, followed by the base plan."""
    groups = {}
    current = None
    for layer, value in entities(path):
        if layer == "TEXT":
            match = re.fullmatch(r"Вариант\s+(\d+)\s+(День|Ночь)", value.strip())
            if match:
                key = match.groups()
                require(key not in groups, f"Повтор заголовка {key}")
                current = groups[key] = {}
            elif value.startswith("Учебные размеры"):
                break
        elif current is not None:
            current.setdefault(layer, []).append(value)
    require(set(groups) == {(i, state) for i in ("01", "02", "03")
                            for state in ("День", "Ночь")}, "Ожидаются три пары планов")
    return groups


def width(g):
    return g.bounds[2] - g.bounds[0]


def height(g):
    return g.bounds[3] - g.bounds[1]


def mm(x):
    return round(x + 0.0, 2)


def one(items, name):
    items = list(items)
    require(len(items) == 1, f"Неоднозначная геометрия — {name}, найдено {len(items)}")
    return items[0]


def inspect(g):
    # Derive the frame from the two full-height side walls, independently of labels.
    walls = sorted((p for p in g["WALL"] if height(p) > 5 * width(p)),
                   key=lambda p: p.bounds[0])
    require(len(walls) == 2, "Ожидаются две боковые стены")
    left, right = walls
    _, y0, x0, y1 = left.bounds
    x1 = right.bounds[0]
    w, h = x1 - x0, y1 - y0
    require(0 < w < h, "Проверьте ориентацию плана")
    jambs = sorted((p for p in g["OPEN"] if p.area and p.bounds[3] <= y0),
                   key=lambda p: p.bounds[0])
    require(len(jambs) == 2, "Ожидаются две стойки проёма")
    opening = jambs[1].bounds[2] - jambs[0].bounds[0]
    sill = one((p for p in g["OPEN"] if width(p) > w / 2 and p.area), "подоконник")
    sheer = one((p for p in g["FINISH"] if width(p) > w / 2 and not height(p)), "тюль")
    routes = sorted((p for p in g["ROUTE"] if height(p) > h / 2),
                    key=lambda p: p.bounds[0])
    require(len(routes) == 3, "Ожидаются две границы и ось ROUTE")
    a, axis, b = routes
    diameter = b.bounds[0] - a.bounds[0]
    radius = diameter / 2
    require(diameter > 0 and abs(axis.bounds[0] - a.bounds[0] - radius) < 1,
            "Проверьте ширину и ось ROUTE")
    # Keep both rounded ends of the disk inside the room for the interior test.
    interior = axis.intersection(box(x0, y0 + radius, x1, sheer.bounds[1] - radius))
    require(interior.length > 0, "Нет внутреннего участка ROUTE")
    furniture = [p for p in g["FURN"] if p.area]
    sofa = max(furniture, key=lambda p: p.area)
    right_items = [p for p in g["JOINERY"] + furniture
                   if p.bounds[0] > x0 + w * .75 and p.bounds[1] < sofa.bounds[3]
                   and p.bounds[3] > sofa.bounds[1]]
    obstacle = min(right_items, key=lambda p: p.bounds[0], default=right)
    limit = obstacle.bounds[0]
    target = "стена" if obstacle is right else "полка" if obstacle in g["JOINERY"] else "ТВ"
    # Identify a round table by its circularity, including the night outline on ABOVE.
    circles = [p for p in furniture + g.get("ABOVE", [])
               if p.area and width(p) > w * .10 and abs(width(p) - height(p)) < 1
               and len(p.exterior.coords) > 60 and abs(p.area / width(p)**2 - .7854) < .002]
    table = max(circles, key=width, default=None)
    west = sofa.bounds[2]
    if table is not None and table.bounds[2] > west and sofa.bounds[1] < table.centroid.y < sofa.bounds[3]:
        west = table.bounds[2]
    dim = one((p for p in g["DIM"] if not height(p) and width(p) > w * .15
               and p.bounds[2] > x0 + .9 * w and sofa.bounds[1] < p.bounds[1] < sofa.bounds[3]),
              "размер напротив дивана")
    chair = one((p for p in furniture if .12 * w < width(p) < .24 * w
                 and abs(width(p) - height(p)) < 1 and p.bounds[3] < sofa.bounds[1]
                 and p.area > .85 * width(p)**2), "кресло")
    # The route test uses actual footprints, including the chair's indicated retreat.
    hard = walls + g["JOINERY"] + furniture + [sill]
    hard += [p for p in g.get("SWING", []) if p.area]
    hard += [p for p in g["FINISH"] if width(p) == 0]
    return {
        "room": [mm(w), mm(h)], "opening": mm(opening),
        "between_jambs": mm(jambs[0].distance(jambs[1])),
        "template": mm(diameter), "inner_margin": mm(min(interior.distance(p) for p in hard) - radius),
        "start_margin": mm(min(axis.distance(p) for p in jambs) - radius),
        "sill_margin": mm(axis.distance(sill) - radius),
        "sheer_margin": mm(axis.distance(sheer) - radius),
        "gap_to": target, "gap": mm(limit - west), "dimension_line": mm(width(dim)),
        "left_delta": mm(dim.bounds[0] - west), "right_delta": mm(limit - dim.bounds[2]),
        "m5_circle": None if table is None else mm(width(table)),
        "chair_center": [mm(chair.centroid.x - x0), mm(chair.centroid.y - y0)],
    }


def analyze(path):
    groups = plans(path)
    rows = []
    for i in ("01", "02", "03"):
        day, night = (inspect(groups[i, s]) for s in ("День", "Ночь"))
        rows.append({"variant": i, "day": day, "night": night,
                     "chair_shift": [mm(y - x) for x, y in zip(day["chair_center"], night["chair_center"])],
                     "circle_changed": day["m5_circle"] != night["m5_circle"]})
    return {"source": path.name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "units": "mm", "variants": rows,
            "scope": "Учебный DXF. Проверка проекций в плане без высот, человека, открытого полотна и механизма."}


def markdown(data):
    lines = ["# Проверка трёх расстановок по DXF", "", data["scope"], "",
             "Размеры в мм. Зазор измерен между крайними проекциями у дивана. "
             "В столбце DIM приведена длина размерной линии.", "",
             "| Вариант | До чего | Зазор | DIM | Запас по радиусу внутри | Круг М5, Ø |",
             "|---|---|---:|---:|---:|---:|"]
    notes = []
    doors = set()
    for item in data["variants"]:
        i = item["variant"]
        for key, name in (("day", "день"), ("night", "ночь")):
            s = item[key]
            diameter = s["m5_circle"]
            label = "—" if diameter is None else f"{diameter:g}"
            lines.append(f"| {i} · {name} | {s['gap_to']} | {s['gap']:g} | {s['dimension_line']:g} | "
                         f"{s['inner_margin']:g} | {label} |")
            if s["left_delta"] or s["right_delta"]:
                notes.append(f"- {i}, {name}. Отступы концов DIM от контуров слева и справа "
                             f"{s['left_delta']:g} и {s['right_delta']:g}. Уточнить границу отделки.")
            doors.add((s["opening"], s["between_jambs"], s["template"]))
        if item["circle_changed"]:
            notes.append(f"- {i}. Контуры М5 различаются. Сверить диаметр изделия и резерв для хранения.")
        dx, dy = item["chair_shift"]
        if dx or dy:
            notes.append(f"- {i}. Центр кресла между состояниями смещён по X на {dx:g}, по Y на {dy:g}. "
                         "Промежуточный манёвр требует отдельной проверки.")
    lines += ["", "## Границы проверки", ""]
    for opening, clear, diameter in sorted(doors):
        lines.append(f"- Проём {opening:g}, между стойками {clear:g}, шаблон по ROUTE Ø{diameter:g}. "
                     f"Запас между стойками {clear - diameter:g} без учёта полотна.")
    states = [item[key] for item in data["variants"] for key in ("day", "night")]
    for field, where in [("start_margin", "у стоек"), ("sill_margin", "у подоконника"), ("sheer_margin", "у линии тюля")]:
        n = sum(s[field] < 0 for s in states)
        lines.append(f"- Полная ось ROUTE. Пересечение проекций {where} в {n} из {len(states)} планов.")
    lines += notes + ["", "Внутренний участок оси обрезан на радиус от входной стены и линии тюля. "
                      "Ноль означает касание, минус — пересечение. Учтены контуры мебели, стен, "
                      "подоконника, вертикальных линий отделки и замкнутые зоны отката. На слое ABOVE "
                      "отдельно распознан круг хранения. Высота препятствий требует проверки по разрезу. "
                      "Прочерк означает отсутствие распознанного круга."]
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--out-dir", type=Path, required=True)
    args = parser.parse_args()
    try:
        data = analyze(args.input)
        text = markdown(data)
        args.out_dir.mkdir(parents=True, exist_ok=True)
        for name, content in (("options.json", json.dumps(data, ensure_ascii=False, indent=2) + "\n"),
                              ("options.md", text)):
            file = args.out_dir / name
            require(not file.is_symlink() and file.resolve() != args.input.resolve(), "Недопустимый путь выдачи")
            file.write_text(content, encoding="utf-8")
    except (OSError, ValueError, KeyError, IndexError) as error:
        parser.error(f"Ожидается исходная структура Options.dxf. {error}")


if __name__ == "__main__":
    main()
