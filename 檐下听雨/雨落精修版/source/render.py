"""Render in independent batches. The .blend supplies physical shutter, 16-bit output, lens and look."""
from pathlib import Path
import os,sys,bpy,time,json
root=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(root/'source'));os.chdir(root)
from blender_tools import s,device,crop,frame_list
from struct import unpack
pct,samples,dest,sequence=sys.argv[sys.argv.index('--')+1:]
percent=int(pct);samples=int(samples)
folder=root/dest;folder.mkdir(parents=True,exist_ok=True)
def complete(file):
    if not file.exists() or file.stat().st_size<4200:return False
    with open(file,'rb') as fh:
        header=fh.read(28)
        fh.seek(-12,2);tail=fh.read(12)
    return (header.startswith(b'\x89PNG') and tail[4:8]==b'IEND' and
        unpack('>II',header[16:24])==(1080*percent//100,1440*percent//100) and
        (percent!=100 or header[24]==16))
device();crop(None)
s.render.resolution_percentage=percent
s.render.image_settings.color_depth='16' if percent==100 else '8'
s.render.image_settings.color_mode='RGB'
s.cycles.samples=samples
s.cycles.adaptive_min_samples=min(16,samples) if percent==100 else min(5,samples)
s.cycles.adaptive_threshold=.021 if percent==100 else .051
s.render.use_sequencer=False;s.render.use_persistent_data=False
assert s.render.use_motion_blur
stats=[]
for f in frame_list(sequence):
    target=folder/f'{f:03d}.png'
    if os.environ.get('SKIP','') and complete(target):continue
    tic=time.time()
    s.frame_set(f);dg=bpy.context.evaluated_depsgraph_get()
    n=len(bpy.data.objects['Cascade'].evaluated_get(dg).data.vertices)
    print('START',f,'jets',n,'shutter',s.render.motion_blur_shutter,flush=True)
    temp=folder/f'.take_{f:03d}.png'
    s.render.filepath=str(temp);bpy.ops.render.render(write_still=True)
    assert complete(temp),(f,temp)
    temp.replace(target)
    elapsed=round(time.time()-tic,3)
    print('FINISH',f,elapsed,flush=True)
    stats.append([f,elapsed])
print('PASS batch',sequence,stats,flush=True)
