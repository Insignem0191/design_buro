import bpy as b, math as m, random, os
from mathutils import Vector
random.seed(8)
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene
s.unit_settings.system='METRIC'
s.unit_settings.length_unit='MILLIMETERS'
def mat(name,h,scale=None,glow=0,metal=0):
 a=b.data.materials.new(name); a.use_nodes=True
 n=a.node_tree.nodes; link=a.node_tree.links.new
 p=n.get('Principled BSDF').inputs
 c=[(x/255)**2.2 for x in bytes.fromhex(h)]+[1]
 a.diffuse_color=c;p['Base Color'].default_value=c;p['Metallic'].default_value=metal
 if glow:p['Emission Color'].default_value=c;p['Emission Strength'].default_value=glow
 if scale:
  t=n.new('ShaderNodeTexCoord');v=n.new('ShaderNodeVectorMath');v.operation='MULTIPLY';v.inputs[1].default_value=scale
  link(t.outputs['Object'],v.inputs[0]);f=n.new('ShaderNodeTexNoise');f.inputs['Detail'].default_value=6;link(v.outputs[0],f.inputs[0])
  r=n.new('ShaderNodeValToRGB')
  for e,k,j in zip(r.color_ramp.elements,[.28,1.55],[.23,.78]):e.position=j;e.color=[x*k for x in c[:3]]+[1]
  link(f.outputs[0],r.inputs[0]);link(r.outputs[0],p['Base Color'])
  u=n.new('ShaderNodeBump');u.inputs['Strength'].default_value=.145;u.inputs['Distance'].default_value=.002;link(f.outputs[0],u.inputs['Height']);link(u.outputs[0],p['Normal'])
 return a
W=mat('Walnut','50301f',(10,10,.48)); H=mat('Oak','97704d',(8,.42,8));P=mat('Lime','dfd2bf');B=mat('Ink','241f20');C=mat('Cherry','792d27',(42,42,42));D=mat('Wine','521523',(12,12,12));L=mat('Linen','eee1cb',(50,50,50));T=mat('Taupe','aa8d74',(22,22,22));G=mat('Brass','c69b60',metal=.8);E=mat('Opal','ffda97',glow=4);A=mat('Terracotta','b95231');R=mat('Rug','80322b',(18,18,18));I=mat('Ivory','f2e7d0')
def obj(o,d,a,r=0,name='Detail'):
 o.name=name;o.dimensions=d;b.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(a)
 if r:
  q=o.modifiers.new('Round','BEVEL');q.width=r;q.segments=6;o.modifiers.new('Normals','WEIGHTED_NORMAL')
 return o
def box(x,y,z,w,l,h,a,r=0,name='Detail'):
 b.ops.mesh.primitive_cube_add(location=(x,y,z));return obj(b.context.object,(w,l,h),a,r,name)
def ball(x,y,z,w,l,h,a):
 b.ops.mesh.primitive_uv_sphere_add(segments=36,ring_count=20,location=(x,y,z));b.ops.object.shade_smooth();return obj(b.context.object,(w,l,h),a)
def disc(x,y,z,w,h,a):
 b.ops.mesh.primitive_cylinder_add(vertices=64,location=(x,y,z));return obj(b.context.object,(w,w,h),a,.004)
def light(loc,target,p,size,col=(1,.67,.39),width=None):
 b.ops.object.light_add(type='AREA',location=loc);o=b.context.object;o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler();o.data.energy=p;o.data.size=size;o.data.color=col
 if width:o.data.shape='RECTANGLE';o.data.size_y=width
for i in range(19):
 for j in range(4):
  y=(i%3)*.65+j*2-1.6
  box(.09+i*.181,y+1,-.04,.180,1.999,.08,H,.0007)
box(1.715,2.765,2.68,3.43,5.53,.08,P)
for x in [-.05,3.48]:
 box(x,2.765,1.32,.1,5.53,2.64,P)
 box(.009 if x<0 else 3.421,2.765,.045,.018,5.53,.09,W)
