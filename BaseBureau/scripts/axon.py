"""Ортогональные виды Base Bureau. Только в новом фоновом процессе после model.py."""
import bpy as b, bmesh, json, os, sys, math
from mathutils import Vector
from math import sin,cos,pi
from pathlib import Path
from shapely.geometry import box as clipbox, Polygon

D=Path(os.environ["D"])
P=D/'axon'
P.mkdir(exist_ok=True)
root=Path(__file__).resolve().parents[2]
assert b.app.background and not b.data.filepath
src=json.loads((D/'geom.json').read_text())
colors=dict(wall='f1f0eb',edge='6c6965',chalk='eae7e2',stone='e2daca',wood='705345',
            ink='37383b',rust='9b4838',cloth='e4ded2',metal='93816b',linen='f3f1ea',glow='ffefc2',
            glass='dfe7ea',white='faf9f7',grey='b4b1ac',base='908c84',blue='548fcc',silver='a4a4a2',
            paper='eeebe3',oak='ad906f',soft='c8bbaa',book='72685f',screen='535759',navy='4b5155')
mats={}
def mat(k,mono=False):
    if mono and k not in ('edge','glass','base','blue','ink'):
        k='grey' if k in ('metal','stone') else ('chalk' if k=='white' else 'wall')
    if k not in mats:
        m=b.data.materials.new('BB / '+k)
        c=colors[k]
        m.diffuse_color=tuple((int(c[j:j+2],16)/255)**2.2 for j in [0,2,4])+(1,)
        m.use_nodes=True
        bs=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        bs.inputs['Base Color'].default_value=m.diffuse_color
        bs.inputs['Roughness'].default_value=.9
        bs.inputs['Specular IOR Level'].default_value=.1
        mats[k]=m
    return mats[k]
def mesh(name,verts,faces,col,rounding=0,cap=False):
    m=b.data.meshes.new(name)
    m.from_pydata([tuple(a*.001 for a in v) for v in verts],[],faces)
    m.materials.append(mat(col,mono))
    if cap:
        m.materials.append(mat('edge'))
        m.polygons[1].material_index=1
    m.update()
    o=b.data.objects.new(name,m)
    s.collection.objects.link(o)
    o['Source']=tag
    if rounding:
        bev=o.modifiers.new('Радиус','BEVEL')
        bev.segments=4
        bev.width=rounding*.001
        bev.harden_normals=True
        o.modifiers.new('Нормали','WEIGHTED_NORMAL')
    return o
def prism(outline,z,h,col,r=0,cap=False):
    n=len(outline)
    vs=[(x,y,z+t) for t in (0,h) for x,y in outline]
    return mesh(tag,vs,[tuple(reversed(range(n))),tuple(range(n,n*2))]+
                [(j,(j+1)%n,n+(j+1)%n,n+j) for j in range(n)],col,r,cap)
def box(x,y,z,w,d,h,col='white',r=0,cap=False):
    return prism([(x,y),(x+w,y),(x+w,y+d),(x,y+d)],z,h,col,r,cap)
def cyl(x,y,z,w,d,h,col,r=0):
    return prism([(x+w*.5*(1+cos(i*pi/20)),y+d*.5*(1+sin(i*pi/20))) for i in range(40)],z,h,col,r)
def plankfloor(a,b,w,d):
    # Плашки 120х600. Векторы повторения двух взаимно перпендикулярных плашек.
    boundary=clipbox(a,b,a+w,b+d)
    parts=[]
    for j in range(-9,11):
        for i in range(-45,46):
            u,v=600*j+120*i,600*j-120*i
            for x,y,dx,dy in [(u,v,600,120),(u+600,v,120,600)]:
                outline=Polygon([(1715+(p-q)/2**.5,(p+q)/2**.5) for p,q in
                    [(x,y),(x+dx,y),(x+dx,y+dy),(x,y+dy)]])
                if not outline.intersects(boundary):continue
                g=outline.intersection(boundary).buffer(-.83,join_style=2)
                if g.area<14:continue
                vtx=list(g.exterior.coords)[:-1]
                if not g.exterior.is_ccw:vtx.reverse()
                parts.append(vtx)
    verts=[];faces=[]
    for o in parts:
        n=len(o);h=len(verts)
        verts.extend((x,y,z) for z in (-6,0) for x,y in o)
        faces.extend([tuple(reversed(range(h,h+n))),tuple(range(h+n,h+2*n))]+
                 [(h+i,h+(i+1)%n,h+n+(i+1)%n,h+n+i) for i in range(n)])
    mesh("П1 • паркет",verts,faces,'oak')
