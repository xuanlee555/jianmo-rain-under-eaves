"""Native Alembic export with world-space velocity and a per-frame geometric digest for migration tests."""
import os,bpy,sys,json,math,time,numpy as np,zlib
from pathlib import Path
root=Path(__file__).resolve().parent.parent
os.chdir(root);sys.path.insert(0,str(root/'source'))
from actions import frame_parts
from timeline import frames as frame_count
from basin import case
from blender_tools import geometry,newmesh
# Optionally write an independent range for the migration / velocity test.
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
lo,hi,slug=(int(args[0]),int(args[1]),args[2]) if args else (1,frame_count,'Rain')
variant=5
sampling={}
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene;s.render.fps=24;s.frame_start=lo;s.frame_end=hi
s.frame_set(lo)
names=('Cascade','Streaks','Ripples','Garden','Pavement','Overflow','Spray','Foam')
targets={}
for key in names:
    o=newmesh(key,s.collection)
    # Keep the exporter sampling time-varying geometry on every frame.
    m=o.modifiers.new('Clock','DISPLACE');m.strength=0
    o.select_set(True);targets[key]=o
def state(s,*args):
    f=s.frame_current
    if not lo<=f<=hi:return
    begin=time.time()
    records={}
    for n,(v,tri,vel) in frame_parts(f,variant).items():
        o=targets[n]
        assert np.isfinite(v).all() and np.isfinite(vel).all() and len(v)==len(vel)
        assert len(v)>0 and len(tri)>0 and tri.min()>=0 and tri.max()<len(v)
        # Non-advecting contact fields have coherent topology and subpixel deformation.
        velocity=vel if n not in ('Ripples','Overflow') else None
        geometry(o.data,v,tri,velocity)
        # Save reproducible, spatially distributed probes, not a platform-specific mesh pointer.
        idx=np.linspace(0,len(v)-1,11,dtype='i')
        row=[len(v),len(tri),v[idx].round(4).tolist()]
        row.append(vel[idx].round(4).tolist() if velocity is not None else [])
        row.append(zlib.crc32(np.ascontiguousarray(v*.01,'<f4').tobytes()))
        row.append(zlib.crc32(np.ascontiguousarray(vel*.01,'<f4').tobytes()) if velocity is not None else None)
        records[n]=row
    assert set(records)==set(names)
    sampling[f]=records
    print(f,*(records[n][0] for n in names),round(time.time()-begin,3),flush=True)
state(s)
bpy.app.handlers.frame_change_pre.append(state)
try:
    bpy.ops.wm.alembic_export(filepath=str(root/'cache'/(slug+'.abc')),start=lo,end=hi,selected=True,uvs=False,
        normals=False,orcos=False,vcolors=False,flatten=True,use_instancing=False,as_background_job=False)
finally:
    bpy.app.handlers.frame_change_pre.remove(state)
assert len(sampling)==hi+1-lo
(root/'check'/(slug+'-mesh.json')).write_text(json.dumps(sampling,separators=(',',':')))
print('PASS',len(sampling),slug,case,flush=True)
