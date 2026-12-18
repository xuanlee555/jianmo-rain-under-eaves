"""Single, constant 108 mm dolly. Focus moves from pendant to the contact plane, then into the chain."""
import bpy,math,numpy as np,os
from mathutils import Vector
from math import pi,sin,cos
from timeline import frames,option,smooth,wind
from blender_tools import root,s
def rack(q):return q**3*(10+q*(-15+6*q))
def camera_take():
    camera=s.camera
    camera.animation_data_clear();camera.data.animation_data_clear()
    camera.name='檐下｜108 mm 单轨'
    camera.data.lens=108.;camera.data.dof.use_dof=True
    camera.data.dof.aperture_blades=9
    start,end=(2.76,9.26) if option=='A' else (3.49,9.34)
    for f in range(1,frames+1):
        t=(f-1)/24
        p=rack(min(1,max(0,(t-start)/(end-start))))
        D=7.73*(18/7.73)**p
        dp=(D-7.73)/10.27
        x=-.389-.666*dp
        z=.837+1.263*dp
        camera.location=(x-.329*(1-p)-.041*sin(pi*p),-D,1.736+1.354*dp)
        camera.rotation_euler=(Vector((x,0,z))-camera.location).to_track_quat('-Z','Y').to_euler()
        if t<=end+.13:
            camera.keyframe_insert('location',frame=f);camera.keyframe_insert('rotation_euler',frame=f)
        plane=smooth(t,start+1.53,end-.38)
        focus_y=-.126-.179*plane
        focus_z=.048+2.65*plane
        target=Vector((-.11,focus_y,focus_z))
        dist=(target-camera.location).dot(camera.rotation_euler.to_matrix()@Vector((0.,0.,-1.)))
        camera.data.dof.focus_distance=dist-.192*(1-smooth(t,.159,.815))
        camera.data.dof.aperture_fstop=1.48-.595*p
        if t<=end+.13:
            camera.data.dof.keyframe_insert('focus_distance',frame=f)
            camera.data.dof.keyframe_insert('aperture_fstop',frame=f)
    # Camera shutter is shorter in the macro opening, lengthening as the field widens.
    for t,shutter in [(0,.099),(1.64,.103),(3.88,.105),(7.26,.146),(9.63,.158),(12.27,.167),(15.5,.158),(21,.158)]:
        s.render.motion_blur_shutter=shutter
        s.render.keyframe_insert('motion_blur_shutter',frame=1+t*24)
def retime():
    # The garden has its own animation clock. Shift by five seconds, preserving velocity after onset.
    for action in bpy.data.actions:
        for layer in action.layers:
            for strip in layer.strips:
                for b in strip.channelbags:
                    for curve in b.fcurves:
                        for p in curve.keyframe_points:
                            p.co.x+=120;p.handle_left.x+=120;p.handle_right.x+=120
                        curve.update()
    s.frame_start=1;s.frame_end=frames;s.render.fps=24
    s.frame_set(1)
    for k,o in enumerate([x for x in s.objects if x.name.startswith('簌动的灌木')]):
        o.animation_data_clear()
        for f in range(1,frames+3,3):
            t=(f-1)/24-.073*k
            w=wind(t)
            a=.0041*sin(2.43*t+k)+.0051*sin(3.58*t)+(w+.19*smooth(t,8.2,11))*(.034+.009*cos(9*t+k))
            a*=.35
            o.rotation_euler=(.29*a,-a,.24*a)
            o.keyframe_insert('rotation_euler',frame=f)
    for l in bpy.data.lights:
        for f,w in [(1,.982),(34,1.005),(66,1.014),(98,.993)]:
            s.frame_set(121);l.energy*=w
            l.keyframe_insert('energy',frame=f)
    lamp=next(n for n in bpy.data.materials['庭灯｜透纸'].node_tree.nodes if n.type=='EMISSION')
    for t,q in [(0,.974),(1.274,.953),(1.83,.965),(2.77,.945),(3.46,.975),(4.68,.961)]:
        lamp.inputs['Strength'].default_value=q
        lamp.inputs['Strength'].keyframe_insert('default_value',frame=1+round(24*t))
    s.frame_set(1)
    camera_take()
    s.frame_set(1)
