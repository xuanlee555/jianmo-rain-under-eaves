import bpy,numpy as np,os,sys,time,subprocess
from pathlib import Path
root=Path(__file__).resolve().parent.parent;os.chdir(root)
args=sys.argv[sys.argv.index('--')+1:]
name=args[0];dest=root/'preview'/name
test=name in ('light','firm')
s=bpy.context.scene
prefs=bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='METAL';prefs.refresh_devices()
for d in prefs.devices:d.use=d.type=='METAL'
if any(d.use for d in prefs.devices):s.cycles.device='GPU'
if test:
    s.render.use_border=True
    s.render.use_crop_to_border=True
    s.render.border_min_x=0;s.render.border_max_x=704/1080
    s.render.border_min_y=1-512/1440;s.render.border_max_y=1
    s.render.resolution_percentage=50
    s.cycles.samples=7
    s.render.use_persistent_data=True
    fs=list(range(115,265,2))
else:
    s.render.resolution_percentage=100
    s.render.use_persistent_data=False
    fs=[int(k) for k in args[1].split(',')] if ':' not in args[1] else list(range(*map(int,args[1].split(':'))))
    if name=='full':dest=root/'frames'
    if name=='top':
        s.render.use_border=True;s.render.use_crop_to_border=True
        s.render.border_min_x=0.;s.render.border_max_x=1.
        s.render.border_min_y=.5;s.render.border_max_y=1.
        dest=root/'cache'/'top'
dest.mkdir(parents=True,exist_ok=True)
for f in fs:
    file=dest/f'{f:03d}.png'
    if file.is_file() and file.stat().st_size>60:
        with open(file,'rb') as q:
            q.seek(-12,2)
            if q.read()[4:8]==b'IEND':continue
    start=time.time();s.frame_set(f)
    s.render.filepath=str(file)
    bpy.ops.render.render(write_still=True)
    if name=='top':
        try:subprocess.run([str(root/'.venv/bin/python'),'source/validate.py',str(f),str(file)],check=True)
        except Exception:
            file.replace(root/'logs'/('bad-'+file.name))
            raise
    print('SAVED',f,round(time.time()-start,2),flush=True)
