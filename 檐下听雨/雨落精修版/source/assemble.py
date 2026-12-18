"""Bind the generated cache to a clean copy of the approved garden and camera."""
from pathlib import Path
import bpy,sys,os,numpy as np,json
root=Path(__file__).resolve().parent.parent;sys.path.insert(0,str(root/'source'));os.chdir(root)
from scene_take import prepare,load_action
from blender_tools import configure,crop,s,device,save_frame
from timeline import frames,opening
from basin import branch
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
test=bool(args)
slug,initial=(args[0],int(args[1])) if test else ('Rain',1)
target=root/(('测试_'+slug+'.blend') if test else '檐下听雨_雨落精修版.blend')
configure(100,80,.021,.151);crop(None)
bpy.context.preferences.filepaths.save_version=0
obs=prepare(5);load_action(obs,initial,5)
bpy.ops.cachefile.open(filepath=str(root/'cache'/(slug+'.abc')))
cf=next(x for x in bpy.data.cache_files if x.filepath.endswith(slug+'.abc'))
cf.velocity_unit='SECOND';cf.velocity_name='.velocities'
for n,o in obs.items():
    md=o.modifiers.new('逐帧水体｜'+n,'MESH_SEQUENCE_CACHE')
    md.cache_file=cf;md.object_path='/'+n+'/'+n
    md.use_vertex_interpolation=n in ('Ripples','Overflow')
    o['说明']={'Cascade':'同域粒子｜三盏内外、滴珠与出水','Streaks':'三层斜雨','Ripples':'钵内毛细波与短波回流',
        'Overflow':'低点越流，石面输运','Garden':'远庭两链','Pavement':'阶面水雾','Spray':'飞溅与游离小滴','Foam':'冲击含气与退泡'}[n]
s.timeline_markers.clear()
for f,label in [(1,'聚珠'),(18,'第一滴'),(65,'轻滴'),(68,'定焦缓退'),(91,'叠圈'),(148,'第四滴'),(160,'雨到远庭'),(190,'后链接水'),(213,'穿环'),(224,'机位停稳'),(248,'逐盏蓄水'),(292,'断续入钵'),(338,'瓣口初溢'),(386,'水声渐满'),(418,'石沿回水'),(449,'风过树梢'),(487,'雨未歇')]:
    s.timeline_markers.new(label,frame=f)
for name in ('制作与复现.md','时间表.md'):
    p=root/name
    if p.exists():
        x=bpy.data.texts.get(name) or bpy.data.texts.new(name);x.clear();x.write(p.read_text())
s.sync_mode='FRAME_DROP';s.render.use_sequencer=False;s.render.image_settings.color_depth='16'
s.frame_set(initial)
s.render.filepath=str(root/'frames')+'/'
# Write a clean base path before inserting sound, so the VSE strip stores a relative directory as well.
bpy.ops.wm.save_as_mainfile(filepath=str(target),relative_remap=True)
audio=root/('preview/ensembleL_final/檐下听雨.wav' if test else '檐下听雨.wav')
seq=s.sequence_editor_create()
files=sorted((audio.parent/'声部').glob('*.wav'))
assert len(files)==10
tracks=[]
for ch,path in enumerate(files,1):
    strip=seq.strips.new_sound(path.stem,str(path),ch,1)
    strip.volume=1.;strip.mute=False
    tracks.append((strip,path))
# The alternate, already summed source is muted. Enable one version at a time.
track=seq.strips.new_sound('母带参考｜默认静音',str(audio),11,1)
track.mute=True
tracks.append((track,audio))
for strip,path in tracks:assert int(strip.frame_final_duration)==frames
s.frame_end=frames;s.frame_start=1;s.frame_set(initial)
s.render.use_sequencer=False;s.render.filepath='//frames/'
bpy.ops.file.make_paths_relative()
for o in s.objects:
    for m in o.modifiers:
        if m.type=='MESH_CACHE':m.filepath='//cache/wind/'+Path(m.filepath).name
cf.filepath='//cache/'+slug+'.abc'
for strip,path in tracks:strip.sound.filepath='//'+str(path.relative_to(root))
for im in bpy.data.images:
    if im.source=='SEQUENCE':im.filepath='//'+str((branch/'wet'/'trace_001.png').relative_to(root))
for area in bpy.context.screen.areas if bpy.context.screen else []:
    if area.type=='VIEW_3D':
        v=area.spaces.active;v.region_3d.view_perspective='CAMERA';v.region_3d.view_camera_zoom=3.8
        v.overlay.show_overlays=False;v.shading.type='SOLID'
bpy.context.view_layer.objects.active=s.camera
for o in bpy.context.selected_objects:o.select_set(False)
s.camera.select_set(True)
s.frame_set(initial)
s.render.use_persistent_data=False
bpy.ops.wm.save_as_mainfile(filepath=str(target),relative_remap=False)
print('PATHS',bpy.utils.blend_paths(absolute=False,packed=False),flush=True)
print('SAVED',target,flush=True)
