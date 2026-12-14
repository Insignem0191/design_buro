"""Local metric checks. Polygons in mm + absolute vertical intervals, one room per input."""
import argparse
import hashlib
import itertools
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
# Blender may clear its extension cache. Use an independent copy of the bundled wheels.
WHEELS = ROOT / ".buro/spatial"
if WHEELS.is_dir() and sys.version_info[:2] == (3, 13):
    sys.path.append(str(WHEELS))
from shapely import affinity
from shapely.geometry import Polygon, LineString, box
from shapely.ops import unary_union

EPS = 1e-5


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def number(x, low=None):
    if type(x) not in (int, float) or not math.isfinite(x) or (low is not None and x < low):
        raise ValueError(f"Недопустимое число {x!r}")
    return x


def xy(pair):
    x, y = pair
    return number(x), number(y)


def contour(coords):
    p = Polygon([xy(item) for item in coords])
    if not p.is_valid or p.area < EPS:
        raise ValueError("Разрыв или самопересечение контура")
    return p


def coords(g):
    return [[round(x, 6), round(y, 6)] for x, y in list(g.exterior.coords)[:-1]]


def shape(part):
    if ("rect" in part) == ("xy" in part) or ("xy" in part and "angle" in part):
        raise ValueError("Укажите либо rect с возможным поворотом, либо готовый контур xy")
    if "rect" in part:
        x, y, w, d = part["rect"]
        x, y = xy([x,y])
        g = box(x,y,x+number(w,EPS),y+number(d,EPS))
        return affinity.rotate(g, number(part.get("angle",0)), origin=(x,y))
    return contour(part["xy"])


def volume(g, z):
    z0, z1 = xy(z)
    if z1 - z0 <= EPS:
        raise ValueError("У объёма нет высоты")
    return g,z0,z1


def overlap(a,b):
    return min(a[2],b[2])-max(a[1],b[1]) > EPS


def parts(item):
    result = [volume(shape(p), p["z"]) for p in item["parts"]]
    if not result:
        raise ValueError(f"У {item['id']} нет проверяемой геометрии")
    return result


def compare_extent(actual, expected, tolerance):
    number(tolerance,0)
    if len(actual)!=3 or len(expected)!=3:
        raise ValueError("Ожидаются три оси XYZ в миллиметрах")
    delta = [round(number(a, EPS)-number(b,EPS),6) if b is not None else None
             for a,b in zip(actual,expected)]
    status = "discrepancy" if any(v is not None and abs(v)>tolerance+EPS for v in delta) else (
        "incomplete" if None in delta else "within_tolerance")
    return dict(delta_mm=delta,tolerance_mm=tolerance,status=status)


def motion(room, items, moving_id, path):
    """Continuous translation of convex prisms. Positions are offsets, not samples."""
    if len(path)<2 or xy(path[0]) != (0,0):
        raise ValueError("Траектория задаётся смещениями от [0,0]")
    moving = items[moving_id]
    legs = []
    for p,q in zip(path,path[1:]):
        p,q=xy(p),xy(q)
        if math.dist(p,q) <= EPS:
            raise ValueError("Нулевой отрезок перемещения")
        gaps, hits = [], set()
        for g,lo,hi in moving:
            a = affinity.translate(g,*p)
            b = affinity.translate(g,*q)
            sweep = a.union(b).convex_hull
            if sweep.difference(room).area>EPS:
                hits.add("контур")
            gaps.append((sweep.distance(room.boundary),"контур"))
            for key, others in items.items():
                if key == moving_id:
                    continue
                for other in others:
                    if overlap((g,lo,hi),other):
                        gaps.append((sweep.distance(other[0]),key))
                        if sweep.intersection(other[0]).area > EPS:
                            hits.add(key)
        gap, near = min(gaps)
        legs.append(dict(gap_mm=gap,nearest=near,hits=sorted(hits)))
    return dict(legs=legs, gap_mm=min(x["gap_mm"] for x in legs),
                hits=sorted(set(t for leg in legs for t in leg["hits"])))


