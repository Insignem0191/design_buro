"""Проверка сохранённых сцен и привязок."""
import bpy, sys, os, json
from pathlib import Path
from mathutils import Vector
D=Path(os.environ['D'])
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'.agents/skills/blender-asset-qa/scripts'))
import qa_check
bpy.ops.wm.open_mainfile(filepath=str(D/'BB-01.blend'),load_ui=False)
results={}
assert len(bpy.data.scenes)==10
for s in bpy.data.scenes:
    bpy.context.window.scene=s
    assert s.camera.data.type=='ORTHO'
    obs=[o for o in s.objects if o.type=='MESH']
    report=qa_check.run(objects=[o.name for o in obs],profile='render',uv=False,eps=.0001)
    tris=sum(v['tris'] for v in report['objects'].values())
    print('QA',s.name,len(obs),tris,len(report['errors']),len(report['warnings']),str(report['errors'])[:165],flush=True)
    results[s.name]=dict(meshes=len(obs),tris=tris,materials=len({m.name for o in obs for m in o.data.materials}),errors=report['errors'],warnings=report['warnings'])
    for tag in ('М1','М2','М4','М5','М6','М7','П3'):
        group=[o for o in obs if o.get('Source')==tag]
        if not group:continue
        vs=[o.matrix_world@Vector(u) for o in group for u in o.bound_box]
        dims=[round(1000*(max(v[i] for v in vs)-min(v[i] for v in vs))) for i in range(3)]
        results[s.name][tag]=dims
        if tag=='М2':assert dims==[700,1200,32]
        if tag=='М4':assert dims[:2]==[2150 if s.name.startswith('N') else 1060,2400]
        if tag=='М1':assert dims[0]==2340 and dims[2]==2640
        if tag=='М5':assert dims==[500,500,385]
(D/'quality.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))
assert not any(v['errors'] for v in results.values())
