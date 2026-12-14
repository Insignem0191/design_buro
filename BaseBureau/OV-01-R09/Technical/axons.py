"""Orthographic cutaways of the issued room model. Render without saving the scene."""
from pathlib import Path
import sys
import bpy
from mathutils import Vector

directory = Path(__file__).resolve().parents[1]
output = directory/'Technical/Views'
output.mkdir(exist_ok=True)
s = bpy.context.scene
original = {obj.name: obj for obj in s.objects}
def depth(obj):
    return 0 if obj.parent is None else 1 + depth(obj.parent)
sampled = {}
ordered = sorted(original.values(), key=depth)
for frame in (1,):
    s.frame_set(frame)
    bpy.context.view_layer.update()
    sampled[frame] = [(item,item.matrix_world.copy(),item.hide_render) for item in ordered]
for obj in ordered:
    if obj.animation_data:
        obj.animation_data_clear()
s.timeline_markers.clear()
walls = {
    'A': {'Detail.077'},
    'B': {'Detail.126','Detail.127','Detail.128','Detail.129'},
    'V': {'Detail.079'},
    'G': {'Detail.081','Detail.082','Detail.083','Detail.084'},
}
for category,tag in [('A','ПЛ-2 • А'),('B','ПЛ-2 • вход'),('V','ПЛ-2 • В'),('G','ПЛ-2 • окно')]:
    walls[category].update(obj.name for obj in s.objects if obj.name.startswith(tag))
shell = set().union(*walls.values())
floor = ('П1 • дуб', 'Cube')
desk = ('М2  /','М2 • стальные')
media = ('М6 •','М10 • стеллаж')
freestanding = ('Module sofa','Ковёр  /','М3 •','М5  /','М5б •','С6 •',*desk)
wall_items = {
    'A': ('П3 •',),
    'B': ('М1 •','Д1 •'),
    'V': (*media,'М7  /','М7 • крепление'),
    'G': ('ОК ','ОК •','Р1 ','К1 • портьеры','К1 • вуаль'),
}

def keep_in_cutaway(name, cut, bare):
    """Include the floor, retained walls and only explicitly supported pieces."""
    retained = set(walls) - set(cut)
    if name in shell:
        return any(name in walls[side] for side in retained)
    prefixes = ('ОК ','ОК •','Р1 ') if bare and 'G' in retained else ()
    if not bare:
        prefixes = (*freestanding, *(item for side in retained for item in wall_items[side]))
    return name == 'Cube' or name.startswith((floor[0],*prefixes))
camdata=bpy.data.cameras.new('Cutaway')
cam=bpy.data.objects.new('Cutaway',camdata)
s.collection.objects.link(cam)
camdata.type='ORTHO'
camdata.ortho_scale=8.65
world=bpy.data.worlds.new('Drawing studio')
world.use_nodes=True
world.node_tree.nodes['Background'].inputs[0].default_value=(.82,.85,.89,1)
world.node_tree.nodes['Background'].inputs[1].default_value=.60
s.world=world
lights=[]
for j,(loc,energy,size) in enumerate([((1,-3,6),950,5),((6,7,5),650,4),((-4,4,4),360,4)]):
    d=bpy.data.lights.new('Drawing light','AREA');d.energy=energy;d.shape='DISK';d.size=size
    o=bpy.data.objects.new('Drawing light',d);s.collection.objects.link(o);o.location=loc
    o.rotation_euler=(Vector((1.7,2.7,.6))-o.location).to_track_quat('-Z','Y').to_euler()
    lights.append(o.name)
s.render.engine='CYCLES'
s.cycles.samples=24
s.cycles.use_denoising=True
s.cycles.max_bounces=5
prefs=bpy.context.preferences.addons['cycles'].preferences
try:
    prefs.compute_device_type='METAL';prefs.refresh_devices()
    for dev in prefs.devices:dev.use=dev.type=='METAL'
    s.cycles.device='GPU' if any(dev.use for dev in prefs.devices) else 'CPU'
except (RuntimeError,TypeError):
    s.cycles.device='CPU'
s.render.film_transparent=True
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGBA'
s.render.resolution_x=1000
s.render.resolution_y=870
s.render.resolution_percentage=100
s.view_settings.exposure=.15
args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
views = [
    ('Survey',1,(1,-1.25,1.05),('V','B'),True),
    ('Day-A',1,(1,-1.25,1.05),('V','B'),False),
    ('Day-B',1,(-1,1.25,1.05),('A','G'),False),
    ('Desk',1,(1,-.72,.80),(),False),
    ('Media',1,(-1,-.68,.78),(),False),
    ('Floor',1,(0,0,1),(),False),
]
if set(args)-{view[0] for view in views}:
    raise ValueError(f'Unknown axonometric view: {args}')
for key,frame,direction,cut,bare in views:
    if args and key not in args:
        continue
    s.frame_set(frame)
    modes={
        'Desk':(desk,(.34,2.08,.36),1.85),
        'Media':(media,(3.28,4.0,1.25),3.6),
        'Floor':(('П1 • дуб',),(1.715,2.765,0),5.53),
    }
    detail=modes.get(key)
    for o,matrix,model_hidden in sampled[frame]:
        o.matrix_world=matrix
        allowed = o.name.startswith(detail[0]) if detail else keep_in_cutaway(o.name,cut,bare)
        o.hide_render = model_hidden or o.type=='LIGHT' or not allowed
    s.camera=cam
    centre=Vector(detail[1] if detail else (1.715,2.765,.84))
    camdata.ortho_scale=detail[2] if detail else 8.65
    camdata.sensor_fit='VERTICAL' if key=='Floor' else 'AUTO'
    s.render.resolution_x,s.render.resolution_y=(680,1096) if key=='Floor' else (1000,870)
    cam.location=centre+Vector(direction)*10
    cam.rotation_euler=(0,0,0) if key=='Floor' else (centre-cam.location).to_track_quat('-Z','Y').to_euler()
    s.render.filepath=str(output/(key+'.png'))
    print('AXON',key,s.cycles.device,flush=True)
    bpy.ops.render.render(write_still=True)