def route(room, items, req):
    """Verify the supplied centreline, not a few sampled poses. Round ends included."""
    line = LineString([xy(p) for p in req["path"]])
    if not line.is_simple or line.length < EPS:
        raise ValueError("Нужна ненулевая ось прохода без самопересечений")
    z = volume(line,req["z"])
    gaps = [(line.distance(room.boundary) if room.covers(line) else 0, "контур")]
    for key, group in items.items():
        gaps.extend((line.distance(part[0]),key) for part in group if overlap(z,part))
    gap, nearest = min(gaps)
    r = number(req["diameter_mm"],EPS)/2
    allowance = number(req["reserve_each_mm"],0)
    return dict(axis_limit_mm=round(2*gap,3), nearest=nearest,
                radial_margin_mm=round(gap-r-allowance,3), fits=gap+EPS>=r+allowance)


def distance(a,b):
    pairs = [(pa,pb) for pa,pb in itertools.product(a,b) if overlap(pa,pb)]
    return min((p[0].distance(q[0]) for p,q in pairs),default=None)


def clearance(items, gap):
    i,j = gap["between"]
    value = distance(items[i],items[j])
    target = number(gap["target_mm"],0)
    reserve = number(gap["reserve_mm"],0)
    return dict(between=[i,j],actual_mm=None if value is None else round(value,3),
                target_mm=target,reserve_mm=reserve,
                margin_mm=None if value is None else round(value-target-reserve,3),
                fits=value is not None and value>=target+reserve-EPS)


def moving_parts(obj):
    """Optional conservative Z interval for each moving part, never smaller than its static one."""
    groups=[]
    for (g,lo,hi),p in zip(parts(obj),obj["parts"]):
        bounds=volume(g,p.get("motion_z",[lo,hi]))
        if bounds[1]>lo or bounds[2]<hi:
            raise ValueError("Рабочий объём не включает исходную деталь")
        groups.append(bounds)
    return groups


