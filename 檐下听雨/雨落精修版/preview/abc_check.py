import bpy,os,sys,json,numpy as np
from pathlib import Path
root=Path(__file__).resolve().parent.parent;sys.path.insert(0,str(root/'source'))
from blender_tools import s,device,configure,crop,save_frame
rows=json.loads((root/'check'/'Small-mesh.json').read_text())
o=bpy.data.objects
print('ASSETS',bpy.utils.blend_paths(absolute=False,packed=False),flush=True)
for a in bpy.data.images:
    if a.source=='SEQUENCE':
        print(a.name,a.filepath)
for f,row in rows.items():
    s.frame_set(int(f));bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
    for n,record in row.items():
        expected=np.array(record[2])
        m=o[n].evaluated_get(dg).data
        assert len(m.vertices)==record[0] and len(m.polygons)==record[1],(n,f,len(m.vertices),record[:2])
        idx=np.linspace(0,len(m.vertices)-1,11,dtype='i')
        actual=np.array([m.vertices[i].co[:] for i in idx])*100
        error=np.max(abs(expected-actual))
        vel=0.
        if len(record)>3:
            assert m.attributes.get('velocity'),(n,list(m.attributes.keys()))
            vu=np.array([m.attributes.get('velocity').data[i].vector[:] for i in idx])*100
            vel=np.max(abs(vu-np.array(record[3])))
        if f==min(rows):print(n,len(m.vertices),error,vel,list(m.attributes.keys()),m.polygons[0].use_smooth)
        assert error<.00125 and vel<.00052,(n,error,vel)
    print('VERIFIED',f,flush=True)
s.frame_set(460);device();configure(62,17,.04,.158);crop((0,1088,1080,1440))
save_frame(root/'preview'/'cachetest',460)
print('CACHE PASSED')
