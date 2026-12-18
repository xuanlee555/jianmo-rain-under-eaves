"""Prepare the inherited still geometry and a wholly new timeline. No dependency on another project."""
from pathlib import Path
import os,sys
root=Path(__file__).resolve().parent.parent;sys.path.insert(0,str(root/'source'))
from blender_tools import *
from optics import retime
from timeline import option,frames,opening
from basin import branch
objects=['Cascade','Streaks','Ripples','Garden','Pavement','Overflow','Spray']
def prepare(variant=0):
    # The base scene is saved with the new package's relative paths. Preview can also use the source directly.
    for o in s.objects:
        for mod in o.modifiers:
            if mod.type=='MESH_CACHE':
                mod.filepath=str(root/'cache'/'wind'/Path(mod.filepath).name)
    retime()
    radii=np.loadtxt(branch/'settings.txt')[-3:]
    bore_mesh(radii);adjust_copper()
    if (branch/'run.txt').exists():
        params=(branch/'run.txt').read_text().split()
        if len(params)>=16:shape_lips(float(params[14]))
    edge=stone_and_spill(variant)
    cascade=bpy.data.objects['Cascade']
    if not bpy.data.objects.get('Spray'):
        newmesh('Spray',cascade.users_collection[0],cascade.data.materials[0])
    if variant>=2:
        wet_materials(variant)
        if variant>=3:wall_gloss(variant)
        if variant>=5:soak_rock(branch)
        if 'Foam' not in objects:objects.append('Foam')
    for name in objects:
        o=bpy.data.objects[name]
        o.modifiers.clear()
    # A drizzle has lower per-streak opacity near the eaves. Velocity gives the second half of its blur.
    b=next(n for n in bpy.data.materials['08 • 斜雨｜快门拖影'].node_tree.nodes if n.type=='MIX_SHADER')
    b.inputs[0].default_value=.117 if variant<2 else .143
    s.name='檐下听雨｜雨落精修'
    s.frame_start=1;s.frame_end=frames;s.render.fps=24
    s.frame_set(1)
    s.render.use_persistent_data=False;s.render.filepath='//frames/'
    s.render.use_sequencer=False
    # Keep the new sequence independent of any path stored in the original sound strip.
    s.sequence_editor_clear()
    for snd in list(bpy.data.sounds):
        if snd.users==0:bpy.data.sounds.remove(snd)
    return {n:bpy.data.objects[n] for n in objects}
def load_action(targets,f,variant=0):
    from actions import frame_parts
    s.frame_set(f)
    for n,a in frame_parts(f,variant).items():geometry(targets[n].data,*a)
    bpy.context.view_layer.update()
def preview(args):
    import time
    dest,framearg,pct,samples,region,variant=args
    variant=int(variant)
    device();configure(int(pct),int(samples),.04,.156)
    targets=prepare(variant)
    if region=='pool':crop((0,1000,1080,1440))
    elif region=='cup':crop((575,138,1021,1234))
    elif region=='macro':crop((501,186,1013,1308))
    elif region=='front':crop((0,1088,1080,1440))
    elif region=='hit':crop((473,800,1032,1356))
    else:crop(None)
    for f in frame_list(framearg):
        tic=time.time();path=root/'preview'/dest/f'{f:03}.png'
        if os.getenv('SKIP','') and path.exists() and path.stat().st_size>512:continue
        load_action(targets,f,variant)
        print('FRAME',f,'shutter',round(s.render.motion_blur_shutter,3),'jets',len(targets['Cascade'].data.vertices),flush=True)
        save_frame(path.parent,f)
        print('TIME',f,round(time.time()-tic,3),flush=True)
    print('PASS',dest,flush=True)
if __name__=='__main__':preview(sys.argv[sys.argv.index('--')+1:])