def check(doc):
    if doc.get("unit")!="mm":
        raise ValueError("Укажите миллиметры явно, unit=mm")
    room = contour(doc["room"]["xy"])
    z_min,z_max = xy(doc["room"]["z"])
    if z_max <= z_min:
        raise ValueError("Некорректная высота комнаты")
    findings, states, issues = [], {}, []
    if not doc["states"] or not isinstance(doc["states"],dict):
        raise ValueError("Нужны состояния")
    if not all(doc["room"].get(k) for k in ("survey_id", "source", "checked_by")):
        issues.append("Нет ссылки на подтверждённый обмер")
    if not doc.get("controls"):
        issues.append("Нет независимых контрольных размеров")
    checks = []
    for c in doc.get("controls", []):
        if "vertices" in c:
            i,j = c["vertices"]
            points = doc["room"]["xy"]
            if any(type(n) is not int or n<0 or n>=len(points) for n in (i,j)):
                raise ValueError("Неизвестный номер вершины обмера")
            length = math.dist(xy(points[i]), xy(points[j]))
        if "segments_mm" in c:
            if not c["segments_mm"]:
                raise ValueError("Пустая размерная цепочка")
            actual = sum(number(x,0) for x in c["segments_mm"])
            if "vertices" not in c:
                issues.append("Цепочка не связана с контуром " + c["name"])
        elif "vertices" in c:
            actual = length
        else:
            raise ValueError("Нужны вершины или размерная цепочка")
        delta = actual-number(c["target_mm"],EPS)
        fits = abs(delta)<=number(c["tolerance_mm"],0)+EPS
        if "vertices" in c:
            fits &= max(abs(length-actual),abs(length-c["target_mm"])) <= c["tolerance_mm"]+EPS
        checks.append(dict(name=c["name"],actual_mm=round(actual,3),delta_mm=round(delta,3),
                           contour_mm=round(length,3) if "vertices" in c else None, fits=fits))
        if not c.get("source"):
            issues.append("Не указан источник контроля " + c["name"])
        if not fits:
            findings.append("Не замкнут размер " + c["name"])
    for label, state in doc["states"].items():
        items, collisions, outside, dimensions, controls = {}, [], [], {}, []
        if not state["items"]:
            raise ValueError("Нет объектов в состоянии " + label)
        for obj in state["items"]:
            key=obj["id"]
            if not isinstance(key,str) or not key or key in items:
                raise ValueError(f"Ошибка марки {key}")
            group = items[key] = parts(obj)
            for g,lo,hi in group:
                if lo < z_min-EPS or hi > z_max+EPS or g.difference(room).area>EPS:
                    outside.append(key)
            a,b,c,d=unary_union([p[0] for p in group]).bounds
            extent=[c-a,d-b,max(p[2] for p in group)-min(p[1] for p in group)]
            dims=dict(size_xyz_mm=[round(v,3) for v in extent])
            if "expected_xyz_mm" in obj:
                dims.update(compare_extent(extent,obj["expected_xyz_mm"],obj["tolerance_mm"]))
                if dims["status"]!="within_tolerance":
                    issues.append(label+" / "+key+" — проверить соответствие габаритов")
            elif obj.get("kind") != "fixed":
                issues.append(label+" / "+key+" — нет независимых габаритов")
            if obj.get("kind")!="fixed" and not all(obj.get(k) for k in ("sku","source","variant","checked_by")):
                issues.append(label+" / "+key+" — нет подтверждённой модели и исполнения")
            dimensions[key]=dims
        for first, second in itertools.combinations(items,2):
            clash=any(overlap(p,q) and p[0].intersection(q[0]).area>EPS
                      for p,q in itertools.product(items[first],items[second]))
            if clash:
                collisions.append([first,second])
        for gap in state.get("clearances",[]):
            i,j=gap["between"]
            result = clearance(items,gap)
            if result["actual_mm"] is None:
                issues.append(f"{label} / {i}–{j} — разные уровни, нужна проверка сечения")
            controls.append(result)
        routes=[dict(name=r["name"],**route(room,items,r)) for r in state.get("routes",[])]
        if any(min(r["z"])<z_min or max(r["z"])>z_max for r in state.get("routes",[])):
            raise ValueError("Высота маршрута вне объёма помещения")
        if not routes:
            issues.append(label+" — не проверен непрерывный маршрут человека")
        if collisions or outside or any(not c["fits"] for c in controls+routes):
            findings.append(label+" — выявлены пересечения, выходы или нехватка места")
        states[label]=dict(collisions=collisions,outside=sorted(set(outside)),dimensions=dimensions,
                          clearances=controls,routes=routes)
    moves=[]
    for move in doc.get("moves",[]):
        state=doc["states"][move["state"]]
        key=move["id"]
        items={o["id"]:moving_parts(o) if o["id"]==key else parts(o) for o in state["items"]}
        if any(lo<z_min-EPS or hi>z_max+EPS for _,lo,hi in items[key]):
            raise ValueError("Рабочий объём выходит за высоту помещения")
        result=motion(room,items,key,move["offsets"])
        dx,dy=move["offsets"][-1]
        items[key]=[(affinity.translate(g,dx,dy),lo,hi) for g,lo,hi in items[key]]
        result["end_routes"]=[dict(name=r["name"],**route(room,items,r)) for r in state.get("routes",[])]
        result["end_clearances"]=[clearance(items,c) for c in state.get("clearances",[])]
        reserve=number(move["reserve_mm"],0)
        result["sweep_fits"]=not result["hits"] and result["gap_mm"]+EPS>=reserve
        fits=result["sweep_fits"] and all(c["fits"] for c in result["end_routes"]+result["end_clearances"])
        if not fits and move.get("alternative",False) is not True:
            findings.append("Движение " + move["name"] + " не проходит")
        moves.append(dict(name=move["name"],fits=fits,**result))
    if not any(m.get("alternative",False) is not True for m in doc.get("moves",[])):
        issues.append("Не заданы траектории движения")
    issues.extend(doc.get("pending",[]))
    return dict(status="conflict" if findings else "review" if issues else "geometry_only",
                installation_approved=False, area_m2=round(room.area/1e6,5),
                findings=findings,review=issues,controls=checks,states=states,moves=moves)


def main():
    parser=argparse.ArgumentParser(description="Проверка геометрии квартиры по JSON")
    parser.add_argument("input",type=Path)
    parser.add_argument("--out",type=Path)
    args=parser.parse_args()
    if args.out and (args.out.is_symlink() or args.out.exists() and args.out.samefile(args.input)):
        parser.error("Нельзя перезаписать исходник или ссылку")
    report=check(json.loads(args.input.read_text()))
    report["input_sha256"]=digest(args.input)
    raw=json.dumps(report,ensure_ascii=False,indent=2)
    if args.out:
        args.out.write_text(raw+"\n")
    else:
        print(raw)
    sys.exit({"conflict":2,"review":1,"geometry_only":0}[report["status"]])


if __name__=="__main__":
    main()
