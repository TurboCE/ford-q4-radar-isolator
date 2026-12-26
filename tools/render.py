import bpy as b,math,os,re,sys
from mathutils import Vector
from math import radians
b.ops.wm.read_factory_settings(use_empty=True)
sc=b.context.scene
root=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/hardware/B2/'
pcb=open(root+'Q4B.kicad_pcb').read()
def mat(name,c,r=.38,m=0):
 a=b.data.materials.new(name);a.use_nodes=True;bs=a.node_tree.nodes.get('Principled BSDF')
 bs.inputs['Base Color'].default_value=tuple((j/255)**2.2 for j in bytes.fromhex(c))+(1,)
 bs.inputs['Roughness'].default_value=r;bs.inputs['Metallic'].default_value=m
 return a
green=mat('solder mask','096149',.28);edge=mat('epoxy','526644');cu=mat('trace','287859');dark=mat('polymer','202831');body=mat('housing','ebe8d9');metal=mat('tin','b8c0c5',.28,.85);gold=mat('pad','ebb966',.3,.73);black=mat('chip','181b21');ink=mat('ink','eef2ee');base=mat('guide','354250');rub=mat('shrink','171c24',.52);paper=mat('studio','c7d1da',.64)
wire=[mat('wire'+str(i),c) for i,c in enumerate(['252931','825036','cb681c','20945b','1370b8','dc5894','a32a26','87898e','e5c32b'])]
def pos(x,y,z):return (y-44,x-18,z)
def finish(o,ma,be=0):
 o.data.materials.append(ma)
 if be:
  a=o.modifiers.new('edge','BEVEL');a.width=be;a.segments=4;a.harden_normals=True
  o.modifiers.new('normals','WEIGHTED_NORMAL')
 return o
def box(x,y,z,w,l,h,ma,e=.04):
 b.ops.mesh.primitive_cube_add(size=1,location=pos(x,y,z));o=b.context.object
 for v in o.data.vertices:v.co.x*=l;v.co.y*=w;v.co.z*=h
 return finish(o,ma,e)
def dot(x,y,z,r,ma,h=.08):
 b.ops.mesh.primitive_cylinder_add(vertices=32,radius=r,depth=h,location=pos(x,y,z));return finish(b.context.object,ma,.015)
def path(pts,rad,ma):
 a=b.data.curves.new('lead','CURVE');a.dimensions='3D';a.bevel_depth=rad;a.bevel_resolution=3;a.resolution_u=10
 s=a.splines.new('BEZIER');s.bezier_points.add(len(pts)-1)
 for p,v in zip(s.bezier_points,pts):p.co=pos(*v);p.handle_left_type='AUTO';p.handle_right_type='AUTO'
 o=b.data.objects.new('lead',a);sc.collection.objects.link(o);o.data.materials.append(ma)
def label(x,y,z,s,size,ma=ink,rot=90):
 a=b.data.curves.new('ink','FONT');a.body=s;a.align_x='CENTER';a.align_y='CENTER';a.size=size;a.extrude=.004
 o=b.data.objects.new('mark',a);sc.collection.objects.link(o);o.data.materials.append(ma);o.location=pos(x,y,z);o.rotation_euler.z=radians(rot)
def tray(p):
 b.ops.wm.stl_import(filepath=root+'mechanical/'+p+'.stl');o=b.context.object
 for v in o.data.vertices:v.co=pos(*v.co)
 for f in o.data.polygons:f.flip()
 finish(o,base,.18)
tray('base')
tray_object=b.context.object
box(19,21,.8,34,42,1.6,edge,.13);box(19,21,1.575,33.95,41.95,.075,green,.02)
for t in pcb.split('\n\t(segment')[1:]:
 if '(layer "F.Cu")' not in t[:150]:continue
 x,y,u,v,w=map(float,re.findall(r'[-\d.]+',t[:t.index('(layer')]))
 path([(x-80,y-60,1.618),(u-80,v-60,1.618)],.023,cu)
for name,x,y in re.findall(r'\(gr_text "([^"]+)"\s*\(at ([\d.]+) ([\d.]+)',pcb):label(float(x)-80,float(y)-60,1.64,name,1.02)
pl={}
for t in pcb.split('\n\t(footprint ')[1:]:
 ref=re.search(r'property "Reference" "(.*?)"',t)[1]
 def at(u):return list(map(float,re.search(r'\(at ([-\d.]+) ([-\d.]+)',u).groups()))
 x,y=at(t);x-=80;y-=60
 dx,dy=at(t[t.index('property "Reference"'):]);label(x+dx,y+dy,1.64,ref,1.03)
 pl[ref]={}
 for p in t.split('\n\t\t(pad "')[1:]:
  i=int(p.split('"')[0]);u,v=at(p);u+=x;v+=y;pl[ref][i]=(u,v)
  w,h=map(float,re.search(r'\(size ([\d.]+) ([\d.]+)',p).groups())
  if 'thru_hole' in p[:40]:
   dot(u,v,1.655,w/2,gold);dot(u,v,1.76,w*.39,metal,.22);dot(u,v,-.28,.42,metal,.56)
  else:box(u,v,1.68,w,h,.11,gold);box(u,v,1.79,w*.88,h*.92,.18,metal)