def shell():
    global tag
    tag="ПЛ"
    box(-100,-100,-103,W+200,L+200,97,'base')
    if mono:box(0,0,-6,W,L,6,'white')
    else:plankfloor(0,0,W,L)
    door=p['ПР1'][0];win=p['ПР2'][0]
    x,w,h=door[0],door[3],door[5]
    x1,w1,z1,h1=win[0],win[3],win[2],win[5]
    tag='2а'
    box(-100,0,-6,100,L,H+6 if left else 131,'wall',cap=True)
    tag='2в'
    box(W,0,-6,100,L,H+6 if not left or key=='02' else 131,'wall',cap=True)
    if not left:box(-100,0,125,100,2700,1210,'wall',cap=True)
    tag='2б'
    for pos,d in [(-100,x+100),(x+w,W-x-w+100)]:
        box(pos,-100,-6,d,100,H+6 if front else 131,'wall',cap=True)
    if front:
        box(x,-100,h,w,100,H-h,'wall',cap=True)
        tag='Д1'
        for xx in (x,x+w-30):box(xx,-95,0,30,94,h,'grey')
        box(x+30,-95,h-30,w-60,94,30,'grey')
        box(x+30,-69,10,w-60,40,h-40,'wood')
        for side in (-109,0):
            box(x-40,side,0,40,9,2100,'wood')
            box(x+w,side,0,40,9,2100,'wood')
            box(x-40,side,2100,w+80,9,40,'wood')
            box(x+84,-109 if side<0 else -29,983,24,40 if side<0 else 45,32,'ink')
            box(x+80,-127 if side<0 else 16,990,130,18,18,'ink')
    tag='2г'
    if not front or mono:
        for xx,dx in [(-100,x1+100),(x1+w1,W+100-x1-w1)]:
            box(xx,L,-6,dx,100,H+6,'wall',cap=True)
        box(x1,L,-6,w1,100,z1+6,'wall')
        box(x1,L,z1+h1,w1,100,H-z1-h1,'wall',cap=True)
        tag='ОК'
        for part in p[tag]:box(*part[:7])
        box(x1-30,L-180,z1-40,w1+60,180,40,'white')
        tag='Р1'
        box(*p[tag][0][:7])
        for xx in range(1025,2410,55):box(xx,5362,128,24,13,514,'chalk',2)
        if not mono:
            tag='К-1'
            for start in (15,2860):
                for i in range(9):cyl(start+i*61,5224+(i%2)*18,25,60,106,2588,'soft',12)
            box(0,5250,2614,W,24,26,'grey')
    else:box(-100,L,-6,W+200,100,131,'wall',cap=True)
