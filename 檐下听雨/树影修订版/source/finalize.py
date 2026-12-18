import bpy,os
from pathlib import Path
root=Path(__file__).resolve().parent.parent
s=bpy.context.scene
txt=bpy.data.texts.get('制作与复现.md') or bpy.data.texts.new('制作与复现.md')
txt.clear();txt.write((root/'制作与复现.md').read_text())
bpy.context.preferences.filepaths.save_version=0
s.frame_set(1)
exec(compile((root/'source/gates.py').read_text(),'gates.py','exec'))
s.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(root/'檐下听雨_树影修订版.blend'),relative_remap=False)