bare_parts=list(sc.objects)
for ref,p in pl.items():
 if ref.startswith('J'):continue
 x=sum(a[0] for a in p.values())/len(p);y=sum(a[1] for a in p.values())/len(p)
 if ref=='U1':
  box(x,y,2.94,3.7,4.45,2.04,black,.16);label(x,y,3.97,'618A',.81,body);dot(x+1.21,y-1.53,3.97,.23,body)
  for u,v in p.values():path([(u,v,1.95),(u,v*.79+y*.21,2.17),(u,(y+v)/2,2.5)],.18,metal)
 elif ref=='Q1':
  box(x,y+.24,2.35,2.9,1.38,1.05,black,.08);label(x,y+.24,2.89,'84',.65)
  for u,v in p.values():box(u,(v+y)/2,1.98,.42,1.28,.22,metal)
 elif ref.startswith('R'):
  f=ref in ['R1','R2'];w,l=(1.57,3.18) if f else (1.19,2.05)
  for a in (-1,1):box(x,y+a*l*.433,2.06,w,l*.23,.51,metal)
  box(x,y,2.07,w,l*.73,.53,black);label(x,y,2.355,('332' if f else '473' if ref=='R3' else '103'),.62 if f else .47,ink,0)
 else:
  w,l=(2.65,1.54) if ref=='D1' else (1.54,2.65)
  box(x,y,2.42,w,l,1.2,black,.12)
  box(x+( .82 if w>l else 0),y+(0 if w>l else .82),3.03,.24 if w>l else w-.12,.24 if w<l else l-.12,.03,body)
# hollow J1 shroud and two rows of contacts
for z in [2.03,9.47]:box(18,5,z,22,11,.86,body,.12)
for x in [7.45,28.55]:box(x,5,5.75,.9,11,7.6,body,.1)
box(18,9.65,5.75,21.4,1.9,7.65,body,.1)
for x in (9,27):box(x,5.3,10.13,.7,8,.5,body)
for x in [15,21]:box(x,4,10.37,1.05,6,1.05,body)
box(18,2.1,10.54,6.9,1.65,.76,body)
for i,(x,y) in pl['J1'].items():
 z=6.8 if i%2 else 4.8
 box(x,(y+1.6)/2,z,.48,y-1.6,.48,metal);box(x,y,(z+1.7)/2,.48,.48,z-1.3,metal)
# female crimp housing
box(18,70.5,1.5,20,9,8.2,body,.18)
for x in range(9,28,2):
 for z in [.5,2.5]:
  box(x,75.07,z,1.45,.21,1.44,dark);box(x,75.24,z,.85,.06,.8,metal);box(x,75.28,z,.52,.04,.51,black)
for x in range(8,29,2):box(x,76,1.5,.42,2.1,7.85,body)
for z in [-1.2,1.5,4.2]:box(18,76,z,20,2.1,.44 if z==1.5 else 2.4,body)
for x in [15,21]:box(x,70,6.23,1.05,7,1.65,body)
box(18,69,6.84,7.1,9,.8,body);box(18,71,7.55,5.9,1.7,.88,body)
cols={1:0,17:0,2:1,14:1,4:2,6:3,7:4,8:5,9:5,11:4,10:6,13:7,15:7,16:2,18:3}
for i,(x,y) in pl['J2'].items():
 u=26-2*((i-1)//2);z=2.55 if i%2 else .4
 mid=3.2+((i*7)%11)*.4
 path([(x,y,1.75),(x,y,3.2),(x,43,mid),(u*.52+x*.48,53,mid-.4),(u,62,z),(u,66.5,z)],.54,wire[cols[i]])
path([(32.8,12,1.7),(32.8,12,3.7),(32.8,8,4.5),(32.8,-7,4.3),(35,-16,3.6)],.69,wire[8])
box(18,37,-4.6,600,600,1,paper,0)
def focus(o,p):o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
for xyz,pow,size in [((-25,-50,97),130000,85),((60,44,65),85000,55),((-80,24,29),46000,45)]:
 b.ops.object.light_add(type='AREA',location=xyz);a=b.context.object;a.data.energy=pow;a.data.shape='DISK';a.data.size=size;focus(a,(0,0,0))
sc.world=b.data.worlds.new('studio');sc.world.color=(.45,.5,.58)
sc.render.engine='CYCLES';sc.cycles.samples=10;sc.cycles.use_denoising=True
sc.render.resolution_x=1600;sc.render.resolution_y=950;sc.render.resolution_percentage=100
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
b.ops.object.camera_add();cam=b.context.object;sc.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=115
def render(n,xyz):
 cam.location=xyz;focus(cam,(-11,0,3));sc.render.filepath=os.getcwd()+'/'+n+('.png' if n=='B2_inline' else '.jpg');b.ops.render.render(write_still=True)
for obj in sc.objects:
 if obj.type not in ('CAMERA','LIGHT') and obj.data.materials and obj.data.materials[0]!=paper:
  obj.hide_render=obj not in bare_parts or obj==tray_object
cam.location=(-23,1,120)
cam.rotation_euler=(0,0,radians(90))
cam.data.ortho_scale=83
sc.render.filepath=os.getcwd()+'/PCB.png'
b.ops.render.render(write_still=True)
for obj in sc.objects:obj.hide_render=False
cam.data.ortho_scale=115
render('B2_inline',(-11,-0.01,165))
sc.render.image_settings.file_format='JPEG'
sc.render.image_settings.quality=94
sc.render.use_file_extension=False
render('B2_open',(-48,-121,150))
tray('cover')
box(19,33,3.7,38.64,35.9,16.6,rub,.65)
render('B2_sleeve',(48,-121,117))
