"""Read the Studio day/night IFC pair, write a private QA report. No source changes."""
import argparse
import json
import math
from pathlib import Path
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from geometry import check, digest, coords, parts, moving_parts, unary_union, affinity, overlap, EPS
from shapely.geometry import MultiPoint, Point, Polygon
import ifcopenshell
import ifcopenshell.geom as geom
import ifcopenshell.util.element as element

SETTINGS=geom.settings()
SETTINGS.set(SETTINGS.USE_WORLD_COORDS,True)
EXPECTED = {"М"+str(i) for i in range(1,10)} | {"П3","Р1"}
TARGET = 900  # comparison only


def decompose(obj):
    sh = geom.create_shape(SETTINGS,obj)
    vertices = np.array(sh.geometry.verts).reshape(-1,3)*1000
    faces = np.array(sh.geometry.faces).reshape(-1,3)
    ids = np.array(sh.geometry.item_ids)
    if not len(faces) or len(ids) != len(faces) or not np.isfinite(vertices).all():
        raise ValueError(f"Нет корректной геометрии {obj.Name}")
    data = []
    for idx in np.unique(ids):
        v = vertices[np.unique(faces[ids==idx])]
        polygon = MultiPoint(v[:,:2]).convex_hull
        if not isinstance(polygon,Polygon):
            raise ValueError("Нужен объём " + obj.Name)
        data.append(dict(xy=coords(polygon),z=[round(float(t),6) for t in (v[:,2].min(),v[:,2].max())],
                         ifc_item=int(idx)))
    return data


def footprint(obj):
    return unary_union([p[0] for p in parts(obj)])


def read(path):
    model = ifcopenshell.open(str(path))
    space, = model.by_type("IfcSpace")
    rep, = space.Representation.Representations
    solid, = rep.Items
    if not (solid.is_a("IfcExtrudedAreaSolid") and solid.SweptArea.is_a()=="IfcRectangleProfileDef"
            and not getattr(space,"HasOpenings",())):
        raise ValueError("Нужен исходный прямоугольный профиль комнаты без вырезов")
    room, = decompose(space)
    if len(room["xy"])!=4 or not Polygon(room["xy"]).equals(Polygon(room["xy"]).envelope):
        raise ValueError("Адаптер ожидает прямоугольное помещение Studio")
    rows = {}
    floor = Polygon(room["xy"])
    for o in model.by_type("IfcElement"):
        if o.is_a("IfcOpeningElement"):
            continue
        if not (o.Representation and o.Name):
            raise ValueError(f"Элемент без марки или тела {o.id()}")
        key = o.Name.split()[0]
        pieces = decompose(o)
        if o.is_a() in ("IfcWall","IfcWindow","IfcSlab","IfcDoor") or key in ("П1","П2"):
            for p in pieces:
                if (min(room["z"][1],p["z"][1])-max(room["z"][0],p["z"][0])>EPS
                        and floor.intersection(Polygon(p["xy"])).area>EPS):
                    raise ValueError("Элемент оболочки вошёл в помещение " + key)
            continue
        if key in rows:
            raise ValueError("Повтор марки " + key)
        nominal = element.get_psets(o).get("AV_Ведомость",{}).get("Габарит, мм")
        rows[key] = dict(id=key, guid=o.GlobalId, title=o.Name, ifc_size=nominal,
                         kind="product" if key.startswith("М") else "fixed",
                         source=path.name, parts=pieces)
    if not EXPECTED.issubset(rows):
        raise ValueError("Входной файл не соответствует маркировке Studio")
    # Restore a conservative circular envelope from an inscribed mesh. Use the
    # centre of its top and do not assume the centre of the tessellated AABB.
    table = rows["М5"]
    p = max(parts(table),key=lambda p:p[2])[0]
    cx,cy = round(p.centroid.x,4),round(p.centroid.y,4)
    for part in table["parts"]:
        radii = [math.dist((cx,cy),v) for v in part["xy"]]
        if max(radii)-min(radii)>0.01 or len(radii)<16:
            raise ValueError("Изменился профиль столика. Проверьте форму и ось")
        radius = round(max(radii),4)
        n = 64
        poly = Point(cx,cy).buffer(radius/math.cos(math.pi/(4*n)),quad_segs=n)
        part.update(xy=coords(affinity.rotate(poly,45/n,origin=(cx,cy))),radius=radius)
    table.update(centre=[cx,cy])
    return room,rows


