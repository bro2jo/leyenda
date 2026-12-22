"""Blender helpers: numpy meshes in, a Cycles picture out (for looking at the sculpt while it is made)."""
import bpy, numpy as np, math
from mathutils import Vector
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
def mesh(name,V,F,uv=None,smooth=True,mat=None,swap=True):
    V=np.asarray(V,float)
    if swap: V=np.stack([V[:,0],-V[:,2],V[:,1]],1)   # y-up -> Blender z-up
    m=bpy.data.meshes.new(name); m.from_pydata(V.tolist(),[],[tuple(int(i) for i in dict.fromkeys(f)) for f in F]); 
    if uv is not None:
        l=m.uv_layers.new(name='uv'); l.data.foreach_set('uv',np.asarray(uv,np.float32).ravel())
    m.update(); o=bpy.data.objects.new(name,m); bpy.context.scene.collection.objects.link(o)
    if smooth: m.shade_smooth()
    if mat: m.materials.append(mat)
    return o
def mat(name,color=(.6,.45,.36),rough=.55,tex=None,sss=0,metal=0):
    m=bpy.data.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*color,1); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal
    if sss: b.inputs['Subsurface Weight'].default_value=sss; b.inputs['Subsurface Radius'].default_value=(1,.3,.15); b.inputs['Subsurface Scale'].default_value=.01
    if tex:
        t=m.node_tree.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(tex) if isinstance(tex,str) else tex
        m.node_tree.links.new(t.outputs['Color'],b.inputs['Base Color'])
    return m
def light(loc,e,size,color=(1,1,1),to=(0,0,1.2)):
    l=bpy.data.lights.new('L','AREA'); l.energy=e; l.size=size; l.color=color
    o=bpy.data.objects.new('L',l); o.location=loc; o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); bpy.context.scene.collection.objects.link(o)
def shot(path,at=(0,1,0),yaw=0,pitch=0,dist=3,fov=30,res=(500,700),spp=24):
    sc=bpy.context.scene; c=bpy.data.cameras.new('C'); o=bpy.data.objects.new('C',c); sc.collection.objects.link(o); sc.camera=o
    t=Vector((at[0],-at[2],at[1])); y=math.radians(yaw); p=math.radians(pitch)
    o.location=t+Vector((math.sin(y)*math.cos(p),-math.cos(y)*math.cos(p),math.sin(p)))*dist
    o.rotation_euler=(t-o.location).to_track_quat('-Z','Y').to_euler(); c.angle=math.radians(fov)
    sc.render.engine='CYCLES'; sc.cycles.samples=spp; sc.cycles.use_denoising=True; sc.render.resolution_x,sc.render.resolution_y=res
    sc.view_settings.view_transform='AgX'
    if not sc.world: sc.world=bpy.data.worlds.new('W')
    sc.world.use_nodes=True; sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.05,.05,.06,1); sc.world.node_tree.nodes['Background'].inputs[1].default_value=1
    sc.render.filepath=path; bpy.ops.render.render(write_still=True); bpy.data.objects.remove(o)
def studio():
    light((-1.6,-2.2,2.8),90,1.2,(1,.93,.84)); light((2.2,-1.2,1.8),22,1.5,(.75,.85,1)); light((1.2,2,2.4),70,.8,(1,.85,.7))
