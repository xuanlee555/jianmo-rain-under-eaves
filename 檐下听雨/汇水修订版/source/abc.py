import bpy,sys,os,numpy as np,time
from pathlib import Path
root=Path(__file__).resolve().parent.parent
os.chdir(root);sys.path.insert(0,str(root/'source'))
from water import moving,pond,garden,pavement
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene;s.render.fps=24;s.frame_start=1;s.frame_end=264
sampling={}
objs=[]
for name in ['Cascade','Streaks','Ripples','Garden','Pavement']:
    mesh=bpy.data.meshes.new(name)
    o=bpy.data.objects.new(name,mesh);s.collection.objects.link(o)
    # The disabled displacement signals animated evaluated geometry to the Alembic exporter
    mod=o.modifiers.new('Sampler','DISPLACE');mod.strength=0
    o.select_set(True);objs.append(o)
def make_frame(s,*args):
    f=s.frame_current
    for o,(v,tri) in zip(objs,(*moving(f),pond(f),garden(f),pavement(f))):
        m=o.data;m.clear_geometry()
        m.vertices.add(len(v));m.vertices.foreach_set('co',np.ascontiguousarray(v*.01,'f').ravel())
        m.loops.add(3*len(tri));m.loops.foreach_set('vertex_index',np.ascontiguousarray(tri,'i').ravel())
        m.polygons.add(len(tri));m.polygons.foreach_set('loop_start',np.arange(len(tri),dtype='i')*3)
        m.polygons.foreach_set('use_smooth',np.ones(len(tri),dtype=bool));m.update()
    sampling[f]=[f,*[len(o.data.vertices) for o in objs]]
    print(f,'ABC',*[len(o.data.vertices) for o in objs],flush=True)
bpy.app.handlers.frame_change_pre.append(make_frame)
make_frame(s)
bpy.ops.wm.alembic_export(filepath=str(root/'cache'/'Rain.abc'),selected=True,start=1,end=264,uvs=False,normals=False,orcos=False,flatten=True,use_instancing=False,as_background_job=False)
bpy.app.handlers.frame_change_pre.remove(make_frame)
import json
assert len(sampling)==264
(root/'check/汇水帧表.json').write_text(json.dumps([sampling[k] for k in sorted(sampling)]))
print('finished')
