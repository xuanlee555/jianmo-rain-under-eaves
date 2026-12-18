from pathlib import Path
import bpy,os
root=Path(__file__).resolve().parent.parent;os.chdir(root)
s=bpy.context.scene
for name in ('制作与复现.md','时间表.md'):
    txt=bpy.data.texts.get(name) or bpy.data.texts.new(name)
    txt.clear();txt.write((root/name).read_text())
s.timeline_markers.clear()
for f,label in [(1,'蓄珠'),(20,'触水'),(35,'缓退'),(56,'远链'),(92,'石板沾雨'),(124,'机位停稳'),(129,'上盏水膜'),(141,'风过庭院'),(143,'中盏挂丝'),(172,'上段成细股'),(182,'中段成细股'),(195,'最下段接通'),(200,'持续入钵'),(222,'水股渐粗'),(228,'较强水流'),(253,'绵密雨幕')]:
    s.timeline_markers.new(label,frame=f)
s.render.use_persistent_data=False
s.frame_set(1)
bpy.context.preferences.filepaths.save_version=0
s.sequence_editor.strips[0].sound.filepath='//檐下听雨.wav'
s.sequence_editor.strips[0].name='汇水修订版 · 48 kHz'
exec(compile((root/'source/gates.py').read_text(),'gates.py','exec'))
s.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(root/'檐下听雨_汇水修订版.blend'),relative_remap=False)
