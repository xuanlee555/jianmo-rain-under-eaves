import bpy,os,sys,numpy as np
from pathlib import Path
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
s=bpy.context.scene
root=Path(__file__).resolve().parent.parent
os.chdir(root)
frames=[1,34,42,51,58,69,73,82,92,118,124,143,156,205,223,259]
for f in frames[:1]:
 s.frame_set(f);dg=bpy.context.evaluated_depsgraph_get()
 for o in s.objects:
    if o.name.startswith(('覆雨','积露','迎风','簌动','庭石｜苔与灌木')):
      print(o.name,o.type,[m.type for m in o.modifiers],o.location,list(o.rotation_euler),o.parent and o.parent.name)
      if o.type=='CURVE':
        q=o.data
        print('  shape',len(q.splines),[len(q.splines[i].points) for i in [0,-1]],q.bevel_depth,q.bevel_resolution,q.use_fill_caps)
        me=o.evaluated_get(dg).to_mesh()
        print('  mesh',len(me.vertices),len(me.polygons),len(me.vertices)/len(q.splines))
        print('  first spline',q.splines[0].points[0].co,q.splines[0].points[0].radius,q.splines[0].points[1].co)
        print('  first V',[(j,list(np.round(v.co,3))) for j,v in enumerate(me.vertices[:8])])
        print('  cross', np.mean([v.co[:] for v in me.vertices[:6]],0))
        print('  last P',q.splines[-1].points[0].co)
      if o.type=='MESH':print('  mesh',len(o.data.vertices),len(o.data.polygons))
 print('CACHE',[(c.name,c.filepath) for c in bpy.data.cache_files])
 print('audio',[(a.name,a.filepath) for a in bpy.data.sounds])
 print('scene',s.cycles.samples,s.render.resolution_percentage,s.camera.name)
for f in frames:
 s.frame_set(f)
 print('frame',f)
 for o in s.objects:
    if o.name.startswith(('覆雨','积露')):
      me=o.data
      if o.type=='CURVE':v=[p.co[:3] for l in me.splines for p in l.points]
      else: v=[p.co[:] for p in list(me.vertices)[::4]]
      T=s.camera.calc_matrix_camera(bpy.context.evaluated_depsgraph_get(),x=1080,y=1440) @s.camera.matrix_world.inverted()@o.matrix_world
      v=np.array(v);z=v@np.array(T)[:,:3].T+np.array(T)[:,3];q=(z[:,:2]/z[:,3:]+1)*[540,-720]+[0,1440]
      print(o.name,np.min(q,axis=0).round(),np.max(q,axis=0).round(),len(q[(q[:,0]>=0)&(q[:,0]<1080)&(q[:,1]>0)]), 'max in-frame y',np.max(q[(q[:,0]>=-30)&(q[:,0]<=1110),1],initial=-1).round())
