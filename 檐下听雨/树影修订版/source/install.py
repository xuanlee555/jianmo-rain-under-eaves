"""Replace only the three original maple rigs in a copy of the finished project."""
import bpy,sys,os,json,math,numpy as np
from pathlib import Path
root=Path(__file__).resolve().parent.parent;os.chdir(root)
s=bpy.context.scene
key=sys.argv[sys.argv.index('--')+1]
production=(key=='wind')
folder=root/'cache'/key
frame_numbers=np.load(folder/'poses0.npz')['frames']
first=int(frame_numbers[0]);step=int(frame_numbers[1]-first)
s.frame_set(1);bpy.context.view_layer.update()
def verts(m):
 a=np.empty(len(m.vertices)*3,'f');m.vertices.foreach_get('co',a);return a.reshape(-1,3)
for i,suffix in enumerate(['','.001','.002']):
 t=bpy.data.objects['覆雨｜槭枝'+suffix];l=bpy.data.objects['积露｜叶片'+suffix]
 rest=np.load('cache/rest%d.npz'%i)
 carrier=t.parent
 assert l.parent==carrier
 rot=carrier.rotation_euler.copy()
 carrier.animation_data_clear()
 carrier.rotation_euler=rot
 carrier['说明']='首帧姿态固定。枝梢和叶柄沿三维关节分级弯曲。'
 bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
 d=bpy.data.meshes.new_from_object(t.evaluated_get(dg),depsgraph=dg)
 name=t.name;alt=bpy.data.objects.new('temp',d);t.users_collection[0].objects.link(alt)
 alt.parent=carrier;alt.matrix_parent_inverse=t.matrix_parent_inverse.copy();alt.matrix_basis=t.matrix_basis.copy()
 assert np.max(abs(verts(d)-rest['branch']))<1.e-6
 bpy.data.objects.remove(t,do_unlink=True);alt.name=name
 # Preserve the original leaf faces, with a tapered petiole at their base.
 m=l.data
 assert np.max(abs(verts(m)-rest['leaves']))<1.e-6
 v=verts(m);n=len(v)//4
 faces=np.empty(len(m.loops),'i');m.loops.foreach_get('vertex_index',faces)
 faces=faces.reshape(-1,3);j=np.arange(n)
 tri=np.stack([j*4,len(v)+2*j,len(v)+2*j+1],axis=1)
 base=v[::4];p=np.repeat(base,2,axis=0);p[::2,0]+=.002
 dd=bpy.data.meshes.new(m.name+'｜含叶柄')
 dd.from_pydata(np.vstack([v,p]).tolist(),[],np.vstack([faces,tri]).tolist())
 dd.materials.append(m.materials[0]);dd.update();l.data=dd
 for obj,typ in [(alt,'tree'),(l,'leaf')]:
    md=obj.modifiers.new('三维风动｜'+key,'MESH_CACHE')
    md.cache_format='PC2';md.filepath=str(folder/f'{typ}{i}.pc2')
    md.time_mode='FRAME';md.play_mode='SCENE';md.frame_start=first/step;md.frame_scale=1/step;md.interpolation='LINEAR'
    md.forward_axis='POS_Y';md.up_axis='POS_Z';md.flip_axis=(False,False,False)
    obj['wind']='分枝弯曲与扭转 / 120 Hz'
    print('installed',obj.name,typ,len(obj.data.vertices),[mat.name for mat in obj.data.materials],flush=True)
bpy.context.preferences.filepaths.save_version=0
s.render.use_persistent_data=False
output=root/('檐下听雨_树影修订版.blend' if production else f'preview/{key}.blend')
for f in [first,int(frame_numbers[len(frame_numbers)//2]),int(frame_numbers[-1])]:
 s.frame_set(f);dg=bpy.context.evaluated_depsgraph_get()
 obj=bpy.data.objects['覆雨｜槭枝'];m=verts(obj.evaluated_get(dg).data)
 a=np.memmap(folder/'tree0.pc2','<f','r',offset=32,shape=(len(frame_numbers),len(m),3))
 at=(f-first)//step
 print('TEST',f,at,np.max(abs(m-a[at])), np.argmin(np.mean(abs(m[::96]-a[:,::96]),axis=(1,2))),flush=True)
 assert np.max(abs(m-a[at]))<.00001
s.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(output),relative_remap=False)
for cf in bpy.data.cache_files:cf.filepath=os.path.relpath(root/'cache'/'Rain.abc',output.parent);cf.filepath='//'+cf.filepath
for sn in bpy.data.sounds:sn.filepath='//'+os.path.relpath(root/'檐下听雨.wav',output.parent)
for o in s.objects:
 for m in o.modifiers:
    if m.type=='MESH_CACHE':m.filepath='//'+os.path.relpath(m.filepath,output.parent)
s.render.filepath='//frames/'
if production:
 for txt in bpy.data.texts:
    if txt.name=='制作与复现.md' and (root/'制作与复现.md').exists():txt.clear();txt.write((root/'制作与复现.md').read_text())
bpy.ops.wm.save_as_mainfile(filepath=str(output),relative_remap=False)