for x,w in [(.29,.58),(3.14,.58)]:box(x,5.58,1.32,w,.1,2.64,P)
for z,h in [(.38,.76),(2.5,.28)]:box(1.715,5.58,z,2.27,.1,h,P)
box(1.715,5.72,1.56,2.6,.02,2,mat('Sky','fff6e8',glow=5))
for x in [.61,1.35,2.82]:box(x,5.54,1.56,.055,.09,1.6,I)
box(1.715,5.45,.76,2.33,.2,.04,I)
box(1.715,5.45,.39,1.4,.15,.56,I,.02)
for i in range(35):box(1.035+i*.04,5.37,.39,.021,.022,.52,I,.006)

from math import sin,cos,pi,exp,copysign
import numpy as np
def mesh(name,v,f,a):
 d=b.data.meshes.new(name);d.from_pydata(v,[],f);d.update()
 o=b.data.objects.new(name,d);s.collection.objects.link(o);o.data.materials.append(a)
 for p in d.polygons:p.use_smooth=True
 return o
def grid(name,n,k,fn,a):
 return mesh(name,[fn(i/n,j/k) for i in range(n+1) for j in range(k+1)],[(q,q+k+1,q+k+2,q+1) for i in range(n) for j in range(k) for q in [i*(k+1)+j]],a)
def cord(pts,a,r=.002):
 d=b.data.curves.new('Piping','CURVE');d.dimensions='3D';d.bevel_depth=r;d.bevel_resolution=2
 p=d.splines.new('POLY');p.points.add(len(pts)-1)
 for u,v in zip(p.points,pts):u.co=(*v,1)
 o=b.data.objects.new('Piping',d);s.collection.objects.link(o);d.materials.append(a)
def textile(a):
 p=a.node_tree.nodes.get('Principled BSDF').inputs
 p['Roughness'].default_value=.89;p['Sheen Weight'].default_value=.155;p['Sheen Roughness'].default_value=.48
 p['Specular IOR Level'].default_value=.17
 return a
for a in [C,D,L,T,R]:textile(a)
F=textile(mat('Flax','c1ab90',(30,30,30)))
J=textile(mat('Plum','482121',(21,21,21)))
def pillow(x,y,z,w,l,h,a,e=.36,tilt=0,turn=0,wr=.007):
 seed=random.random()*8
 def power(v):return copysign(abs(v)**e,v)
 def shape(i,j):
  u=i*2*pi;v=(j-.5)*pi
  X=power(cos(u))*power(cos(v));Y=power(sin(u))*power(cos(v));Z=power(sin(v))
  d=wr*(sin(9*X+seed+Y*6)*sin(Y*8+Z*5)+.35*sin(21*Y+11*X+seed)*cos(X*8+Z*6))*((abs(X)**4+abs(Y)**4)*.5)
  return (X*(w/2+d),Y*(l/2+d),Z*(h/2+d+.008*sin(3*Y+seed)*cos(X*3)))
 o=grid('Upholstery',144,64,shape,a);o.location=(x,y,z);o.rotation_euler=(turn,tilt,0)
 b.context.view_layer.update()
 for j in [.265,.735]:
  cord([o.matrix_world@Vector(shape(i/320,j)) for i in range(321)],a,.0026)
 return o
def lathe(x,y,z,profile,a):
 def fn(u,v):
  r,h=profile[round(v*(len(profile)-1))];return x+r*cos(2*pi*u),y+r*sin(2*pi*u),z+h
 return grid('Turned',80,len(profile)-1,fn,a)
for start in [.015,2.85]:
 grid('Drape',180,55,lambda u,v:(start+u*.56+.009*sin(v*4+10*u),5.304+.065*cos(42*u+v*.45)+.012*sin(79*u+v)+.007*sin(v*7+u*5),.016+v*2.612+.009*cos(32*u)*(1-v)),F)
sheer=mat('Voile','ddd4c6',(16,16,16))
n=sheer.node_tree.nodes;lk=sheer.node_tree.links.new
mix=n.new('ShaderNodeMixShader');mix.inputs[0].default_value=.57
lk(n.get('Principled BSDF').outputs[0],mix.inputs[1]);lk(n.new('ShaderNodeBsdfTransparent').outputs[0],mix.inputs[2]);lk(mix.outputs[0],n.get('Material Output').inputs[0])
grid('Sheer',400,38,lambda u,v:(.2+3.03*u,5.267+.032*cos(170*u+sin(v*4+u*18))+.014*sin(300*u),.023+v*2.61),sheer)
light((1.7,5.19,1.63),(.65,1,.6),425,2.16,(.96,.965,1),1.75)
light((2,2.9,2.59),(1,3,0),27,2,(1,.82,.67),3)

