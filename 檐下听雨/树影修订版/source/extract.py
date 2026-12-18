from pathlib import Path
import bpy,numpy as np,os
root=Path(__file__).resolve().parent.parent
os.chdir(root)
s=bpy.context.scene
s.frame_set(1);dg=bpy.context.evaluated_depsgraph_get()
for i,suffix in enumerate(['','.001','.002']):
 t=bpy.data.objects['覆雨｜槭枝'+suffix];l=bpy.data.objects['积露｜叶片'+suffix]
 p=np.array([[(*pt.co[:3],pt.radius*.01) for pt in k.points] for k in t.data.splines],dtype=float)
 tmesh=t.evaluated_get(dg).to_mesh()
 v=np.empty(len(tmesh.vertices)*3,'f');tmesh.vertices.foreach_get('co',v);v=v.reshape(-1,3)
 u=np.empty(len(l.data.vertices)*3,'f');l.data.vertices.foreach_get('co',u);u=u.reshape(-1,3)
 print(i,len(p),v.shape,u.shape,len(tmesh.polygons),tmesh.polygons[0].vertices[:],tmesh.polygons[-1].vertices[:])
 print('spline tube test', v[:72].reshape(-1,6,3).mean(1))
 print(p[0])
 np.savez('cache/rest%d.npz'%i,points=p,branch=v,leaves=u)
 t.evaluated_get(dg).to_mesh_clear()
frames=[]
for f in range(1,265):
 s.frame_set(f); dg=bpy.context.evaluated_depsgraph_get()
 P=s.camera.calc_matrix_camera(dg,x=1080,y=1440)@s.camera.matrix_world.inverted()
 frames.append([np.array(P),*[np.array(bpy.data.objects['覆雨｜槭枝'+d].matrix_world) for d in ('','.001','.002')]])
np.save('cache/camera.npy',np.array(frames))
