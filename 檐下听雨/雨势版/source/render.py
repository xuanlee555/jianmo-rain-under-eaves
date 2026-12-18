import bpy,os,sys,time
from pathlib import Path
root=Path(__file__).resolve().parent.parent;os.chdir(root)
args=sys.argv[sys.argv.index('--')+1:]
pct,samples,dest,frames=args
s=bpy.context.scene
prefs=bpy.context.preferences.addons['cycles'].preferences
try:
 prefs.compute_device_type='METAL';prefs.refresh_devices()
 for d in prefs.devices:d.use=d.type=='METAL'
 if any(d.use for d in prefs.devices):s.cycles.device='GPU'
except:pass
s.render.resolution_percentage=int(pct);s.cycles.samples=int(samples)
s.render.use_persistent_data=True
fs=[int(i) for i in frames.split(',')] if ':' not in frames else list(range(*map(int,frames.split(':'))))
for frame in fs:
 file=root/dest/f'{frame:03}.png'
 if file.exists() and 'skip' in os.environ:continue
 st=time.time();s.frame_set(frame)
 print('START',frame,'GPU',s.cycles.device,'cascade v',len(bpy.data.objects['Cascade'].evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices),flush=True)
 s.render.filepath=str(file);bpy.ops.render.render(write_still=True)
 print('FINISH',frame,round(time.time()-st,2),flush=True)
