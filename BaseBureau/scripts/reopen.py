"""Воспроизвести все виды из копии выпуска без ранее выгруженных SVG или кэша."""
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
import shutil,bpy,os,ifcopenshell as ifc
import bonsai.tool as bt
from ifcopenshell.util.element import get_pset
assert bpy.app.background and not bpy.data.filepath
src=Path(__file__).resolve().parents[1]/'Models'
with TemporaryDirectory(dir=os.environ['D']) as temp:
    root=Path(temp)
    shutil.copytree(src/'drawings/assets',root/'drawings/assets')
    for s,k in [('BB-01-Night.ifc','Ночь'),('BB-01.ifc','День')]:
        copy=Path(shutil.copyfile(src/s,root/s))
        f=ifc.open(str(copy))
        assert all(get_pset(o,'Base Bureau','Состояние')==k for o in f.by_type('IfcElement'))
        assert {o.Tag for o in f.by_type('IfcOutlet') if o.PredefinedType=='DATAOUTLET'}=={'Э3.3','Э4.3'}
    assert bpy.ops.bim.load_project(filepath=str(copy),should_start_fresh_session=False,
             skip_recent=True,skip_autosave_recovery=True)=={'FINISHED'}
    f=bt.Ifc.get()
    drawings=[a for a in f.by_type('IfcAnnotation') if a.ObjectType=='DRAWING']
    assert len(drawings)==5
    def read(file):
        svg=ET.parse(file).getroot()
        return svg.get('data-scale'),[a.text for a in svg.findall('.//{*}tspan')],len(svg.findall('.//{*}path'))
    for a in drawings:
        relative=next(r.Location for r in f.by_type('IfcDocumentReference') if any(a in j.RelatedObjects for j in r.DocumentRefForObjects))
        out=root/relative
        assert not out.exists()
        assert bpy.ops.bim.activate_drawing(drawing=a.id())=={'FINISHED'}
        assert bpy.ops.bim.create_drawing(open_viewer=False)=={'FINISHED'}
        old=read(src/relative)
        new=read(out)
        print('REOPEN',a.Name,old,new,flush=True)
        assert old[:2]==new[:2] and new[2]>80
        assert 'Base Bureau. Изменения' in out.read_text()
        bpy.ops.bim.activate_model()
    print('REOPEN OK',flush=True)
