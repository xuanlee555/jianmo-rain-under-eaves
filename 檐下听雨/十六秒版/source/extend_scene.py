"""Continue the wet paving, lantern and light shrub motions, keeping the lens and camera."""
import bpy,os,math,numpy as np
from pathlib import Path
root=Path(__file__).resolve().parent.parent;os.chdir(root)
s=bpy.context.scene
s.frame_end=384;s.frame_start=1;s.render.fps=24
s.render.use_persistent_data=False
s.frame_set(265)
def extend(socket,series):
    for t,x in series:
        socket.default_value=x
        socket.keyframe_insert(data_path='default_value',frame=1+round(24*t))
for mat in bpy.data.materials:
    if not mat.node_tree:continue
    if mat.name.startswith(('积水的青石板','旧檐阶')):
        print(mat.name,flush=True)
        for n in mat.node_tree.nodes:
            if n.type=='TEX_NOISE' and n.noise_dimensions=='4D':
                extend(n.inputs['W'],[(11.72,12.36),(12.72,14.19),(13.31,15.63),(14.69,18.57),(16.04,21.37),(16.4,22.13)])
            elif n.type=='MATH' and n.operation=='SUBTRACT' and abs(n.inputs[1].default_value-124)<.1:
                extend(n.inputs[1],[(11.87,142.1),(13.24,169.3),(14.15,188.4),(15.46,212.15),(16.35,229.71)])
            elif n.type=='BUMP' and abs(n.inputs['Strength'].default_value-.68)<.01:
                extend(n.inputs['Strength'],[(11.86,.734),(12.33,.697),(13.31,.769),(13.98,.721),(14.68,.751),(15.31,.694),(16.08,.74)])
            elif n.type=='BSDF_PRINCIPLED':
                extend(n.inputs['Coat Roughness'],[(11.48,.059),(11.96,.064),(12.66,.060),(13.27,.068),(14.67,.058),(15.37,.064),(16,.063)])
    if mat.name.startswith('庭灯｜透纸'):
        b=next(n for n in mat.node_tree.nodes if n.type=='EMISSION')
        extend(b.inputs['Strength'],[(11.67,.927),(12.26,.954),(12.96,.911),(13.41,.935),(14.47,.941),(15.06,.915),(16,.944)])
# Only the distant ground shrubs have a separate pivot. The crowns themselves use PC2.
from mathutils import Vector
for idx,o in enumerate([o for o in s.objects if o.name.startswith('簌动的灌木')]):
    base=np.array(o.rotation_euler)
    for f in range(268,390,3):
        t=(f-1)/24
        a=t-.08*idx
        wind=sum(h*math.exp(-((a-c)/w)**2) for c,h,w in [(11.69,.32,.38),(13.16,.47,.39),(13.7,.24,.32),(14.49,.26,.46),(15.61,.18,.44)])
        u=min(1,max(0,(t-11)/.53))
        k=.36*(.0041*math.sin(a*2.43+idx)+.0051*math.sin(a*3.58)+(wind+.27)*(.042+.013*math.cos(a*9.72)))
        o.rotation_euler=base*(1-u)+np.array([.29*k,-k,.24*k])*u
        o.keyframe_insert('rotation_euler',frame=f)
s.frame_set(1)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'檐下听雨_16秒.blend'),relative_remap=False)
