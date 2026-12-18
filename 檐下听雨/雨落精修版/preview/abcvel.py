import bpy,numpy as np,os
from pathlib import Path
p=Path.cwd()/'preview'/'speed.abc'
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
m=bpy.data.meshes.new('Ball')
o=bpy.data.objects.new('Ball',m);s.collection.objects.link(o)
mod=o.modifiers.new('Sampler','DISPLACE');mod.strength=0
o.select_set(True)
s.render.fps=24;s.frame_start=1;s.frame_end=3
def update(s,*args):
 f=s.frame_current
 n=16+f
 a=np.arange(n)*2*np.pi/n
 v=np.stack([np.cos(a)*.26,np.sin(a)*.26,0*a],1)
 m.clear_geometry();m.from_pydata(v.tolist(),[],[list(range(n))])
 for key in ['velocity']:
    vel=m.attributes.get(key) or m.attributes.new(key,'FLOAT_VECTOR','POINT')
    vel.data.foreach_set('vector',np.tile(np.asarray([50.,0.,0.],'f'),n))
 c=m.color_attributes.get('Speed') or m.color_attributes.new('Speed','BYTE_COLOR','CORNER')
 c.data.foreach_set('color',np.tile(np.asarray([.71,.59,.75,1.],'f'),n))
 m.update()
bpy.app.handlers.frame_change_pre.append(update)
update(s)
bpy.ops.wm.alembic_export(filepath=str(p),selected=True,start=1,end=3,uvs=False,normals=False,vcolors=True,orcos=False,flatten=True,use_instancing=False,as_background_job=False)
bpy.app.handlers.frame_change_pre.remove(update)
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
bpy.ops.wm.alembic_import(filepath=str(p),as_background_job=False)
s.frame_set(2)
o=bpy.data.objects['Ball']
e=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
print('eval',len(e.data.vertices),list(e.data.attributes.keys()),len(o.modifiers),e.data.color_attributes.keys(),flush=True)
for a in e.data.attributes:
 if a.data_type=='FLOAT_VECTOR':print(a.name,a.data[0].vector[:])
 if a.data_type=='BYTE_COLOR':print(a.name,a.data[0].color[:])
bpy.ops.object.camera_add(location=(0,0,4))
s.camera=bpy.context.object
s.camera.data.type='ORTHO';s.camera.data.ortho_scale=3
mat=bpy.data.materials.new('Glow');mat.use_nodes=True;b=mat.node_tree.nodes['Principled BSDF']
b.inputs['Emission Strength'].default_value=1;b.inputs['Emission Color'].default_value=(1,1,1,1)
o.data.materials.append(mat)
s.render.engine='CYCLES';s.cycles.samples=32;s.render.use_motion_blur=True;s.render.motion_blur_shutter=.38
s.render.resolution_x=320;s.render.resolution_y=150;s.render.resolution_percentage=100
s.render.filepath=str(p.with_suffix('.png'));bpy.ops.render.render(write_still=True)
