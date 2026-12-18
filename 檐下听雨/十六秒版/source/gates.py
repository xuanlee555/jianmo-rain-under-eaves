"""Independent readback from the saved blend. Compare all evaluated frames with the reference."""
import bpy,sys,os,json,csv,numpy as np
from pathlib import Path
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
root=Path(__file__).resolve().parent.parent;os.chdir(root)
s=bpy.context.scene
reference=np.loadtxt(root/'check/原版机位.csv',delimiter=',',skiprows=1)
water=json.loads((root/'check/汇水帧表.json').read_text())
T=np.load('cache/camera.npy')
assert s.frame_start==1 and s.frame_end==384 and s.render.fps==24
assert s.render.resolution_x==1080 and s.render.resolution_y==1440 and s.render.resolution_percentage==100
assert not s.render.use_border
assert all(os.path.isfile(bpy.path.abspath(x.filepath)) for x in bpy.data.sounds)
assert all(os.path.isfile(bpy.path.abspath(x.filepath)) for x in bpy.data.cache_files)
assert len(s.sequence_editor.strips)==1 and s.sequence_editor.strips[0].frame_start==1
assert s.sequence_editor.strips[0].frame_final_duration==384
cache=[]
for i,name in enumerate(['','.001','.002']):
 for typ,base in [('tree','覆雨｜槭枝'),('leaf','积露｜叶片')]:
    o=bpy.data.objects[base+name];m=o.modifiers[0]
    assert m.type=='MESH_CACHE' and m.cache_format=='PC2' and m.filepath.startswith('//')
    path=bpy.path.abspath(m.filepath);n=len(o.data.vertices)
    points=np.memmap(path,dtype='<f',mode='r',offset=32,shape=(384,n,3))
    cache.append((i,o,typ,points))
    print(o.name,m.filepath,n,flush=True)
delta=np.zeros(7)
for f in range(1,385):
 s.frame_set(f);dg=bpy.context.evaluated_depsgraph_get()
 sampled=[len(bpy.data.objects[n].evaluated_get(dg).data.vertices) for n in ['Cascade','Streaks','Ripples','Garden','Pavement']]
 assert water[f-1]==[f,*sampled]
 c=s.camera
 delta[0]=max(delta[0],float(np.max(abs(np.array(c.calc_matrix_camera(dg,x=1080,y=1440)@c.matrix_world.inverted())-T[min(f,264)-1,0]))))
 delta[1]=max(delta[1],float(np.max(abs(np.array([*c.location,c.data.lens,c.data.dof.focus_distance,c.data.dof.aperture_fstop])-reference[min(f,264)-1,2:8]))))
 for i,o,typ,pts in cache:
    e=o.evaluated_get(dg);co=np.empty((len(e.data.vertices),3),'f');e.data.vertices.foreach_get('co',co.ravel())
    delta[2]=max(delta[2],float(np.max(abs(pts[f-1]-co))))
    delta[3]=max(delta[3],float(np.max(np.abs(np.array(e.matrix_world)-T[0,1+i]))))
    if typ=='tree':
        n=len(co)//72
        q=co[12*n:].astype('d').reshape(n,10,6,3).mean(axis=2)
        if f==1:
            if i==0:branches=[]
            pos=np.load(f'cache/rest{i}.npz')['points'][:,:,:3]
            joints={tuple(a): (sidx,k) for sidx,path in enumerate(pos) for k,a in enumerate(path) if k}
            parent=np.array([[k,*joints[tuple(p[0])]] for k,p in enumerate(pos) if tuple(p[0]) in joints])
            assert len(parent)==len(pos)-1
            lengths=np.linalg.norm(np.diff(pos,axis=1),axis=2)
            branches.append((parent,lengths,pos))
        parent,lengths,pos=branches[i]
        length_error=np.max(abs(np.linalg.norm(np.diff(q,axis=1),axis=2)-lengths))
        gap=np.max(np.linalg.norm(q[parent[:,0],0]-q[parent[:,1],parent[:,2]],axis=1))
        delta[4]=max(delta[4],length_error*100)
        delta[5]=max(delta[5],gap*100)
        delta[6]=max(delta[6],np.max(np.abs(q[np.argmax(np.linalg.norm(np.diff(pos,axis=1),axis=2).sum(1)),0]-pos[np.argmax(np.linalg.norm(np.diff(pos,axis=1),axis=2).sum(1)),0]))*100)
assert np.all(delta[:4]<.0001),delta
assert np.all(delta[4:]<.005),delta
report=dict(zip(('camera_matrix','camera_and_dof','pc2_readback_BU','static_transform','length_error_mm','max_joint_gap_mm','root_mm'),delta.tolist()))
report.update(frames=384,water='readback matches 5 new Alembic objects',trees=len(cache)//2)
print('PASS',report,flush=True)
(root/'check/工程逐帧验证.json').write_text(json.dumps(report,indent=2)+'\n')
