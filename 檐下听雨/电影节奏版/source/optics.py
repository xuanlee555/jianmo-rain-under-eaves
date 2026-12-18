# Executed by scene.py. Time is in seconds. Camera position and focus use the
# same analytic trajectory, so the subject never slips out of the focal plane.
def smooth(x,a,b):
 q=min(1,max(0,(x-a)/(b-a)))
 return q*q*(3-2*q)
def ease(q):return q*q*q*(10+q*(-15+6*q))
def curve(socket,values):
 for sec,value in values:
    socket.default_value=value;socket.keyframe_insert('default_value',frame=1+round(24*sec))
def lerp(a,b,q):return a+(b-a)*q
def gust(t):
 return (.26*math.exp(-((t-1.48)/.58)**2)+.21*math.exp(-((t-3.4)/.75)**2)+1.08*math.exp(-((t-5.82)/.46)**2)+.27*smooth(t,5.1,8.5)+.78*math.exp(-((t-8.74)/.63)**2))
mode=os.getenv('MOVE','D')
cam.name='檐下｜单轨缓退 '+mode
for f in range(1,265):
 t=(f-1)/24; A=mode=='A'
 t0,t1=(1.43,5.05) if A else (1.18,5.29)
 if mode in ('C','D'):t0,t1=(1.37,5.14)
 p=ease(min(1,max(0,(t-t0)/(t1-t0))))
 # Nearly constant apparent speed during the dolly, easing to zero at both ends.
 D0=9.16 if A else (7.73 if mode in ('C','D') else 6.98)
 D=D0*(18/D0)**p
 dp=(D-D0)/(18-D0)
 cx=lerp(-.427 if A else -.308,-1.055,dp)
 cz=lerp(1.977 if A else 1.46,3.09,dp)
 z=lerp(.996 if A else .719,2.10,dp)
 lateral=(0 if A else .57*(1-p)+.41*sin(pi*p))
 if mode in ('C','D'):
    cx=lerp(-.389,-1.055,dp)
    cz=lerp(1.736,3.09,dp)
    z=lerp(.837,2.10,dp)
    lateral=-.329*(1-p)-.041*sin(pi*p)
 cam.location=(cx+lateral,-D,cz)
 cam.rotation_euler=(Vector((cx,0,z))-cam.location).to_track_quat('-Z','Y').to_euler()
 cam.keyframe_insert('location',frame=f);cam.keyframe_insert('rotation_euler',frame=f)
 focus_y=lerp(-.133,-.31,smooth(t,2.1,4.85))
 focus_z=lerp(.047,2.715,smooth(t,1.95,4.72))
 fd=(Vector((-.1,focus_y,focus_z))-cam.location).dot(cam.rotation_euler.to_matrix()@Vector((0.,0.,-1.)))
 if mode=='B':fd+=.18*math.exp(-((t-3.2)/.48)**2)
 cam.data.dof.focus_distance=fd
 cam.data.dof.keyframe_insert('focus_distance',frame=f)
 cam.data.dof.aperture_fstop=lerp(1.22 if A else (1.14 if mode=="C" else 1.43),.81,p)
 cam.data.dof.keyframe_insert('aperture_fstop',frame=f)
# Small bend around the trunk foot, gust passes through leaf clusters with a time lag
for o in list(s.objects):
 if not o.name.startswith(('雨林｜','槭树｜','庭影｜')):continue
 index=int(o.name.split('.')[-1]) if '.' in o.name else 0
 canopy='雨林' in o.name
 pivot=Vector(at(-.14,.47,8150+1400*index))*.01 if not canopy else Vector(at(.21,-.12,12500+1860*index))*.01
 if '庭影' in o.name:pivot=Vector(at(.12,.54,6880+1600*index))*.01
 q=1.48 if canopy else (.26 if '庭影' in o.name else 1)
 for f in range(1,270,4):
    t=(f-1)/24-index*.093
    sway=-q*(.0026*sin(2.43*t+index)+.004*sin(3.01*t)+gust(t)*(.041+.012*cos(9*t+index)))
    o.rotation_euler.y=sway
    o.location=pivot-o.rotation_euler.to_matrix()@pivot
    o.keyframe_insert('rotation_euler',frame=f);o.keyframe_insert('location',frame=f)
# Motivated lighting drift. Large cold opening closes, the warm reflected slit survives.
for l in bpy.data.lights:
 base=l.energy
 for t,mul in [(0,1.03),(1.6,1.04),(4.3,.97),(5.4,1),(6.35,.82),(8.1,.81),(9.2,.9),(11,.87)]:
    l.energy=base*(mul if '铜面回光' not in l.name else 1.16-.11*mul)
    l.keyframe_insert('energy',frame=round(t*24)+1)
