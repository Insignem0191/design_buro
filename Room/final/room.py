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
  u=n.new('ShaderNodeBump');u.inputs['Strength'].default_value=.24;u.inputs['Distance'].default_value=.002;link(f.outputs[0],u.inputs['Height']);link(u.outputs[0],p['Normal'])
 return a
W=mat('Walnut','58351f',(10,10,.48)); H=mat('Oak','ad7851',(8,.42,8));P=mat('Lime','dfd2bf');B=mat('Ink','241f20');C=mat('Cherry','6a1829',(42,42,42));D=mat('Wine','521523',(12,12,12));L=mat('Linen','eee1cb',(50,50,50));T=mat('Taupe','aa8d74',(22,22,22));G=mat('Brass','c69b60',metal=.8);E=mat('Opal','ffda97',glow=4);A=mat('Terracotta','b95231');R=mat('Rug','80322b',(18,18,18));I=mat('Ivory','f2e7d0')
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
for start in [0,2.85]:
 for i in range(12):ball(start+.028+i*.048,5.3+.045*m.sin(i*2),1.31,.102,.164,2.97,T)
light((1.7,5.23,1.69),(1.2,1,.6),340,2.15,(1,.91,.82),1.56)
light((2,2.9,2.59),(1,3,0),95,2,(1,.86,.72),3)
box(1.19,-.05,1.32,2.38,.1,2.64,P);box(3.355,-.05,1.32,.15,.1,2.64,P);box(2.83,-.05,2.37,.9,.1,.54,P)
box(2.83,0,1.05,.9,.04,2.1,B);box(2.83,.023,1.04,.87,.04,2.06,W);box(2.5,.08,1,.15,.06,.025,G)
box(.58,.026,1.32,1.16,.052,2.64,W)
for i in range(2,4):
 x=.29+i*.58;box(x,.296,1.3,.576,.592,2.6,W,.005,'Wardrobe');box(x+(.19 if i%2==0 else -.19),.61,1.13,.019,.032,.42,G,.006)
for i in range(4):box(.021,.352+i*.7,1.32,.042,.696,2.64,W,.003)
for y in [1.12,2.05]:box(.49,y,.33,.94,.928,.43,C,.13,'Sofa');box(.195,y,.69,.36,.929,.6,C,.145).rotation_euler.y=-.12
box(.47,1.585,.155,.86,1.78,.21,D,.065)
for y in [.76,2.41]:box(.48,y,.48,.92,.19,.48,C,.092)
for y,a in [(.99,T),(2.16,D)]:box(.475,y,.70,.19,.44,.42,a,.09).rotation_euler.y=-.38
for z in [1.47,2.04]:
 box(.139,1.59,z,.278,2.02,.04,W,.008);box(.1,1.59,z-.023,.02,1.88,.006,E);light((.122,1.59,z-.04),(.02,1.59,z-.45),12,.06,width=1.86)
 for i in range(12):
  h=random.uniform(.17,.34);box(.12,.77+i*.043+(1 if z>2 else 0),z+.02+h/2,.165,.04,h,random.choice([B,T,L,W,D]),.002)
 ball(.14,2.24 if z<2 else .91,z+.16,.215,.215,.28,B)
for i in range(4):box(.102,3.17+i*.58,.64,.20,.576,1.28,T,.045)
box(1.06,4.05,.21,2.12,1.6,.34,W,.04,'Bed')
box(1.14,4.05,.447,1.95,1.595,.245,L,.115)
box(1.43,4.05,.556,1.46,1.67,.205,L,.095)
for y in [3.68,4.42]:
 box(.475,y,.687,.54,.687,.22,I,.108).rotation_euler.y=.32
