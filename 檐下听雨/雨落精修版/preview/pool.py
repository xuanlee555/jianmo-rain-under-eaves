from pathlib import Path
import sys,os
root=Path(__file__).resolve().parent.parent;sys.path.insert(0,str(root/'source'))
from blender_tools import *
device()
args=sys.argv[sys.argv.index('--')+1:]
case,tag,frames,pct,samples,region,shutter,variant=args
os.environ['WATER_CASE']=case
from basin import pond,overflow,spray_data
from meshes import beads,merge,part
s.frame_end=384
configure(int(pct),int(samples),.037,float(shutter))
if region=='pool':crop((0,990,1080,1440))
if region=='low':crop((386,395,1060,1440))
if region=='front':crop((0,1100,1080,1440))
op=bpy.data.objects['Ripples'];op.modifiers.clear()
o=bpy.data.objects['Cascade'];o.modifiers.clear()
radii=np.loadtxt(root/'cache'/case/'settings.txt')[-3:]
bore_mesh(radii)
adjust_copper()
edge=stone_and_spill(int(variant))
for f in frame_list(frames):
    s.frame_set(min(max(1,f-120),384))
    d=np.load(root/'cache'/case/f'fluid{f:03}.npz')
    geometry(o.data,*merge([part(d['v'],d['f'],d['vel']),beads(spray_data(f),10)]))
    geometry(op.data,*pond(f))
    geometry(edge.data,*overflow(f,int(variant)))
    bpy.context.view_layer.update()
    save_frame(root/'preview'/tag,f)
print('PASS',tag)