box(1.19,-.05,1.32,2.38,.1,2.64,P);box(3.355,-.05,1.32,.15,.1,2.64,P);box(2.83,-.05,2.37,.9,.1,.54,P)
box(2.83,0,1.05,.9,.04,2.1,B);box(2.83,.023,1.04,.87,.04,2.06,W);box(2.5,.08,1,.15,.06,.025,G)
box(.58,.026,1.32,1.16,.052,2.64,W)
for i in range(2,4):
 x=.29+i*.58;box(x,.296,1.3,.576,.592,2.6,W,.005,'Wardrobe');box(x+(.19 if i%2==0 else -.19),.61,1.13,.019,.032,.42,G,.006)
for i in range(4):box(.021,.352+i*.7,1.32,.042,.696,2.64,W,.003)

# End console with continuous top, open above the sofa arm
box(.598,.331,.337,1.116,.544,.654,W,.006)
box(.598,.343,.677,1.116,.574,.035,W,.006)
for x in [.326,.878]:box(x,.604,.438,.547,.022,.436,W,.003)
disc(.892,.407,.713,.22,.035,B);disc(.892,.407,.90,.019,.37,G)
lathe(.892,.407,1.02,[(.18,0),(.175,.01),(.102,.244),(.096,.244),(.171,.01)],mat('Silk','f9d99b',(18,18,18),glow=1.6))
light((.892,.407,1.016),(.82,.41,.68),9,.21)
for i in range(3):box(.334,.3,.715+i*.04,.224,.30,.038,[T,B,L][i],.002).rotation_euler.z=.12*i
box(.49,1.585,.091,.825,1.715,.16,B,.023)
pillow(.5,1.585,.214,.896,1.84,.197,C,.16)
for y in [1.211,1.959]:
 pillow(.543,y,.378,.815,.751,.219,C,.29,wr=.004)
 pillow(.245,y,.605,.281,.765,.643,C,.4,-.17,wr=.012)
for y in [.748,2.422]:pillow(.5,y,.405,.904,.178,.548,C,.26,wr=.004)
for y,a,t in [(1.025,J,-.21),(2.14,F,.18)]:
 pillow(.475,y,.646,.206,.476,.485,a,.55,-.35,t,.014)
pillow(.60,1.948,.591,.20,.485,.276,D,.52,-.34,.08,.011)
for z in [1.508,2.018]:
 box(.161,1.61,z,.24,1.892,.038,W,.005);box(.111,1.61,z-.023,.019,1.84,.006,E);light((.126,1.61,z-.04),(.042,1.61,z-.45),10,.06,width=1.78)
 for i in range(9 if z>2 else 6):
  h=random.uniform(.174,.319);y=.764+i*.043+(.85 if z>2 else .06)
  box(.151,y,z+.02+h/2,.165,.04,h,random.choice([B,T,L,W,D]),.002)
  for dh in [.046,.057]:box(.234,y,z+dh,.001,.031,.003,G)
 for i in range(3):box(.151,1.535,z+.04+i*.041,.193,.275,.04,[B,L,W][i],.002)
 lathe(.154,2.225 if z<2 else .89,z+.02,[(.058,0),(.082,.045),(.092,.12),(.075,.16),(.034,.206),(.034,.248 if z<2 else .179),(.029,.248 if z<2 else .179),(.028,.202)],B)

for i in range(4):box(.102,3.17+i*.58,.64,.20,.576,1.28,T,.045)
box(1.06,4.05,.21,2.12,1.6,.34,W,.04,'Bed')
box(1.14,4.05,.447,1.95,1.595,.245,L,.115)

for y in [3.67,4.43]:
 pillow(.495,y,.692,.56,.713,.245,L,.54,.41,.035,.02)
 pillow(.688,y,.71,.35,.673,.34,F,.55,.31,-.05,.021)