for i in range(15):box(1.61+i*.035,4.05,.66+random.uniform(0,.018),.076,1.69,.062,D,.03)
for y in [3.01,5.08]:
 disc(.36,y,.27,.374,.54,W);disc(.36,y,.554,.41,.035,H)
 disc(.36,y,1.96,.012,1.36,G);ball(.36,y,1.17,.216,.216,.26,E)
 light((.35,y,1.02),(.31,y,.55),7,.18)

for i,a in enumerate([D,T,B,R,T,D,R]):
 box(1.59,1.763,.008+i*.001,2.1-i*.061,2.234-i*.061,.015,a)
for i in range(12):
 for j in range(13):
  x=.744+i*.154;y=.835+j*.154
  for d,z,a in [(.085,.024,[T,D,B][(i+j)%3]),(.054,.026,R),(.022,.028,T)]:
   box(x,y,z,d,d,.002,a).rotation_euler.z=.785
disc(1.67,1.77,.177,.418,.32,W);disc(1.67,1.77,.354,.72,.061,mat('Travertine','d4b895',(1,5,4)))
for i,a in enumerate([B,L]):box(1.61,1.71,.4+i*.03,.25,.185,.029,a,.003).rotation_euler.z=.25
ball(1.79,1.88,.423,.157,.157,.088,B)
box(3.24,1.68,.301,.38,1.94,.37,W,.012,'Console')
for i in range(4):box(3.045,.954+i*.484,.30,.02,.479,.35,W,.004)
box(3.379,1.68,1.226,.075,1.37,.79,B,.024)
box(3.339,1.68,1.226,.009,1.345,.761,mat('Glass','252429',metal=.45))
for i in range(3):box(3.185,1.1,.51+i*.041,.215,.304,.04,[B,T,L][i])
ball(3.2,2.46,.625,.18,.18,.29,A)
# Relief print
for x,y,k in [(3.40,4,-1),(.025,4.05,1)]:
 box(x,y,1.796,.04,1.16,.85,B)
 box(x+k*.023,y,1.796,.01,1.11,.8,L)
 ball(x+k*.032,y-.16,1.84,.01,.58,.58,D)
 box(x+k*.041,y+.16,1.67,.01,.37,.536,B)
 ball(x+k*.052,y+.16,1.934,.01,.37,.37,B)
 box(x+k*.063,y,1.693,.01,.87,.023,A)
disc(1.65,2.19,2.52,.038,.24,B)
ball(1.65,2.19,2.34,.83,.83,.231,E)
disc(1.65,2.19,2.454,.26,.036,B)
s.render.engine='CYCLES';s.cycles.device='GPU';s.cycles.samples=12;s.cycles.use_denoising=True;s.cycles.max_bounces=6
s.render.resolution_x=1440;s.render.resolution_y=1080;s.render.resolution_percentage=100
s.view_settings.exposure=-1.05;s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
s.world=b.data.worlds.new('World');s.world.color=(.35,.35,.35)
for name,x,y,tx,ty,clip,lens in [('01',4.26,2.73,0,2.73,1.24,23),('02',-.83,2.74,3.43,2.74,1.84,23),('03',1.715,-1.3,1.715,5,1.96,25),('04',1.715,6.74,1.715,0,1.42,25)]:
 b.ops.object.camera_add(location=(x,y,1.31));o=b.context.object;o.name=name;o.rotation_euler=Vector((tx-x,ty-y,0)).to_track_quat('-Z','Y').to_euler();o.data.clip_start=clip;o.data.lens=lens
b.data.objects["02"].location.z=2.03;b.data.objects["02"].data.shift_y=-.123;b.data.objects["02"].data.clip_start=1.36
s.camera=b.data.objects['01']
p=os.path.abspath('Room.blend')
b.ops.wm.save_as_mainfile(filepath=p,compress=True)
b.ops.wm.open_mainfile(filepath=p)
s=b.context.scene
for name in ['01','02','03','04']:
 s.camera=b.data.objects[name];s.render.filepath=os.path.abspath(name+'.png');b.ops.render.render(write_still=True)
