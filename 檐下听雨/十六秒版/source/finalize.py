from pathlib import Path
import bpy,os
root=Path(__file__).resolve().parent.parent;os.chdir(root)
s=bpy.context.scene
for name in ('制作与复现.md','时间表.md'):
    txt=bpy.data.texts.get(name) or bpy.data.texts.new(name)
    txt.clear();txt.write((root/name).read_text())
s.timeline_markers.clear()
for f,label in [(1,'蓄珠'),(20,'触水'),(35,'缓退'),(56,'远链'),(92,'石板沾雨'),(124,'机位停稳'),(129,'上盏水膜'),(141,'风过庭院'),(143,'中盏挂丝'),(191,'串滴'),(208,'上段成股'),(217,'中段成股'),(236,'下盏接通'),(238,'持续入钵'),(270,'渐入强雨'),(291,'杯边溢水'),(320,'风过树冠'),(365,'雨声未歇')]:
    s.timeline_markers.new(label,frame=f)
s.render.use_persistent_data=False
s.frame_set(1)
bpy.context.preferences.filepaths.save_version=0
seq=s.sequence_editor_create()
for strip in list(seq.strips):
    if strip.type=='SOUND':seq.strips.remove(strip)
for snd in list(bpy.data.sounds):
    if not snd.users:bpy.data.sounds.remove(snd)
strip=seq.strips.new_sound('檐下听雨 · 16秒 · 48 kHz',str(root/'檐下听雨.wav'),1,1)
strip.sound.filepath='//檐下听雨.wav'
s.render.use_sequencer=False
s.frame_end=384
assert abs(strip.frame_final_duration-384)<.1,strip.frame_final_duration
exec(compile((root/'source/gates.py').read_text(),'gates.py','exec'))
s.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(root/'檐下听雨_16秒.blend'),relative_remap=False)
