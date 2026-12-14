"""Read visible ceiling, lighting and electrical mesh bounds in millimetres."""
import json
import sys
import bpy
from mathutils import Vector
from pathlib import Path
s=bpy.context.scene
s.frame_set(1)
bpy.context.view_layer.update()
data={}
for c in bpy.data.collections:
 if not any(t in c.name for t in ('Паркет','Потолок','Электр','Свет')):continue
 for o in c.objects:
  if o.type!='MESH' or o.hide_render: continue
  vs=[o.matrix_world@Vector(p) for p in o.bound_box]
  data[o.name]=[round(f(v[i] for v in vs)*1000) for f in (min,max) for i in range(3)]
args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
output = Path(args[0]) if args else Path(__file__).with_name('ceiling-and-services.json')
output.write_text(json.dumps(data,ensure_ascii=False,indent=2))
