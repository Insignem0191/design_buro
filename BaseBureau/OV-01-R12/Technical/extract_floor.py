"""Read the parquet's upward board faces in plan, in millimetres."""
import hashlib
import json
from collections import Counter
from pathlib import Path
import bpy

scene=bpy.context.scene
scene.frame_set(1)
bpy.context.view_layer.update()
obj=scene.objects['П1 • дуб 120 × 600']
positions=[obj.matrix_world @ v.co for v in obj.data.vertices]
top=max(p.z for p in positions)
faces=[]
for f in obj.data.polygons:
    if len(f.vertices)<3 or f.normal.z<.99:
        continue
    pts=[positions[i] for i in f.vertices]
    if min(p.z for p in pts)<top-.0001:
        continue
    poly=[[round(p.x*1000,3),round(p.y*1000,3)] for p in pts]
    a=abs(sum(x*v-u*y for (x,y),(u,v) in zip(poly,poly[1:]+poly[:1])))/2
    if a>80:
        faces.append(poly)
assert len(faces)>100,len(faces)

# Cancel shared triangle edges to retain only visible joints between boards.
edges=Counter(tuple(sorted((tuple(a),tuple(b)))) for face in faces
              for a,b in zip(face,face[1:]+face[:1]) if a!=b)
assert max(edges.values())==2
joints=[list(edge) for edge,count in sorted(edges.items()) if count==1]
with Path(bpy.data.filepath).open('rb') as f:
    fingerprint=hashlib.file_digest(f,'sha256').hexdigest()
output=Path(__file__).with_name('floor-faces.json')
output.write_text(json.dumps({'scene_sha256':fingerprint,'object':obj.name,'top_z_mm':round(1000*top,4),
                              'faces':len(faces),'joints':joints},
                            ensure_ascii=False,separators=(',',':'))+'\n')
print(f'{len(faces)} plank faces, {len(joints)} edges, Z={top}')
