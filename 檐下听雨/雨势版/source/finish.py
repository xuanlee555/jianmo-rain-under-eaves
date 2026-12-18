"""Add synchronized timeline sound and check warm-reloading an Alembic-backed project."""
import bpy,sys,os,json
from pathlib import Path
root=Path(__file__).resolve().parent.parent
os.chdir(root)
s=bpy.context.scene
seq=s.sequence_editor_create()
if not seq.strips.get('檐下听雨 · 48kHz'):
 strip=seq.strips.new_sound('檐下听雨 · 48kHz',str(root/'檐下听雨.wav'),1,1)
 strip.sound.filepath='//檐下听雨.wav'
s.render.use_sequencer=False
s.frame_start=1;s.frame_end=192
s.sync_mode='FRAME_DROP'
for cf in bpy.data.cache_files:cf.filepath='//cache/Rain.abc'
for pb in bpy.data.cache_files:assert os.path.isfile(bpy.path.abspath(pb.filepath))
audit_script=root.parent.parent/'vendor/blender/scenario-blender-expert/scripts'
if (audit_script/'bx_audit.py').is_file():
 sys.path.insert(0,str(audit_script))
 import bx_audit
 report={}
 for o in s.objects:
    if o.name.startswith(('莲盏 ','钵体｜')):
        report[o.name]=bx_audit.deliverable([o],profile='render')
        print('GATE',o.name,report[o.name]['pass'],report[o.name]['errors'],report[o.name]['warnings'])
 (root/'check'/'工程检查.json').write_text(json.dumps(report,indent=2,ensure_ascii=False,default=str)+'\n')
audit=[]
for f in range(1,193):
 s.frame_set(f);dg=bpy.context.evaluated_depsgraph_get()
 x=[len(bpy.data.objects[name].evaluated_get(dg).data.vertices) for name in ['Cascade','Streaks','Ripples']]
 assert x[0]>0 and x[1]>0 and x[2]==112896
 audit.append([f,*x])
assert audit[-1][1]>150000 and audit[0][1]<1000
(root/'check'/'缓存帧表.json').write_text(json.dumps(audit))
s.frame_set(1)
if (root/'制作与复现.md').exists():
 text=bpy.data.texts.get('制作与复现.md') or bpy.data.texts.new('制作与复现.md')
 text.clear();text.write((root/'制作与复现.md').read_text())
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'檐下听雨_雨势版.blend'),relative_remap=False)
print('RELINKED',list((s.name,s.filepath) for s in bpy.data.sounds),audit[0],audit[-1],flush=True)
