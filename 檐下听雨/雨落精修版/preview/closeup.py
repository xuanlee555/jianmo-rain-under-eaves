from pathlib import Path
import sys,os
root=Path(__file__).resolve().parent.parent;sys.path.insert(0,str(root/'source'))
from blender_tools import *
device()
args=sys.argv[sys.argv.index('--')+1:]
case,tag,frames,pct,samples,region,shutter=args
s.frame_end=384
configure(int(pct),int(samples),.040,float(shutter))
if region=='cup':crop((586,195,977,1100))
elif region=='pool':crop((0,1010,1080,1440))
elif region=='both':crop((555,165,1009,1440))
elif region=='low':crop((595,478,984,1305))
o=bpy.data.objects['Cascade']
o.modifiers.clear()
radii=np.loadtxt(root/'cache'/case/'settings.txt')[-3:]
bore_mesh(radii)
if 'orig' not in tag:adjust_copper()
for f in frame_list(frames):
    s.frame_set(min(max(1,f-120),384))
    d=np.load(root/'cache'/case/f'fluid{f:03}.npz')
    geometry(o.data,d['v'],d['f'],d['vel'])
    bpy.context.view_layer.update()
    save_frame(root/'preview'/tag,f)
print('PASS',tag)
