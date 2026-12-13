"""Экспорт двух состояний ОВ-01. Выполнять только в отдельном фоновом Blender с Bonsai."""
from pathlib import Path
import bpy, json, os, numpy as np, importlib.util
import ifcopenshell as ifc
from ifcopenshell.util import placement, unit, element
import ifcopenshell.api.pset.edit_pset
import ifcopenshell.api.pset.add_pset
import bonsai.tool as bt
from xml.etree import ElementTree as ET

root = Path(__file__).resolve().parents[2]
assert bpy.app.background and bpy.app.version >= (5,2,0)
target = Path(os.environ["D"]).resolve()
inp = target/"source"
out = target/"build"
out.mkdir(exist_ok=True)
sp=importlib.util.spec_from_file_location('bbdraw',root/'.agents/skills/bonsai-drawings/bonsai_drawings.py')
dr=importlib.util.module_from_spec(sp)
sp.loader.exec_module(dr)

# Тела этой версии IFC заданы прямоугольными и круговыми выдавливаниями по Z.
# Если появится другая геометрия, нельзя молча заменить её габаритом.
def read_model(src):
    f=ifc.open(str(src))
    assert f.schema=='IFC4' and unit.calculate_unit_scale(f)==.001
    model={}
    for e in f.by_type('IfcElement')+f.by_type('IfcSpace'):
        tag=e.Name.split(' • ')[0]
        assert tag not in model
        solids=[]
        for i in e.Representation.Representations[0].Items:
            assert i.is_a('IfcExtrudedAreaSolid') and i.ExtrudedDirection.DirectionRatios==(0.,0.,1.)
            m=placement.get_local_placement(e.ObjectPlacement) @ placement.get_axis2placement(i.Position)
            assert np.allclose(m[:3,:3],np.eye(3))
            a=i.SweptArea
            disk=a.is_a('IfcCircleProfileDef')
            assert (disk or a.is_a('IfcRectangleProfileDef')) and not a.Position
            w,d=(2*a.Radius,2*a.Radius) if disk else (a.XDim,a.YDim)
            x,y,z=m[:3,3]
            solids.append([x-w/2,y-d/2,z,w,d,i.Depth,i.StyledByItem[0].Name if i.StyledByItem else 'chalk',int(disk)])
        model[tag]=solids
    return model

both=[read_model(inp/(s+'.ifc')) for s in ('Day','Night')]
assert {k for k in both[0] if both[0][k]!=both[1][k]}=={'М3','М4','М5'}
(target/'geom.json').write_text(json.dumps(both,ensure_ascii=False,indent=1))
p=both[0]
W,L,H=p['01'][0][3:6]
assert (W,L,H)==(3430,5530,2640)
print('SOURCE',len(p), bpy.app.version_string, ifc.version,np.__version__,flush=True)
dest=out/'BB-01.ifc'
assert bpy.ops.bim.load_project(filepath=str(inp/'Day.ifc'),should_start_fresh_session=False,
             skip_recent=True,skip_autosave_recovery=True)=={'FINISHED'}
f=bt.Ifc.get()
assert all(bt.Ifc.get_object(a) for a in f.by_type('IfcElement') if not a.is_a('IfcOpeningElement'))

def assign(file,state):
    file.header.file_name.author=('Base Bureau',)
    file.header.file_name.organization=('Base Bureau',)
    file.by_type('IfcProject')[0].Name='Base Bureau • ОВ-01 • '+state
    links={'М1':'4, 4.4, 15, 18.1','М2':'4, 4.4, 15, 18.2','М3':'4, 4.1, 4.4','М4':'4, 4.1, 4.2, 4.3, 15',
           'М5':'4, 4.1, 4.2, 4.3','М6':'4, 15','М7':'4, 15','М8':'15, 18.3','М9':'15, 18.2',
           'П1':'5, 6','П2':'8','П3':'3, 7, 15','Р1':'2, 9, 15','ПЛ':'2, 5','01':'1, 2, 4, 4.1'}
    for ob in file.by_type('IfcElement')+file.by_type('IfcSpace'):
        tag=ob.Name.split(' • ')[0]
        ob.Name=ob.Name.replace('Паркет, ёлка','Ламинат, ёлка').replace('Шпон ореха за диваном','Панели под орех за диваном').replace('У дивана','У края стола со стороны дивана')
        pages=links.get(tag,'12, 15' if tag.startswith('Э') else '10, 11' if tag.startswith(('С','Л')) else '2, 13, 15')
        pset=ifcopenshell.api.pset.add_pset(file,product=ob,name='Base Bureau')
        ifcopenshell.api.pset.edit_pset(file,pset=pset,properties={'Листы':pages,'Состояние':state,'Статус':'Учебный эскиз • Ред. 02'})