def furniture(tags):
    global tag
    for tag in tags:
        for i,(x,y,z,w,d,h,k,j) in enumerate(p[tag]):
            if tag=='М1' and opened and i>=18:continue
            if tag=='П3' and key=='03':k='blue'
            if tag=='М7':k='ink'
            if tag.startswith('Э') and '.' in tag:k='navy'
            if tag.startswith('Э') and '.' not in tag:k='ink'
            r=0
            if tag=='М4':r=min(50,min(w,d,h)*.34)
            elif tag=='М3' and k=='cloth':r=32
            elif tag=='М5':r=4
            if tag=='М1' and i in (15,16,17):
                # Разрез штанги в упрощённой модели квадратный.
                k='metal'
            (cyl if j else box)(x,y,z,w,d,h,k,r)
            if tag=='М7':box(x-2,y+14,z+14,2,d-28,h-28,'screen')
            if tag.startswith('Э') and '.' in tag and tag not in ('Э3.3','Э4.3','Э1.1','Э1.2','Э2.4','Э6.2'):
                for j0 in (19,38):box(12 if x<1000 else 3417,y+j0,z+28,1,5,6,'grey')
            if tag in ('Э3.3','Э4.3'):
                box(12 if x<1000 else 3417,y+17,z+18,1,28,26,'blue')
    if 'М2' in tags:
        tag='Монитор'
        box(41,2040,750,172,228,12,'ink')
        box(49,2100,762,39,47,322,'ink')
        box(88,1830,875,40,580,382,'ink',5)
        box(128,1838,883,2,564,366,'screen')
        box(395,1900,750,146,388,14,'navy',3)
        box(440,2370,750,92,57,25,'grey',11)
        tag='Книги'
        for x,y,z,n in [(46,1512,1632,5),(100,3080,1527,8),(100,4140,2037,6)]:
            if (z!=1632 and 'М8' not in tags) or (z==1632 and 'М9' not in tags):continue
            for j in range(n):box(x,y+40*j,z,145,38,172+17*(j%4),['paper','book','soft','navy'][j%4])
    if 'М4' in tags and state==0:
        tag='Подушка'
        box(416,3040,445,270,391,302,'soft',93)
    if 'М1' in tags and opened:
        tag='Одежда • условно'
        for x,z,n in [(910,1912,5),(1680,1912,6)]:
            for j in range(n):
                xx=x+j*89
                box(xx,104,z-732-(j%3)*102,62,343,692+(j%3)*102,['grey','chalk','book','soft'][j%4],23)
                box(xx+27,265,z-40,8,7,58,'ink')
        for z in (440,780,1460):
            for j in range(3):box(210,144,z+58*j,369,320,58,'cloth' if j%2 else 'soft',17)

def make_camera(direction):
    global s
    db=b.data.cameras.new(key+' • Ортогональный вид')
    c=b.data.objects.new(db.name,db);s.collection.objects.link(c);s.camera=c
    db.type='ORTHO';db.clip_start=.01;db.clip_end=100
    c.rotation_euler=(-Vector(direction)).to_track_quat('-Z','Y').to_euler()
    s.view_layers[0].update()
    rot=c.rotation_euler.to_matrix()
    pts=[rot.transposed() @ (o.matrix_world @ Vector(v)) for o in s.objects if o.type=='MESH' for v in o.bound_box]
    mn,mx=[Vector([op(p[i] for p in pts) for i in range(3)]) for op in (min,max)]
    ctr=(mn+mx)/2
    c.location=rot@(ctr+Vector((0,0,15)))
    span=mx-mn
    db.ortho_scale=max(span.x,span.y)*1.045
    for axis in ['x','y']:
        setattr(s.render,'resolution_'+axis,int(side*getattr(span,axis)/max(span.x,span.y)))
    light=b.data.lights.new('Небо','AREA')
    o=b.data.objects.new('Небо',light);s.collection.objects.link(o)
    light.energy=(235 if mono else 420);light.shape='DISK';light.size=5.6
    o.location=rot@ctr+Vector((2.2,1.3,5.8))
    o.rotation_euler=Vector((-2.2,-1.3,-5.8)).to_track_quat('-Z','Y').to_euler()

