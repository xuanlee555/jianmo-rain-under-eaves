"""Open the saved scene as an independent process at its current location. No render handlers are needed."""
from pathlib import Path
import bpy,os,sys,json,numpy as np,zlib,csv,wave,math,hashlib,time
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
root=Path(bpy.data.filepath).resolve().parent;os.chdir(root)
s=bpy.context.scene
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
slug=args[0] if args else 'Rain'
tag=args[1] if len(args)>1 else '工程回读'
probes=json.loads((root/'check'/(slug+'-mesh.json')).read_text())
all_f=sorted(int(f) for f in probes)
assert s.render.resolution_x==1080 and s.render.resolution_y==1440 and s.render.resolution_percentage==100
assert s.render.fps==24 and s.frame_start==1 and s.frame_end==504 and not s.render.use_border
assert s.render.use_motion_blur and not s.render.use_sequencer
assert all_f==list(range(all_f[0],all_f[-1]+1))
if slug=='Rain':assert len(all_f)==504
files=bpy.utils.blend_paths(absolute=False,packed=False)
assert all(q.startswith('//') and Path(bpy.path.abspath(q)).is_file() and Path(bpy.path.abspath(q)).resolve().is_relative_to(root) for q in files),files
assert all(m.filepath.startswith('//') for o in s.objects for m in o.modifiers if m.type=='MESH_CACHE')
assert len(bpy.data.cache_files)==1 and all(cf.velocity_name=='.velocities' and cf.velocity_unit=='SECOND' for cf in bpy.data.cache_files)
assert len(s.sequence_editor.strips)==11
tracks=[]
for strip in sorted(s.sequence_editor.strips,key=lambda q:q.channel):
    assert strip.type=='SOUND' and strip.frame_start==1 and int(strip.frame_final_duration)==504 and strip.volume==1
    assert strip.mute==(strip.channel==11),strip.name
    p=bpy.path.abspath(strip.sound.filepath)
    with wave.open(p,'rb') as w:
        assert w.getnchannels()==2 and w.getsampwidth()==3 and w.getframerate()==48000 and w.getnframes()==1008000
    tracks.append(str(Path(p).resolve().relative_to(root)))
sequences=[m for m in bpy.data.images if m.source=='SEQUENCE']
assert len(sequences)==1
tex=next(n for n in bpy.data.objects['钵体｜粗凿玄武岩'].data.materials[0].node_tree.nodes if n.type=='TEX_IMAGE')
iu=tex.image_user
assert iu.frame_duration==504 and iu.frame_start==1 and iu.frame_offset==0 and not iu.use_cyclic and iu.use_auto_refresh
seqfile=Path(bpy.path.abspath(sequences[0].filepath)).resolve()
assert seqfile.name=='trace_001.png'
wet=[]
for i in range(1,505):
    p=seqfile.parent/f'trace_{i:03}.png'
    raw=p.read_bytes()
    assert raw.startswith(b'\x89PNG') and raw[-8:-4]==b'IEND',p
    wet.append(hashlib.sha256(raw).digest())
assert len(set(wet[:320]))==1 and len(set(wet[400:]))>=80
# PC2 data and unchanged joint reference. Vertex order is checked in all six meshes.
cache=[];rigs={}
for i,tail in enumerate(['','.001','.002']):
    rest=np.load(root/f'cache/rest{i}.npz')
    pos=rest['points'][:,:,:3]
    roots={tuple(x): (path,k) for path,d in enumerate(pos) for k,x in enumerate(d) if k}
    links=np.array([[j,*roots[tuple(x[0])]] for j,x in enumerate(pos) if tuple(x[0]) in roots])
    assert len(links)==len(pos)-1
    lengths=np.linalg.norm(np.diff(pos,axis=1),axis=2)
    root_id=int(np.argmax(lengths.sum(axis=1)))
    rigs[i]=pos,links,lengths,root_id
    for name,kind in [('覆雨｜槭枝','tree'),('积露｜叶片','leaf')]:
        o=bpy.data.objects[name+tail];mod=o.modifiers[0]
        assert mod.type=='MESH_CACHE' and mod.cache_format=='PC2'
        path=bpy.path.abspath(mod.filepath)
        n=len(o.data.vertices)
        assert os.path.getsize(path)==32+504*n*3*4
        pts=np.memmap(path,dtype='<f4',mode='r',offset=32,shape=(504,n,3));cache.append((o,i,kind,pts))
def measured(v):
    a=np.empty((len(v),3),'f');v.foreach_get('co',a.ravel());return a