# Color ramps for the broken sky, wet ground and crown reflectance
for mat0 in bpy.data.materials:
 if not mat0.use_nodes:continue
 nt=mat0.node_tree
 b0=next((n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'),None)
 if mat0==rock:
    curve(b0.inputs['Coat Weight'],[(0,.19),(2.9,.27),(6.6,.51),(9.2,.78),(11,.82)])
    curve(b0.inputs['Coat Roughness'],[(0,.22),(4,.185),(8.7,.086),(11,.082)])
    curve(b0.inputs['Roughness'],[(0,.58),(6,.48),(9.5,.33)])
 if mat0==bronze:
    curve(b0.inputs['Coat Weight'],[(0,.11),(4.6,.18),(6.25,.22),(8.05,.41),(11,.55)])
 if mat0==pool:
    bump=next(n for n in nt.nodes if n.type=='BUMP')
    curve(bump.inputs['Strength'],[(0,.09),(1.35,.13),(3.2,.18),(5.2,.19),(5.95,.39),(6.65,.29),(8.45,.69),(11,.61)])
 if mat0.name.startswith('霁色'):
    b0=next(n for n in nt.nodes if n.type=='EMISSION')
    curve(b0.inputs['Strength'],[(0,1.02),(4,1.),(5.62,.98),(6.85,.81),(8.55,.785),(11,.83)])
 if mat0.name.startswith(('雾中枝影','枝叶｜','雾中庭树','灯笼','远檐','檐影','远链','庭钵','山墙','栏影','石径')):
    b0=next(n for n in nt.nodes if n.type=='EMISSION')
    c=b0.inputs['Color'];base=np.array(c.default_value)
    target=np.array([.262,.313,.339,1])
    maxfog=.49 if mat0.name.startswith(('雾中枝影','枝叶｜','雾中庭树','远檐','山墙')) else .23
    if '暖纸' in mat0.name:
        target=base*np.array([1.47,1.17,.91,1]);maxfog=1
    curve(c,[(t,tuple(base*(1-v*maxfog)+target*v*maxfog)) for t,v in [(0,0),(2,.01),(4.5,.14),(5.5,.12),(6.3,.35),(8.09,.71),(9.78,1),(11,.9)]])
 if mat0.name.startswith('雨庭漫反射'):
    # Fluid film on the courtyard. Moving irregular ridges break up the amber reflection.
    em=next(n for n in nt.nodes if n.type=='EMISSION')
    vert=next(n for n in nt.nodes if n.type=='VERTEX_COLOR')
    vert.location=(-1040,290)
    pos=node('NewGeometry',-1410,-70)
    ns=node('TexNoise',-870,-180);ns.noise_dimensions='4D'
    scale=node('VectorMath',-1150,-260);scale.operation='MULTIPLY';ln(pos,0,scale,0);scale.inputs[1].default_value=(1.1,.7,5.2);ln(scale,0,ns,0)
    inp(ns,Scale=.81,Detail=2.3,Roughness=.56)
    curve(ns.inputs['W'],[(t,w) for t,w in [(0,0),(1.9,.03),(4,.62),(5.55,1.1),(7,2.9),(8.73,5.6),(11,9.8)]])
    flash=ramp(ns,0,[(.30,(.43,.5,.55)),(.5,(.78,.84,.9)),(.62,(1.37,1.52,1.64)),(.71,(2.4,2.45,2.48))],-440,-245)
    mm=node('MixRGB',-75,230);mm.blend_type='MULTIPLY';ln(vert,0,mm,1);ln(flash,0,mm,2);ln(mm,0,em,0)
    curve(mm.inputs[0],[(0,.09),(1.6,.14),(4.15,.50),(5.42,.42),(6.1,.71),(7.9,.9),(9.02,1.)])
    curve(em.inputs['Strength'],[(0,.91),(3.8,1.05),(5.7,1.08),(7.2,1.18),(9.6,1.32),(11,1.28)])
# Dark translucent cores and fine silver grazing reflections on the distant chains.
farstream,fe=mat('09 • 远庭檐水','Emission')
farstream.cycles.emission_sampling='NONE'
geo=node('NewGeometry',-1200,0)
sep=node('SeparateXYZ',-960,0);ln(geo,'Normal',sep,0)
graz=node('Math',-725,0);graz.operation='ABSOLUTE';ln(sep,0,graz,0)
bands=ramp(graz,0,[(0,(.035,.05,.061)),(.43,(.044,.069,.083)),(.68,(.108,.152,.175)),(.79,(.77,.94,1.06)),(.94,(.14,.182,.195))],-353,40)
ln(bands,0,fe,'Color')
curve(fe.inputs['Strength'],[(0,.22),(2.6,.42),(4.34,.78),(5.4,.64),(6.3,.81),(8.6,1.07),(9.36,.89),(11,1.02)])
pavingspray,b=mat('10 • 溅雨与白沫','MixShader');b.inputs[0].default_value=.53
tr=node('BsdfTransparent',-90,120);ev=node('Emission',-90,-80);inp(ev,Color=(.664,.814,.92,1));ln(tr,0,b,1);ln(ev,0,b,2);pavingspray.cycles.emission_sampling='NONE'