def drape(u,v,throw):
 x=(1.552+.594*u if throw else .756+1.393*u)+.021*sin(v*13+u*3)
 y=4.05+(v-.5)*2.1
 edge=max(0,abs(y-4.05)-.777)
 z=.651+.011*sin(17*x+12*y)+.008*sin(17*y-10*x)+.004*sin(39*y+9*x)+.03*exp(-((x-.98)*16)**2)
 if throw:z+=.036+.012*sin(54*x+sin(11*y))+.007*sin(81*x+3*y)
 return (x,y-copysign(edge*.7,y-4.05)+edge*.059*sin(42*x),z-.99*edge+.009*sin(25*x+6*y))
for t in [False,True]:
 a=D if t else L
 o=grid('Coverlet',160,200,lambda u,v:drape(u,v,t),a)
 q=o.modifiers.new('Hem','SOLIDIFY');q.thickness=.025 if not t else .012
 for end in [0,1]:cord([drape(i/180,end,t) for i in range(181)],a,.004)

for y in [3.01,5.08]:
 disc(.36,y,.27,.374,.54,W);disc(.36,y,.554,.41,.035,H)
 disc(.36,y,1.96,.012,1.36,G);ball(.36,y,1.17,.216,.216,.26,E)
 light((.35,y,1.02),(.31,y,.55),7,.18)


def pattern(a,arr,axis):
 h,w=arr.shape[:2];im=b.data.images.new(a.name,w,h)
 im.pixels.foreach_set(np.dstack((arr,np.ones((h,w)))).astype('f').ravel());im.pack()
 n=a.node_tree.nodes;lk=a.node_tree.links.new;t=n.new('ShaderNodeTexImage');t.image=im
 v=n.new('ShaderNodeSeparateXYZ');lk(n.new('ShaderNodeTexCoord').outputs['Generated'],v.inputs[0]);c=n.new('ShaderNodeCombineXYZ')
 for i,j in enumerate(axis):lk(v.outputs[j],c.inputs[i])
 lk(c.outputs[0],t.inputs[0]);lk(t.outputs[0],n.get('Principled BSDF').inputs['Base Color'])
rng=np.random.default_rng(42)
Y,X=np.mgrid[-1:1:1280j,-1:1:1200j]
d=np.maximum(abs(X),abs(Y))
r=np.hypot(X,Y);ang=np.arctan2(Y,X)
p=np.zeros_like(X,dtype=int)
for k in range(3):
 x=(X*(4+k*3)+.5)%1-.5;y=(Y*(4+k*3)+.5)%1-.5
 f=np.hypot(x,y)+.042*np.cos(np.arctan2(x,y)*8)
 p[f<.23]=1;p[f<.177]=2+k%2;p[f<.086]=4
for i in range(5):
 p[r<.37-i*.067+.036*np.cos(ang*12)]=[4,1,2,0,3][i]
for i,lim in enumerate([.763,.778,.80,.819,.936,.948,.974,.987]):
 p[d>lim]=[4,1,3,1,3,0,4,1][i]
x=(np.minimum(abs(X),abs(Y))*11+.5)%1-.5;y=(d-.877)*8
f=np.hypot(x,y)+.07*np.cos(np.arctan2(x,y)*6)
p[f<.35]=4;p[f<.26]=0;p[f<.124]=3
rgb=np.array([[107,40,28],[39,37,39],[130,68,44],[176,122,73],[202,163,113]])[p]
pattern(R,np.clip((rgb+rng.normal(0,20,X.shape)[:,:,None])/255,0,1),[0,1])
box(1.59,1.763,.01,2.1,2.234,.019,R,.006)

disc(1.67,1.77,.177,.418,.32,W);disc(1.67,1.77,.354,.72,.061,mat('Travertine','d4b895',(1,5,4)))
for i,a in enumerate([B,L]):box(1.61,1.71,.4+i*.03,.25,.185,.029,a,.003).rotation_euler.z=.25
ball(1.79,1.88,.423,.157,.157,.088,B)
box(3.24,1.68,.301,.38,1.94,.37,W,.012,'Console')
for i in range(4):box(3.045,.954+i*.484,.30,.02,.479,.35,W,.004)
box(3.379,1.68,1.226,.075,1.37,.79,B,.024)
box(3.339,1.68,1.226,.009,1.345,.761,mat('Glass','252429',metal=.79))
for i in range(3):box(3.185,1.1,.51+i*.041,.215,.304,.04,[B,T,L][i])