def graphic():
    s.unit_settings.system='METRIC';s.unit_settings.length_unit='MILLIMETERS'
    s.render.engine='CYCLES';s.cycles.samples=10;s.cycles.use_denoising=True
    s.cycles.device='GPU';s.cycles.max_bounces=4
    s.render.film_transparent=False;s.render.resolution_percentage=100
    s.view_settings.view_transform='Standard'
    s.world=b.data.worlds.new('Аксонометрия')
    s.world.use_nodes=True
    nodes=s.world.node_tree.nodes
    bg=next(n for n in nodes if n.type=='BACKGROUND')
    bg.inputs[0].default_value=(1,1,1,1)
    mix=nodes.new('ShaderNodeMath');mix.operation='MULTIPLY_ADD'
    mix.inputs[1].default_value=.51;mix.inputs[2].default_value=.52
    s.world.node_tree.links.new(nodes.new('ShaderNodeLightPath').outputs[0],mix.inputs[0])
    s.world.node_tree.links.new(mix.outputs[0],bg.inputs[1])
    s.render.use_freestyle=True
    fs=s.view_layers[0].freestyle_settings
    ls=fs.linesets[0] if fs.linesets else fs.linesets.new('Контур')
    ls.select_silhouette=True;ls.select_crease=True;ls.select_border=True
    ls.linestyle.thickness=max(.86,side/1390)
    ls.linestyle.color=(.013,.012,.011)
    ls.linestyle.alpha=.96
    s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
    s.render.filepath='//axon/'+key+'.png'

# Разные срезы одной коробки. Стороны среза выбираются по направлению камеры.
views={'02':(1.15,-1.,1.79),'03':(1.14,.91,1.36),'D1':(1.25,1,1.25),'D2':(-1.32,-1,1.35),
       'N1':(1.25,1,1.25),'N2':(-1.32,-1,1.35),'Closet':(-.83,1.32,.90),
       'Desk':(1.23,.84,.9),'Work':(1.25,-.92,1.1),'Open':(1.,1.35,1.05)}
state0=b.context.scene
side=int(os.environ.get('BB_SIZE','1740'))
chosen=os.environ.get('BB_ONLY','').split()
if chosen:views={k:views[k] for k in chosen}
cc=b.context.preferences.addons['cycles'].preferences
cc.compute_device_type='METAL';cc.refresh_devices()
for dev in cc.devices:dev.use=(dev.type=='METAL')
for key,v in views.items():
    state=int(key.startswith('N'))
    p=src[state]
    W,L,H=p['01'][0][3:6]
    mono=key in ('02','03')
    left,front=v[0]>0,v[1]>0
    if key=='02':front=True
    opened=key in ('Closet','Open')
    s=b.data.scenes.new(key)
    b.context.window.scene=s
    graphic()
    if key=='Closet':
        tag='ПЛ';box(0,0,-80,2340,920,74,'base');plankfloor(0,0,2340,920)
        furniture(['М1'])
    elif key in ('Desk','Work'):
        tag='ПЛ';box(0,1400,-80,1450,1370,74,'base');plankfloor(0,1400,1450,1370)
        box(-46,1400,0,46,1370,1960,'wall',cap=True)
        furniture(['М2','М9','Л3']+(['М3'] if key=='Work' else [])+[k for k in p if k[:2] in ('Э2','Э3','Э6')])
    else:
        shell()
        if key=='03':furniture(['П3'])
        elif not mono:
            tags=(['М1','М2','М3','М4','М5','М8','М9','П3','Л1','Л2','Л3'] if left else
                  ['М2','М3','М4','М5','М6','М7'])
            tags+=[k for k in p if k.startswith('Э') and (p[k][0][0]<1600)==left]
            furniture(tags)
    make_camera(v)
    print('SCENE',key,len(s.objects),s.render.resolution_x,s.render.resolution_y,flush=True)
b.data.scenes.remove(state0)
b.context.window.scene=b.data.scenes.get('D1') or b.data.scenes[0]
if not chosen:
    b.context.preferences.filepaths.save_version=0
    b.ops.wm.save_as_mainfile(filepath=str(D/'BB-01.blend'),compress=True,relative_remap=False)
for key in views:
    s=b.data.scenes[key]
    b.context.window.scene=s
    s.render.filepath=str(P/(key+'.png'))
    print('RENDER',key,flush=True)
    b.ops.render.render(write_still=True,scene=s.name)
    print('RENDERED',key,flush=True)
