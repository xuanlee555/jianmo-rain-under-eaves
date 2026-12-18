import bpy,os,numpy as np
s=bpy.context.scene
print('VERSION',bpy.app.version,s.name)
for i in s.collection.children:print(i.name,len(i.objects))
for o in s.objects:
 if o.name in ['Cascade','Pavement','Garden','Streaks','Ripples','莲盏 1','钵体｜粗凿玄武岩','砾粒｜湿石','露珠｜瓣上','覆雨｜槭枝','积露｜叶片'] or o.type=='LIGHT':
    print(o.name,o.type,tuple(o.location), [m.name for m in getattr(o.data,'materials',[])],[(m.type,getattr(m,'object_path','')) for m in o.modifiers])
    if o.type=='LIGHT':print(o.data.energy,o.data.size,o.data.size_y)
print('file paths',list(bpy.utils.blend_paths(absolute=False,packed=False))[:30])
print('sample',s.cycles.samples,s.render.use_motion_blur, s.cycles.adaptive_threshold,s.cycles.adaptive_min_samples,s.cycles.max_bounces)
print('seq',[(strip.name,strip.type) for strip in s.sequence_editor.strips],len(bpy.data.actions))
print('old data',list(bpy.data.texts.keys()))
print('CF', [(x.name,x.filepath,x.velocity_name,x.velocity_unit) for x in bpy.data.cache_files])
print('meshes', list(bpy.data.objects['Cascade'].data.attributes.keys()))
print('abc',bpy.ops.wm.alembic_export.__doc__)
print('MAT', [(m.name, m.users) for m in bpy.data.materials if m.users and m.node_tree and m.node_tree.animation_data and m.node_tree.animation_data.action][:100])
print('camera',s.camera.name,s.camera.data.dof.focus_object)
print('rigs',[(o.name, o.type) for o in s.objects if o.animation_data and o.animation_data.action][:80])
