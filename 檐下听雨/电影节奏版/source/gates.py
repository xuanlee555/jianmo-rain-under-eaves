"""Verify cached geometry and the delivered camera's single take in Blender."""
import bpy,sys,csv,os,json,numpy as np
from pathlib import Path
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
root=Path(__file__).resolve().parent.parent
os.chdir(root)
s=bpy.context.scene
track=[]
audit=[]
subjects=[Vector((0.,0.,1.928)),Vector((-.147,-.112,.0)),Vector((-2.244,24.8,-.188)),Vector((.31,63.,.514))]
for f in range(1,265):
 s.frame_set(f);dg=bpy.context.evaluated_depsgraph_get()
 x=[len(bpy.data.objects[name].evaluated_get(dg).data.vertices) for name in ['Cascade','Streaks','Ripples','Garden','Pavement']]
 assert x[0]>0 and x[1]>0 and x[2]==112896 and x[3]>0 and x[4]>0
 audit.append([f,*x])
 c=s.camera
 coords=[]
 for p in subjects:
    pt=world_to_camera_view(s,c,p);coords.extend([round(pt.x*1080,3),round((1-pt.y)*1440,3)])
 track.append([f,round((f-1)/24,5),*list(c.location),c.data.lens,c.data.dof.focus_distance,c.data.dof.aperture_fstop,*coords])
assert audit[-1][1]>150000 and audit[0][1]<1000
assert audit[0][2]==20 and audit[-1][2]>11000
assert len(s.sequence_editor.strips)>=1
assert all(os.path.isfile(bpy.path.abspath(x.filepath)) for x in bpy.data.cache_files)
assert all(os.path.isfile(bpy.path.abspath(x.filepath)) for x in bpy.data.sounds)
assert s.frame_end==264 and s.render.fps==24
(root/'check'/'缓存帧表.json').write_text(json.dumps(audit))
ar=np.array(track,dtype=float)
assert np.allclose(ar[:,5],108)
assert np.all(np.diff(ar[:,3])<=.00001)
assert np.all(np.diff(ar[:,4])>=-.00001)
assert np.allclose(ar[:33,2:6],ar[0,2:6])
assert np.allclose(ar[124:,2:6],ar[-1,2:6])
print('camera u, drop at open, rear basin and lamp at tail',ar[:,8].min(),ar[:,8].max(),ar[0,10:12],ar[-1,12:])
with open(root/'check'/'移机记录.csv','w') as o:
 w=csv.writer(o);w.writerow(['frame','sec','x_BU','y_BU','z_BU','lens_mm','focus_BU','aperture','cup_x_px','cup_y_px','contact_x','contact_y','rear_x','rear_y','lamp_x','lamp_y']);w.writerows(track)
summary={'lens_mm':list(set(ar[:,5])),'camera_position_BU':[ar[0,2:5].tolist(),ar[-1,2:5].tolist()],'track_frames':[int(i)+2 for i in np.flatnonzero(np.diff(ar[:,3])<-.00001)[[0,-1]]],'focus_BU':[float(np.min(ar[:,6])),float(np.max(ar[:,6]))],'cup_u_range':(np.array([ar[:,8].min(),ar[:,8].max()])/1080).tolist(),'max_step_mm':float(np.linalg.norm(np.diff(ar[:,2:5],axis=0),axis=1).max()*100),'dolly_distance_mm':float(np.linalg.norm(np.diff(ar[:,2:5],axis=0),axis=1).sum()*100),'files':{'alembic':[c.filepath for c in bpy.data.cache_files],'sound':[x.filepath for x in bpy.data.sounds]}}
(root/'check'/'机位验证.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n')
s.frame_set(1)
print('Validated all cached objects and camera',audit[0],audit[-1],summary,flush=True)
