import bpy,os
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene;s.render.fps=24
bpy.ops.wm.alembic_import(filepath=os.path.abspath("cache/Rain.abc"),as_background_job=False)
for f in [1,22,36,53,83,96]:
 s.frame_set(f); dg=bpy.context.evaluated_depsgraph_get()
 for o in s.objects:
    e=o.evaluated_get(dg)
    print(f,o.name,[m.type for m in o.modifiers],len(e.data.vertices),e.data.vertices[0].co,e.data.polygons[0].use_smooth, e.data.polygons[len(e.data.polygons)//2].normal)