lathe(3.2,2.46,.487,[(.06,0),(.098,.099),(.094,.16),(.052,.19),(.036,.265),(.03,.265),(.03,.20)],B)
for i in range(6):
 x=3.2;y=2.46;dy=random.uniform(-.26,.24);h=random.uniform(.38,.62)
 cord([(x,y,.70),(x,y+dy*.3,.9),(x,y+dy,.70+h)],W,.002)
 for j in range(6):
  ball(x,y+dy*(1-j*.081)+.03*(-1)**j,.7+h-j*.034,.018,.077,.028,mat('Olive','474834')).rotation_euler.x=.54*(-1)**j
for i,(x,y,k) in enumerate([(3.40,4,-1),(.025,4.05,1)]):
 a=mat('Canvas'+str(i),'cccaba',(40,40,40))
 col=np.zeros((*X.shape,3))
 col[:]=[211,196,171]
 for j in range(11):
  line=-.65+j*.11+.08*np.sin(3*X+j*2)+.04*np.sin(8*X+j)+.024*np.cos(27*X)+rng.normal(0,.026,X.shape)
  col[(Y<line)&(Y>line-.15)]=([97,86,69] if j%2 else [43,38,33]) if j<6-i*2 else [166+j*4,151+j*4,133+j*4]
 pattern(a,np.clip((col+rng.normal(0,8,X.shape)[:,:,None])/255,0,1),[1,2])
 w=.74 if i==0 else 1.33
 box(x,y,1.744,.04,w,.796,B)
 box(x+k*.023,y,1.744,.01,w-.024,.77,I)
 box(x+k*.03,y,1.744,.006,w-.18,.603,a)

disc(1.65,2.19,2.52,.038,.24,B)
ball(1.65,2.19,2.34,.83,.83,.231,E)
disc(1.65,2.19,2.454,.26,.036,B)
s.render.engine='CYCLES';s.cycles.device='GPU';s.cycles.samples=24;s.cycles.use_denoising=True;s.cycles.max_bounces=6
s.render.resolution_x=1440;s.render.resolution_y=1080;s.render.resolution_percentage=100
s.view_settings.exposure=-1.05;s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
s.world=b.data.worlds.new('World');s.world.color=(.35,.35,.35)
for name,x,y,tx,ty,clip,lens in [('01',4.26,2.73,0,2.73,1.24,23),('02',-.83,2.74,3.43,2.74,1.84,23),('03',1.715,-1.3,1.715,5,1.96,25),('04',1.715,6.74,1.715,0,1.42,25)]:
 b.ops.object.camera_add(location=(x,y,1.31));o=b.context.object;o.name=name;o.rotation_euler=Vector((tx-x,ty-y,0)).to_track_quat('-Z','Y').to_euler();o.data.clip_start=clip;o.data.lens=lens
b.data.objects["02"].location.z=2.03;b.data.objects["02"].data.shift_y=-.123;b.data.objects["02"].data.clip_start=1.36
b.data.objects['04'].location.x=1.36
b.data.objects['04'].data.clip_start=1.54;b.data.objects['04'].location.z=1.49
s.camera=b.data.objects['01']
if os.getenv('PREVIEW'):
 s.render.resolution_percentage=52;s.cycles.samples=6
 s.camera.location.y=1.86;s.camera.data.lens=37
 s.render.filepath=os.path.abspath('test.png');b.ops.render.render(write_still=True)
 raise SystemExit(0)
p=os.path.abspath('Room.blend')
b.ops.wm.save_as_mainfile(filepath=p,compress=True)
b.ops.wm.open_mainfile(filepath=p)
s=b.context.scene
for name in ['04','01','02','03']:
 s.camera=b.data.objects[name];s.render.filepath=os.path.abspath(name+'.png');b.ops.render.render(write_still=True)