def camera_columns(dg):
    cam=s.camera
    rows=[]
    for p in [(0.,0.,1.974),(-.151,-.113,0),(-2.23,24.8,.14),(.31,63.,.53)]:
        x,y,d=world_to_camera_view(s,cam,Vector(p))
        rows.extend([round(x*1080,3),round((1-y)*1440,3)])
    return [*cam.location,cam.data.lens,cam.data.dof.focus_distance,cam.data.dof.aperture_fstop,s.render.motion_blur_shutter,*rows]
delta=np.zeros(7)
crc_pos=crc_vel=np.float64(0)
crc_n=crc_k=0
rows=[];report=[]
start=time.time()
for f in all_f:
    s.frame_set(f);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
    rows.append([f,round((f-1)/24,5),*camera_columns(dg)])
    expected=probes[str(f)]
    for name,row in expected.items():
        m=bpy.data.objects[name].evaluated_get(dg).data
        assert (len(m.vertices),len(m.polygons))==(row[0],row[1]),(f,name,len(m.vertices),len(m.polygons))
        assert m.polygons[0].use_smooth,(f,name)
        xyz=measured(m.vertices)
        assert np.isfinite(xyz).all()
        indices=np.linspace(0,len(xyz)-1,11,dtype='i')
        delta[0]=max(delta[0],np.max(abs(xyz[indices].astype('d')*100-np.asarray(row[2]))))
        if len(row)>4:
            crc_n+=1
            crc_pos+=int(row[4]==zlib.crc32(xyz.tobytes()))
        if len(row)>3 and len(row[3]):
            attr=m.attributes.get('velocity')
            assert attr is not None,(f,name,'velocity')
            vel=np.empty_like(xyz);attr.data.foreach_get('vector',vel.ravel())
            assert np.isfinite(vel).all()
            delta[1]=max(delta[1],np.max(abs(vel[indices].astype('d')*100-np.asarray(row[3]))))
            if len(row)>5:
                crc_k+=1
                crc_vel+=int(row[5]==zlib.crc32(vel.tobytes()))
    for o,i,kind,pts in cache:
        e=o.evaluated_get(dg);v=measured(e.data.vertices)
        delta[2]=max(delta[2],np.max(abs(v-pts[f-1]))*100)
        if kind=='tree':
            n=len(v)//72
            q=v[n*12:].astype('d').reshape(n,10,6,3).mean(axis=2)
            pos,links,lengths,root_id=rigs[i]
            delta[3]=max(delta[3],np.max(abs(np.linalg.norm(np.diff(q,axis=1),axis=2)-lengths))*100)
            delta[4]=max(delta[4],np.max(np.linalg.norm(q[links[:,0],0]-q[links[:,1],links[:,2]],axis=1))*100)
            delta[5]=max(delta[5],np.max(abs(q[root_id,0]-pos[root_id,0]))*100)
    if f%24==0 or f==all_f[-1]:print('READ',f,'ms',round(1000*(time.time()-start)/len(rows),2),'probe max',delta[:6],flush=True)
assert delta[0]<.00125 and delta[1]<.00052 and delta[2]<.002 and delta[3]<.005 and delta[4]<.005 and delta[5]<.005,delta
arr=np.array(rows)
assert np.all(arr[:,5]==108.)
if len(arr)==504:
    assert np.max(np.diff(arr[:,3]))<1e-5
    moving=np.flatnonzero(abs(np.diff(arr[:,3]))>1e-5)
    assert np.all(np.diff(moving)==1)
    assert np.max(np.abs(arr[224:,2:5]-arr[224,2:5]))<.0001
    assert np.min(arr[:,9])>710 and np.max(arr[:,9])<829
    np.savetxt(root/'check'/('镜头_'+tag+'.csv'),arr,delimiter=',',fmt='%.7f',header='frame,time,x,y,z,lens,focus,aperture,shutter,cupX,cupY,firstX,firstY,rearX,rearY,lampX,lampY',comments='')
    report={'dolly_m':float(np.linalg.norm(np.diff(arr[:,2:5],axis=0),axis=1).sum()*.1),'camera_frames':[int(moving[0]+2),int(moving[-1]+2)],
            'max_step_mm':float(np.linalg.norm(np.diff(arr[:,2:5],axis=0),axis=1).max()*100)}
else:report={}
report.update(dict(zip(['position_probe_mm','velocity_probe_mm_s','pc2_mm','branch_length_mm','junction_mm','root_mm'],delta[:6].tolist())))
report.update(frames=len(rows),groups=list(expected.keys()),wind_tracks=6,relative_assets=sorted(set(files)),lens_mm=108,
              wet_sequence_frames=len(wet),wet_sequence_unique=len(set(wet)),tracks=tracks,
              crc_positions=[int(crc_pos),crc_n],crc_velocities=[int(crc_vel),crc_k])
(root/'check'/(tag+'.json')).write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
print('PASS',report,flush=True)
