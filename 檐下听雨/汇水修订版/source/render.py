import bpy,os,sys,time,subprocess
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
s.render.use_persistent_data=False
fs=[int(i) for i in frames.split(',')] if ':' not in frames else list(range(*map(int,frames.split(':'))))
for frame in fs:
 file=root/dest/f'{frame:03}.png'
 if file.is_file() and 'skip' in os.environ and file.stat().st_size>64:
    with open(file,'rb') as existing:
        existing.seek(-12,2)
        if existing.read()[4:8]==b'IEND':continue
 st=time.time();s.frame_set(frame)
 print('START',frame,'GPU',s.cycles.device,'cascade v',len(bpy.data.objects['Cascade'].evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices),flush=True)
 s.render.filepath=str(file);bpy.ops.render.render(write_still=True)
 if int(pct)==100 and dest=='frames':
    try:
        subprocess.run([str(root/'.venv/bin/python'),str(root/'source/validate_frame.py'),str(file)],check=True)
    except Exception:
        if file.exists():file.replace(root/'logs'/('failed_'+file.name))
        raise
 print('FINISH',frame,round(time.time()-st,2),flush=True)
