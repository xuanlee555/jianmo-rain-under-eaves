"""Make a light local pre-hero base from the earlier read-only scene. This is separate from the production rebuild."""
import bpy,os,sys
from pathlib import Path
root=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(root/'source'))
s=bpy.context.scene;s.frame_set(1)
s.sequence_editor_clear()
for t in list(bpy.data.texts):bpy.data.texts.remove(t)
for o in bpy.data.objects:
    for m in list(o.modifiers):
        if m.type=='MESH_SEQUENCE_CACHE':
            o.modifiers.remove(m)
            o.data.clear_geometry()
        elif m.type=='MESH_CACHE':
            m.filepath='//../cache/wind/'+Path(m.filepath).name
    for k in ('说明','wind'):
        if k in o and '16' in str(o[k]):del o[k]
bpy.data.orphans_purge(do_recursive=True)
s.timeline_markers.clear()
s.name='雨庭与乌铜｜底景'
s.render.filepath='//../frames/'
s.render.use_sequencer=False
s.render.use_persistent_data=False
s.frame_set(1)
print('ORIGIN',bpy.app.version,len(s.objects),bpy.utils.blend_paths(absolute=False,packed=False),flush=True)
for n in ('Cascade','Streaks','Ripples','Garden','Pavement'):
    o=bpy.data.objects[n];print(n,o.data.materials.keys())
    assert len(o.data.materials)==1
assert not bpy.data.cache_files and not bpy.data.sounds
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'source'/'雨庭底稿.blend'),relative_remap=False)
print('PASS template',bpy.utils.blend_paths(absolute=True,packed=False))
