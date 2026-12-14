"""Blender 5.2, BB-Walnut r05. Run in background on a copy, with -- <new.blend>."""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

scene = bpy.context.scene
assert bpy.app.background and scene.unit_settings.scale_length == 1
assert len([m for m in scene.timeline_markers if m.camera]) == 15
assert not any(o.name.startswith(('С7 •', 'ПЛ-2 •')) for o in scene.objects)
target = Path(sys.argv[sys.argv.index('--') + 1]).resolve()
assert target.suffix == '.blend' and target != Path(bpy.data.filepath).resolve()
scene.frame_set(1)
scene.unit_settings.system = 'METRIC'
scene.unit_settings.length_unit = 'MILLIMETERS'


def collection(name):
    result = bpy.data.collections.new(name)
    scene.collection.children.link(result)
    return result


def surface(name, rgb, rough, metallic=0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.diffuse_color = (*rgb, 1)
    bsdf = mat.node_tree.nodes.get('Principled BSDF')
    bsdf.inputs['Base Color'].default_value = (*rgb, 1)
    bsdf.inputs['Metallic'].default_value = metallic
    bsdf.inputs['Roughness'].default_value = rough
    return mat


def mesh(part, name, verts, faces, mat, pos, bevel=0, smooth=False, parent=None):
    data = bpy.data.meshes.new(name)
    data.from_pydata([Vector(p) * .001 for p in verts], [], faces)
    data.materials.append(mat)
    data.update()
    if smooth:
        for poly in data.polygons:
            poly.use_smooth = True
    obj = bpy.data.objects.new(name, data)
    part.objects.link(obj)
    obj.parent = parent
    obj.location = Vector(pos) * .001
    if bevel:
        edge = obj.modifiers.new('Радиус кромки', 'BEVEL')
        edge.width, edge.segments = bevel / 1000, 3
        edge.harden_normals = True
        obj.modifiers.new('Нормали', 'WEIGHTED_NORMAL')
    return obj


def box(name, a, b, mat, bevel=0):
    x, y, z = (Vector(b) - Vector(a)) / 2
    assert min(x, y, z) > 0
    points = [(i, j, k) for k in (-z, z) for i, j in [(-x,-y), (x,-y), (x,y), (-x,y)]]
    faces = [(3,2,1,0), (4,5,6,7), (0,1,5,4), (1,2,6,5), (2,3,7,6), (3,0,4,7)]
    return mesh(trim, 'ПЛ-2 • ' + name, points, faces, mat, (Vector(a)+Vector(b))/2, bevel)


trim = collection('00   ПЛ-2 • скрытый плинтус')
lime = bpy.data.materials['Lime']
enamel = bpy.data.materials['Молочный • микроэмаль']
graphite = surface('ПЛ-2 • анодированный графит', (.022, .018, .016), .43, .52)
old = [o for o in scene.objects if o.name.startswith('ПЛ-1 ')]
assert len(old) == 2
for o in old:
    o.hide_viewport = o.hide_render = True

# The seven original wall solids retain their X/Y perimeter, openings, top and material.
# Replace only the bottom 70 mm by a backing and a flush, removable face.
for number in (77, 79, 81, 82, 83, 126, 127):
    obj = scene.objects[f'Detail.{number:03}']
    assert len(obj.data.vertices) == 8 and obj.active_material == lime
    obj.data = obj.data.copy()
    world = obj.matrix_world.copy()
    lower = [v for v in obj.data.vertices if abs((world @ v.co).z) < .00001]
    assert len(lower) == 4
    for v in lower:
        p = world @ v.co
        p.z = .070
        v.co = world.inverted() @ p
    obj.data.update()


def run(label, length, origin, along, depth, spans):
    # Local +u along wall and +v into the recess. End plates close the return at corners.
    def piece(kind, u0, u1, v0, v1, z0, z1, mat, edge=0):
        def xy(u, v):
            return [x+du*u+dv*v for x,du,dv in zip(origin, along, depth)]
        a, b = xy(u0,v0), xy(u1,v1)
        return box(f'{label} · {kind}', [*map(min,a,b),z0], [*map(max,a,b),z1], mat, edge)
    piece('основа', 0,length, 13,100, 0,70, lime)
    last = 0
    for lo,hi in spans:
        if lo > last:
            piece('за мебелью', last,lo, 0,13, 0,70, lime)
        piece('спинка', lo,hi, 11.5,13, 0,70, graphite)
        piece('вставка', lo,hi, 0,11.5, 0,60, enamel, .55)
        piece('полка профиля', lo,hi, .15,11.5, 69,70, graphite, .12)
        for end in (lo, hi-.7):
            piece('завершение', end,end+.7, .15,11.5, 60,69, graphite)
        last = hi
    if last < length:
        piece('за мебелью', last,length, 0,13, 0,70, lime)


run('А', 5530, (0,0), (0,1), (-1,0), [(650,2700),(5197,5530)])
run('В', 5530, (3430,0), (0,1), (1,0), [(0,4680),(5138,5530)])
run('окно', 3430, (0,5530), (1,0), (0,1), [(0,3430)])
run('вход слева', 2380, (0,0), (1,0), (0,-1), [(2340,2380)])
run('вход справа', 150, (3280,0), (1,0), (0,-1), [(0,150)])

light = collection('05   С7 • люстра над зоной отдыха')
hub = bpy.data.objects.new('С7 • ось подвеса', None)
light.objects.link(hub)
hub.empty_display_type, hub.empty_display_size = 'PLAIN_AXES', .04
hub.location = (1.780, 3.800, 2.640)
hub['Назначение'] = 'Гостиная • ось ТВ. Эскиз, без артикула.'
bronze = surface('С7 • патинированная бронза', (.063, .040, .028), .32, .88)
brass = surface('С7 • сатинированная латунь', (.49, .274, .105), .34, .89)
opal = surface('С7 • опаловое стекло', (.84, .807, .737), .27)
bsdf = opal.node_tree.nodes.get('Principled BSDF')
bsdf.inputs['Coat Weight'].default_value = .18
bsdf.inputs['Coat Roughness'].default_value = .22
bsdf.inputs['Subsurface Weight'].default_value = .105
bsdf.inputs['Subsurface Scale'].default_value = .005
# Use the actual shade surfaces as extended emitters. Let the outline roll off softly.
nodes, links = opal.node_tree.nodes, opal.node_tree.links
angle = nodes.new('ShaderNodeLayerWeight')
angle.location = (-780, -360)
gradient = nodes.new('ShaderNodeValToRGB')
gradient.location = (-560, -360)
gradient.color_ramp.elements[0].color = (1, .691, .38, 1)
gradient.color_ramp.elements[1].color = (.54, .31, .155, 1)
links.new(angle.outputs['Facing'], gradient.inputs[0])
links.new(gradient.outputs[0], bsdf.inputs['Emission Color'])
power = bsdf.inputs['Emission Strength']
for frame in range(1,16):
    power.default_value = 6.5 if frame in (5,15) else 0
    power.keyframe_insert(data_path='default_value', frame=frame)


def turned(name, at, profile, mat, n=80):
    """Turn a radial profile bottom-to-top, with distinct smooth normals and planar ends."""
    verts, faces = [], []
    for r,z in profile:
        for i in range(n):
            t = math.tau*i/n
            verts.append((r*math.cos(t), r*math.sin(t), z))
    for j in range(len(profile)-1):
        for i in range(n):
            a, b = j*n+i, j*n+(i+1)%n
            faces.append((a,b,b+n,a+n))
    faces.extend([tuple(reversed(range(n))),tuple(range(len(verts)-n,len(verts)))])
    ob = mesh(light, 'С7 • '+name, verts, faces, mat, at, smooth=True, parent=hub)
    for p in list(ob.data.polygons)[-2:]:
        p.use_smooth = False
    return ob


def cylinder(name, at, r, h, finish, fillet=.6):
    k = min(fillet, h*.35)
    return turned(name, at, [(r-k,0),(r-.28*k,.28*k),(r,k),
                             (r,h-k),(r-.28*k,h-.28*k),(r-k,h)], finish)


cylinder('чашка', (0,0,-28), 63, 28, bronze, 2.3)
cylinder('кант', (0,0,-30), 60, 2, brass)
cylinder('втулка', (0,0,-48), 14, 18, bronze)
cylinder('штанга', (0,0,-130), 8, 82, bronze)
cylinder('шейка', (0,0,-133), 13, 9, brass)
cylinder('распределитель', (0,0,-200), 24, 67, bronze, 2)
cylinder('нижний кант', (0,0,-202), 22, 2, brass)
cylinder('гайка', (0,0,-211), 11, 9, bronze, 1)

for i in range(5):
    theta = math.radians(i*72)
    r = 335
    z = -151 if i in (0,2) else -181
    # Seamless bent tubular arm with a quarter circle elbow.
    spine = [(21,z,0)] + [(r-32+32*math.sin(t),z-32+32*math.cos(t),t)
                          for t in (math.pi*j/40 for j in range(21))]
    spine.append((r,z-54,math.pi/2))
    verts, quads = [], []
    for u,w,t in spine:
        for j in range(24):
            p = math.tau*j/24
            verts.append((u+6*math.sin(t)*math.sin(p), 6*math.cos(p), w+6*math.cos(t)*math.sin(p)))
    for k in range(len(spine)-1):
        for j in range(24):
            a,b = 24*k+j, 24*k+(j+1)%24
            quads.append((a,b,b+24,a+24))
    idx = str(i+1)
    arm = mesh(light, 'С7 • рожок '+idx, verts, quads, bronze, (0,0,0), smooth=True, parent=hub)
    arm.rotation_euler.z = theta
    x,y = r*math.cos(theta),r*math.sin(theta)
    cylinder('втулка '+idx,(x,y,z-66), 12, 14, brass, 1)
    turned('патрон '+idx, (x,y,z-88), [(29,0),(29,2),(27,4),(20,8),(16,19),(15,22)], bronze)
    cylinder('обод '+idx,(x,y,z-91), 28, 3, brass)
    profile = [(94*math.cos(t),76*math.sin(t))
               for t in (math.radians(-89.5+j*164/48) for j in range(49))]
    turned('плафон '+idx, (x,y,z-163), profile, opal, 96)

# Preserve full shades above the two elevations. Keep the cut through the near wall
# well before the first glass surface and compensate distance with focal length.
cams = {m.frame: m.camera for m in scene.timeline_markers if m.camera}
cams[2].location.x = 5.685
cams[2].data.lens = 33.6
cams[2].data.clip_start = 2.60
cams[2].data.shift_y = .037
cams[9].location.x = -1.116
cams[9].data.lens = 28.7
cams[9].data.clip_start = 2.522
cams[9].data.shift_y = .060
cams[3].data.lens = 27.5
cams[3].data.shift_y = -.044
cams[10].data.lens = 25.8
cams[10].data.shift_y = .032
cams[15].location.y = 3.12
cams[15].data.shift_y = -.024

cam_data = bpy.data.cameras.new('16   Плинтус у двери')
cam_data.lens, cam_data.clip_start = 52, .03
cam = bpy.data.objects.new(cam_data.name,cam_data)
bpy.data.collections['Камеры'].objects.link(cam)
cam.location = (2.43, 1.49, .425)
cam.rotation_euler = (Vector((3.38,.33,.182))-cam.location).to_track_quat('-Z','Y').to_euler()
scene.frame_set(1)
bpy.context.view_layer.update()
scene.cycles.use_denoising = True
scene.cycles.samples = 64
scene.render.resolution_x, scene.render.resolution_y = 1920,1536
scene.render.filepath = '//PNG/01.png'
bpy.ops.wm.save_as_mainfile(filepath=str(target), relative_remap=True)