def verify(path,i):
    test=ifc.open(str(path))
    obs=test.by_type('IfcElement')+test.by_type('IfcSpace')
    assert all(element.get_pset(e,'Base Bureau','Листы') for e in obs)
    assert sum(o.PredefinedType=='POWEROUTLET' for o in test.by_type('IfcOutlet'))==11
    assert {o.Tag for o in test.by_type('IfcOutlet') if o.PredefinedType=='DATAOUTLET'}=={'Э3.3','Э4.3'}
    assert len(test.by_type('IfcSwitchingDevice'))==4
    assert read_model(path)==both[i]
night=ifc.open(str(inp/'Night.ifc'))
assign(night,'Ночь')
night.header.file_name.name='BB-01-Night.ifc'
night.write(str(out/'BB-01-Night.ifc'))
verify(out/'BB-01-Night.ifc',1)
assign(f,'День')
assert bpy.ops.bim.save_project(filepath=str(dest))=={'FINISHED'} and Path(bt.Ifc.get_path())==dest
storey=f.by_type('IfcBuildingStorey')[0].id()
plan=[((0,5.98,0),(W/1000,5.98,0)), ((-.43,0,0),(-.43,L/1000,0)),
      ((.58,5.76,0),(2.85,5.76,0)),((2.38,-.3,0),(3.28,-.3,0))]
views=[('Plan',storey,(1.715,2.52,1.25),5.4,7.44,25,plan),
       ('A','EAST',(1.48,2.765,1.32),6.75,3.8,40,[((0.,0,2.99),(0.,5.53,2.99))]),
       ('B','NORTH',(1.715,1.26,1.32),4.6,3.8,40,[((0,0,2.99),(3.43,0,2.99))]),
       ('C','WEST',(2.4,2.765,1.32),6.75,3.8,40,[((3.43,0,2.99),(3.43,5.53,2.99))]),
       ('D','SOUTH',(1.715,5.19,1.32),4.6,3.8,40,[((0,5.53,2.99),(3.43,5.53,2.99))])]
results={}
control={}
for key,direc,xyz,w,h,den,measurements in views:
    ident=dr.add_drawing('PLAN_VIEW' if key=='Plan' else 'ELEVATION_VIEW',direc,xyz)
    ann=f.by_id(ident)
    dr.set_drawing_scale_and_extents(ident,None,w,h)
    cam=bpy.context.scene.camera
    cam.location=xyz
    prop=cam.data.BIMCameraProperties
    prop.diagram_scale='CUSTOM'
    prop.custom_scale_numerator="1"
    prop.custom_scale_denominator=str(den)
    bpy.context.view_layer.update()
    assert bt.Drawing.get_diagram_scale(cam)['Scale']==f'1/{den}'
    for a,z in measurements:
        # Изменение spline в Blender само по себе сохраняет в IFC штатную заготовку.
        # У кривых из add_dimension локальные оси совпадают с мировыми.
        ob=dr.add_dimension(a,z)
        dim=bt.Ifc.get_entity(ob)
        pts=dim.Representation.Representations[0].Items[0].Elements[0].Points
        n=2 if key=='Plan' else 3
        assert pts.is_a(f'IfcCartesianPointList{n}D')
        pts.CoordList=tuple(tuple(round(t*1000.,5) for t in pt[:n]) for pt in (a,z))
        control[dim.GlobalId]=pts.CoordList
    bpy.context.view_layer.update()
    dr.generate_drawing_svg(ident)
    ref=next(r for r in f.by_type('IfcDocumentReference') if any(ann in j.RelatedObjects for j in r.DocumentRefForObjects))
    path=out/ref.Location
    svg=ET.parse(path).getroot()
    txts=[a.text for a in svg.iter() if a.tag.endswith('tspan')]
    print('DRAWN',key, path.name,cam.location,svg.attrib.get('data-scale'),txts,flush=True)
    results[key]=[ref.Location,den,txts]
    dr.activate_model_view()
assert bpy.ops.bim.save_project(filepath=str(dest))=={'FINISHED'}
f2=ifc.open(str(dest))
assert len([a for a in f2.by_type('IfcAnnotation') if a.ObjectType=='DRAWING'])==len(views)
assert len([a for a in f2.by_type('IfcAnnotation') if a.ObjectType=='DIMENSION'])==8
assert all((out/v[0]).exists() for v in results.values())
for uid,coords in control.items():
    ent=f2.by_guid(uid)
    assert np.allclose(placement.get_local_placement(ent.ObjectPlacement),np.eye(4))
    assert ent.Representation.Representations[0].Items[0].Elements[0].Points.CoordList==coords
verify(dest,0)
(target/'views.json').write_text(json.dumps(results,ensure_ascii=False,indent=1))
print('IFC OK',flush=True)