def bind(day,night,folder):
    first, after = folder/"Studio.ifc",folder/"Open.ifc"
    room,d = day
    other,n = night
    if room["z"]!=other["z"] or not Polygon(room["xy"]).equals(Polygon(other["xy"])) or set(d)!=set(n):
        raise ValueError("Планы или состав элементов не совпадают")
    for key in d:
        if d[key]["guid"]!=n[key]["guid"]:
            raise ValueError("Не совпадают GlobalId " + key)
        if key not in ("М4","М5"):
            a,b = parts(d[key]),parts(n[key])
            if len(a)!=len(b) or any(x[1:]!=y[1:] or not x[0].equals(y[0]) for x,y in zip(a,b)):
                raise ValueError("Проверьте дополнительную перестановку " + key)
    a,b = d["М5"]["centre"],n["М5"]["centre"]
    if sorted(p["radius"] for p in d["М5"]["parts"])!=sorted(p["radius"] for p in n["М5"]["parts"]):
        raise ValueError("Поменялись радиусы столика")
    for part in d["М5"]["parts"]:
        other, = [p for p in n["М5"]["parts"] if p["radius"]==part["radius"]]
        part["motion_z"]=[min(part["z"][0],other["z"][0]),max(part["z"][1],other["z"][1])]
    mid = (footprint(d["М4"]).bounds[2]+footprint(d["М3"]).bounds[0])/2
    paths = [[a,b],[a,[mid,a[1]],[mid,b[1]],b]]
    moves = [dict(name=name, state="day",id="М5",reserve_mm=0,alternative=i==0,
                  offsets=[[x-a[0],y-a[1]] for x,y in paths[i]])
             for i,name in enumerate(("По прямой","В обход"))]
    states = {}
    for key,rows,obstacle,path in [("day",d,"М5",first),("night",n,"М4",after)]:
        states[key]=dict(items=list(rows.values()),file=path.name,sha256=digest(path),
                         clearances=[dict(between=[obstacle,"М6"],target_mm=TARGET,reserve_mm=0),
                                     dict(between=["М4","П3"],target_mm=0,reserve_mm=0)])
    pending=["Учебная модель. Требуются обмер и согласованные допуски.",
             "Работа механизма дивана, изменение уровня опоры, движение человека и открывание двери не проверены.",
             "Криволинейные и наклонные детали представлены призмами. Не учитываются ткани, кабели и монтаж."]
    doc=dict(unit="mm",room=dict(**room,source=first.name),states=states,moves=moves,pending=pending)
    return doc,paths


def rings(g):
    if g.is_empty:
        return []
    if isinstance(g,Polygon):
        return [coords(g)]+[coords(p) for p in [Polygon(r) for r in g.interiors]]
    return [ring for p in getattr(g,"geoms",[]) for ring in rings(p)]


def display(doc,report,paths):
    data = {}
    for state,rows in doc["states"].items():
        items={obj["id"]:obj for obj in rows["items"]}
        view={k:rings(footprint(items[k])) for k in sorted(EXPECTED)}
        bound={k:footprint(items[k]).bounds for k in EXPECTED}
        table=items["М5"]
        ref = "М5" if state=="day" else "М4"
        checks = report["states"][state]
        data[state]=dict(polygons=view, bounds={k:bound[k] for k in sorted(bound)}, table=table["centre"],
                         radius=max(p["radius"] for p in table["parts"]),
                         gap=[bound[ref][2],bound["М6"][0],(bound[ref][1]+bound[ref][3])/2],
                         base=min(p[1] for p in parts(table)), panel=checks["clearances"][1]["actual_mm"],
                         headroom=doc["room"]["z"][1]-max(p[2] for p in parts(items["М1"])),
                         static=len(checks["collisions"])+len(checks["outside"]),
                         count=len(items),sha=rows["sha256"])
    day=doc["states"]["day"]["items"]
    for i,move in enumerate(doc["moves"]):
        blocked=[]
        for a,b in zip(move["offsets"],move["offsets"][1:]):
            for p in moving_parts(next(o for o in day if o["id"]=="М5")):
                sweep=affinity.translate(p[0],*a).union(affinity.translate(p[0],*b)).convex_hull
                for item in day:
                    if item["id"]=="М5":
                        continue
                    for q in parts(item):
                        if overlap(p,q) and sweep.intersection(q[0]).area>EPS:
                            blocked.append(sweep.intersection(q[0]))
        data[("direct","detour")[i]]=dict(path=paths[i], conflict=rings(unary_union(blocked)),
                                           result=report["moves"][i])
    return dict(room=Polygon(doc["room"]["xy"]).bounds, target=TARGET,**data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("--out-dir",type=Path,required=True)
    args = parser.parse_args()
    folder = args.folder
    doc,paths = bind(read(folder/"Studio.ifc"),read(folder/"Open.ifc"),folder)
    report = check(doc)
    data = display(doc,report,paths)
    args.out_dir.mkdir(exist_ok=True,parents=True)

    def write(name,text):
        path=args.out_dir/name
        if path.is_symlink() or path.exists() and path.stat().st_nlink>1:
            raise ValueError("Нужна отдельная папка отчёта")
        path.write_text(text,encoding="utf-8")

    write("layout.json",json.dumps(doc,ensure_ascii=False,indent=2)+"\n")
    report["input_sha256"]=digest(args.out_dir/"layout.json")
    write("checks.json",json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    template=(HERE/"report.html.in").read_text()
    write("index.html",template.replace("__DATA__",json.dumps(data,ensure_ascii=False).replace("<","\\u003c")))
    for name,r in report["states"].items():
        print(name,len(r["dimensions"]),r["collisions"],r["outside"],r["clearances"])
    print(report["status"],report["moves"])


if __name__=="__main__":
    main()
