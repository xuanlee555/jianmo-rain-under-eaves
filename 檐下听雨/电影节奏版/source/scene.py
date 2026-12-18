import bpy,sys,os,numpy as np,math,random,time,json
from pathlib import Path
from mathutils import Vector
from math import cos,sin,sqrt,pi
root=Path(__file__).resolve().parent.parent
os.chdir(root);sys.path.insert(0,str(root/'source'))
from water import grid,balls,rim,lip,rot,join,twopi
R=random.Random(2120);rn=R.uniform
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.name='檐下听雨 • Eaves'
s.render.engine='CYCLES';s.render.fps=24;s.frame_start=1;s.frame_end=264
s.render.resolution_x=1080;s.render.resolution_y=1440
s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
s.render.image_settings.compression=18;s.render.use_persistent_data=False
s.cycles.samples=24;s.cycles.use_denoising=True;s.cycles.use_adaptive_sampling=True;s.cycles.adaptive_min_samples=4;s.cycles.adaptive_threshold=.043;s.cycles.seed=6
s.cycles.max_bounces=8;s.cycles.transparent_max_bounces=6;s.cycles.transmission_bounces=7;s.cycles.diffuse_bounces=1;s.cycles.glossy_bounces=3
s.cycles.caustics_reflective=False;s.cycles.caustics_refractive=False;s.cycles.sample_clamp_indirect=5
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast';s.view_settings.exposure=0
s.unit_settings.system='METRIC';s.unit_settings.scale_length=.10
bpy.context.preferences.filepaths.save_version=0
def collection(name):
 global group
 group=bpy.data.collections.new(name);s.collection.children.link(group)
def obj(name,data):
 o=bpy.data.objects.new(name,data);group.objects.link(o);return o
def mesh(name,v,f,m,smooth=True):
 d=bpy.data.meshes.new(name);o=obj(name,d)
 d.vertices.add(len(v));d.vertices.foreach_set('co',np.ascontiguousarray(v*.01,'f').ravel())
 d.loops.add(3*len(f));d.loops.foreach_set('vertex_index',np.ascontiguousarray(f,'i').ravel())
 d.polygons.add(len(f));d.polygons.foreach_set('loop_start',np.arange(len(f),dtype='i')*3)
 if smooth:d.polygons.foreach_set('use_smooth',np.ones(len(f),bool))
 d.materials.append(m);d.update()
 return o
def tube(name,paths,rad,m,closed=False,res=3):
 d=bpy.data.curves.new(name,'CURVE');d.dimensions='3D';d.bevel_depth=rad*.01;d.bevel_resolution=res;d.use_fill_caps=True
 for path in paths:
    l=d.splines.new('POLY');l.points.add(len(path)-1)
    for p,P in zip(l.points,path):
        p.co=(*(.01*np.array(P[:3])),1);p.radius=P[3] if len(P)>3 else 1
    l.use_cyclic_u=closed
 d.materials.append(m);return obj(name,d)
def mat(name,kind='BsdfPrincipled'):
 global nt,out
 m=bpy.data.materials.new(name);m.use_nodes=True;nt=m.node_tree;nt.nodes.clear()
 out=node('OutputMaterial',570,0);bs=node(kind,270,0);ln(bs,0,out,0);return m,bs
def node(t,x,y):
 n=nt.nodes.new('ShaderNode'+t);n.location=(x,y);return n
def ln(src,i,dst,j):nt.links.new(src.outputs[i],dst.inputs[j])
def inp(bs,**kw):
 for key,val in kw.items():bs.inputs[key.replace('_',' ')].default_value=val
def ramp(src,idx,cols,x=-160,y=230):
 n=node('ValToRGB',x,y);ln(src,idx,n,0);r=n.color_ramp
 for i,(pos,col) in enumerate(cols):
    a=r.elements[i] if i<2 else r.elements.new(pos);a.position=pos;a.color=(*col,1)
 return n
def noise(coord,idx,scale,x,y,det=4):
 n=node('TexNoise',x,y);ln(coord,idx,n,0);inp(n,Scale=scale,Detail=det,Roughness=.63);return n
def emission(name,c):
 m,n=mat(name,'Emission');inp(n,Color=(*c,1));m.cycles.emission_sampling='NONE';return m
def copper(name,cols,rough,metal,bump,distance,scale=82,coat=.23):
 m,b=mat(name)
 pos=node('NewGeometry',-1000,80)
 q=noise(pos,0,11,-730,210,5)
 a=ramp(q,0,cols);ln(a,0,b,'Base Color')
 q2=noise(pos,0,scale,-710,-180,4)
 bt=node('Bump',-130,-120);inp(bt,Strength=bump,Distance=distance);ln(q2,0,bt,'Height');ln(bt,0,b,'Normal')
 ln(bt,0,b,'Coat Normal');inp(b,Metallic=metal,Roughness=rough,Coat_Weight=coat,Coat_Roughness=.145)
 return m
bronze=copper('01 • 乌铜｜锤目与斑驳',[(.25,(.009,.010,.012)),(.44,(.028,.026,.025)),(.56,(.054,.048,.042)),(.66,(.043,.062,.058)),(.80,(.095,.119,.098))],.43,.73,.59,.007,85,.16)
edge=copper('02 • 磨亮的瓣缘',[(.24,(.038,.022,.012)),(.56,(.145,.078,.032)),(.71,(.061,.068,.056))],.29,.83,.3,.0017)
iron=copper('03 • 链节',[(.27,(.009,.012,.016)),(.48,(.022,.025,.022)),(.69,(.084,.056,.036))],.32,.80,.38,.0022)
rock=copper('04 • 玄武岩｜苔痕',[(.20,(.013,.014,.014)),(.49,(.044,.046,.042)),(.6,(.071,.063,.049)),(.76,(.135,.141,.113))],.52,.10,.81,.016,75,.31)
pool,b=mat('05 • 深钵｜水面');inp(b,Base_Color=(.006,.011,.014,1),Roughness=.041,IOR=1.333,Metallic=.068,Coat_Weight=.14,Coat_Roughness=.049)
pos=node('NewGeometry',-1000,0);q=noise(pos,0,29,-590,0,4);bt=node('Bump',-200,0);inp(bt,Strength=.43,Distance=.0035);ln(q,0,bt,'Height');ln(bt,0,b,'Normal')
water,b=mat('06 • 流水｜折射率 1.333','BsdfGlass');inp(b,Color=(.936,.964,.971,1),Roughness=.026,IOR=1.333)
p=node('NewGeometry',-900,0);a=noise(p,0,38,-620,85,3);bt=node('Bump',-170,0);inp(bt,Strength=.43,Distance=.0027);ln(a,0,bt,'Height');ln(bt,0,b,'Normal')
wet,b=mat('07 • 贴附露珠','BsdfGlass');inp(b,Color=(.99,1,1,1),Roughness=.013,IOR=1.333)
mist,b=mat('08 • 斜雨｜快门拖影','MixShader');b.inputs[0].default_value=.12
tr=node('BsdfTransparent',-90,120);ev=node('Emission',-90,-80);inp(ev,Color=(1.04,1.2,1.27,1));ln(tr,0,b,1);ln(ev,0,b,2);mist.cycles.emission_sampling='NONE'
# camera and a broken sky hemisphere for scattered white highlights
collection('01   机位与天光')
cam=obj('檐下｜固定机位',bpy.data.cameras.new('108mm'));s.camera=cam
cam.location=(-1.055,-18,3.09);target=Vector((-1.055,0,2.10));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.lens=108;cam.data.dof.use_dof=True;cam.data.dof.focus_distance=17.77;cam.data.dof.aperture_fstop=.72;cam.data.dof.aperture_blades=9;cam.data.passepartout_alpha=1
world=bpy.data.worlds.new('雨云');s.world=world;world.use_nodes=True;nt=world.node_tree
bg=nt.nodes.get('Background');tc=node('TexCoord',-1090,100);sep=node('SeparateXYZ',-770,170);ln(tc,'Normal',sep,0)
ma=node('Math',-573,170);ma.operation='MULTIPLY_ADD';ln(sep,2,ma,0);ma.inputs[1].default_value=-.5;ma.inputs[2].default_value=.5
ra=ramp(ma,0,[(0,(.016,.019,.024)),(.46,(.026,.03,.034)),(.51,(.073,.082,.097)),(.575,(1.25,1.42,1.57)),(.75,(.69,.79,.89)),(1,(.29,.33,.37))],-360,280)
q=noise(tc,'Normal',3.8,-749,-149,4);rr=ramp(q,0,[(.41,(.027,.028,.027)),(.58,(1.,1.,1.))],-370,-110)
mul=node('MixRGB',-72,55);mul.blend_type='MULTIPLY';mul.inputs[0].default_value=.94;ln(ra,0,mul,1);ln(rr,0,mul,2);ln(mul,0,bg,0)
bg.location=(176,110);nt.nodes['World Output'].location=(460,110)
def light(name,loc,aim,xy,power,col):
 a=bpy.data.lights.new(name,'AREA');o=obj(name,a);o.location=loc;o.rotation_euler=(Vector(aim)-o.location).to_track_quat('-Z','Y').to_euler()
 o.visible_transmission=False;a.energy=power;a.color=col;a.shape='RECTANGLE';a.size,a.size_y=xy
light('北窗｜柔逆光',(3.2,4.6,5.1),(0,0,2.2),(4.8,7),273,(.79,.9,1))
light('天井｜左缘',(-4.3,1.6,4.1),(0,0,2.5),(2.5,5.8),163,(.85,.96,1))
light('檐下｜铜面回光',(-3.7,-5.6,3.6),(0,0,2.6),(2.3,4.5),59,(1.,.77,.57))
light('竹帘｜亮线',(3,-1,2.3),(0,0,2.3),(.31,5.8),33,(.96,.94,.89))
collection('02   莲瓣乌铜与湿痕')
cups=[]
for k in range(3):
 z0=157+140*k
 A=288;J=57
 a=np.arange(A)[None,:]*twopi/A
 end=lip(a,k)
 h=np.linspace(0,1,J)[:,None]*end
 r=rim(h,a,k)
 # rolled sheet, smooth closed inner and outer surfaces
 rh=np.gradient(r,axis=0)/np.gradient(h,axis=0);normal=1/np.sqrt(1+rh*rh)
 rx=np.vstack([r+.93*normal,r[-1:]+.66,r[-1:],r[-1:]-.66,(r-.93*normal)[::-1],r[:1]-.64,r[:1],r[:1]+.64])
 zz=np.vstack([h-.93*rh*normal,end+.86,end+1.05,end+.82,(h+.93*rh*normal)[::-1],h[:1]-.91,h[:1]-1.04,h[:1]-.94])
 V=np.stack([rx*np.sin(a),-rx*np.cos(a),zz+z0],2).reshape(-1,3)
 F=grid(len(rx)+1,A)%len(V)
 o=mesh('莲盏 '+str(k+1),V,F,bronze);cups.append(o)
 o.data.materials.append(edge)
 ii=np.arange(len(F))%(len(V))//A
 mask=np.logical_or((ii>=J-1)&(ii<=J+2),ii>=len(rx)-4)
 o.data.polygons.foreach_set('material_index',mask.astype('i'))
 # fine seams where the six hand-shaped petals are joined
 seams=[];beads=[]
 for j in range(6):
    phi=rot[k]+(j+.5)*pi/3
    path=[]
    for u in np.linspace(0,1,40):
        b=phi+.007*sin(5*u);H=lip(b,k)*u;rr=rim(H,b,k)+.91
        path.append((rr*sin(b),-rr*cos(b),z0+H,.46+.56*u))
    seams.append(path)
 tube('莲瓣｜合缝',seams,.56,iron)
 for j in range(330):
    b=rn(0,twopi);u=R.random()
    H=(1-u**3 if j%2 else u)*lip(b,k)
    r0=.26+1.46*R.random()**3
    rr=rim(H,b,k)+.92+.31*r0;beads.append((rr*sin(b),-rr*cos(b),z0+H,r0,r0,r0*rn(1.,1.51),0))
 for j in range(18):
    b=rn(0,twopi);r0=rn(.59,1.89)
    beads.append((20.95*sin(b),-20.95*cos(b),z0-1,r0,r0,r0*rn(1.,2.0),0))
 mesh('露珠｜瓣上',*balls(beads,8),wet)
 tube('盏底｜收边',[[(20.5*sin(b),-20.5*cos(b),z0-.1) for b in np.arange(96)*twopi/96]],1.4,iron,True)
 b=rot[k]+.42;tube('穿心销',[[(-22*cos(b),-22*sin(b),z0+1.5),(22*cos(b),22*sin(b),z0+1.5)]],1.55,iron)
paths=[]
for i in range(20):
 phi=.41+i*pi/2
 path=[]
 for sign in [1,-1]:
    for b in np.linspace(0,pi,24):
        X=sign*5.5*cos(b);Z=155+i*20+sign*(7+5.5*sin(b))
        path.append((X*cos(phi),X*sin(phi),Z))
 paths.append(path)
tube('铆接｜交错链环',paths,1.72,iron,True,4)
# stone bowl and rough waterline
collection('03   玄武岩水钵')
prof=[(1,-149),(178,-147),(237,-118),(264,-57),(271,-23),(272,-8),(271,0),(269,3),(265,5),(258,6),(252,5),(247,4),(244,2),(243,-3),(242,-15),(230,-62),(185,-106),(5,-121)]
a=np.arange(1024)[None,:]*twopi/1024
idx=np.linspace(0,len(prof)-1,105);r=np.interp(idx,range(len(prof)),np.array(prof)[:,0])[:,None];z=np.interp(idx,range(len(prof)),np.array(prof)[:,1])[:,None]
def grit(v):
 return sum(rn(.39,1.02)*np.sin(np.sin(a)*rn(1,170)+np.cos(a)*rn(1,160)+idx[:,None]*rn(.8,2.9)+rn(0,6)) for i in range(9))*.56+v
v1=grit(1.23*np.sin(13*a)+.61*np.sin(23*a));v2=grit(.74*np.sin(19*a)+.41*np.sin(37*a))
ng=np.random.default_rng(961)
v1+=ng.standard_normal(v1.shape)*.91
v2+=ng.standard_normal(v2.shape)*.76
V=np.stack([-63+(r+v1)*np.sin(a),-(r+v1)*np.cos(a),z+v2],2).reshape(-1,3)
stone=mesh('钵体｜粗凿玄武岩',V,grid(len(idx),1024),rock)
pebbles=[]
for idx0 in np.arange(2250):
 a0=rn(0,twopi);rad=rn(245,269)
 z0=5.1-.021*(rad-257)**2+.74*sin(19*a0)+.41*sin(37*a0)
 r0=rn(.38,2.17)
 pebbles.append((-63+rad*sin(a0),-rad*cos(a0),z0+rn(-.96,.88),r0,r0*.88,r0*rn(.58,1.2),0.))
mesh('砾粒｜湿石',*balls(pebbles,6),rock)
collection('04   雨庭｜雾中远景')
def at(u,v,Y=6400):
 factor=1+Y/1800
 return (-105.5+(u-.5)*450*factor,Y,210-.055*Y+(.5-v)*600*factor)
def panel(name,pts,m):return mesh(name,np.array(pts),np.array([[0,1,2],[2,3,0]]),m,False)
# Analytic airlight horizon, hand-built garden silhouettes at different depths
Y=20500
V=[];colors=[];M=143
for v in np.linspace(-.55,1.5,M):
 for u in np.linspace(-.74,1.74,M):
    V.append(at(u,v,Y))
    L=.225+.52*math.exp(-((u-.396)/.363)**2-((v-.232)/.394)**2)+.11*math.exp(-((u-.49)/.142)**2-((v-.46)/.29)**2)
    L+=.066*math.sin(23*u+v)*math.sin(3*u+v*4)+.028*sin(11*u+8*v)*sin(14*v)+.014*cos(21*v-8*u)
    L*=1-.54*min(1,max(0,(v-.522)*6))
    colors.append((.812*L,.951*L,1.014*L,1))
m,b=mat('霁色｜天光与雾','Emission');n=node('VertexColor',-100,180);n.layer_name='Fog';ln(n,0,b,0);m.cycles.emission_sampling='NONE'
o=mesh('雨幕｜天际',np.array(V),grid(M,M,False),m)
attr=o.data.color_attributes.new(name='Fog',type='FLOAT_COLOR',domain='POINT');attr.data.foreach_set('color',np.array(colors,'f').ravel())
# soft ghosted row of temple walls, pale pillars and low paths
def swatch(name,lum,col=(.86,.96,1.)):return emission(name,tuple(lum*j for j in col))
tiles=[swatch('石径',t,c) for t,c in [(.098,(1,.93,.85)),(.143,(.97,.95,.89)),(.08,(1,.92,.83)),(.119,(1,.95,.92)),(.17,(.85,.95,1)),(.128,(.85,.93,1))]]
def quad(name,uv,Y,m):return panel(name,[at(*p,Y) for p in uv],m)
V=[];C=[];M=225
for v in np.linspace(.551,1.,M):
 for u in np.linspace(-.15,1.16,M):
    V.append(at(u,v,5600))
    w=.004*np.sin(256*v+u*37)*np.cos(31*u-114*v)+.004*np.sin(351*v)
    l=.096+.094*math.exp(-((u-.393)/.292)**2-(v-.55)*6)+rn(-.013,.013)+w*2
    l+=.11*math.exp(-((u-.298+w*2)/.103)**2-(v-.54)*4)
    l-=.095*math.exp(-((u-.398+w*3)/.119)**6-((v-.77)/.094)**6)
    l-=.045*math.exp(-((u-.593+w*2)/.047)**2-((v-.619)/.083)**2)
    warm=.203*math.exp(-((u-.593+w*2)/.029)**2-((v-.708)/.073)**2)
    C.append([.827*l+warm,.94*l+warm*.54,l+warm*.1,1])
m,b=mat('雨庭漫反射','Emission');n=node('VertexColor',-100,180);n.layer_name='Wet';ln(n,0,b,0);m.cycles.emission_sampling='NONE'
o=mesh('濡湿青石',np.asarray(V),grid(M,M,False),m)
a=o.data.color_attributes.new(name='Wet',type='FLOAT_COLOR',domain='POINT');a.data.foreach_set('color',np.array(C,'f').ravel())

for i in range(0):
 v=.586+i*.012+i*i*.003
 u=-.17+.05*R.random()
 quad('石径反光',[(u,v),(.93,v-.019),(1.16,v-.017+rn(.0005,.006)),(u,v+rn(.002,.007))],5390,tiles[4])
quad('台阶',[(-.22,.511),(.243,.552),(-.005,.94),(-.15,1.)],5180,tiles[0])
for i in range(5):
 v=.51+i*.014+i*i*.008
 u=.219-(v-.55)*.72
 quad('雨阶',[(-.12,v-.014),(u,v),(u-.013,v+.014),(-.12,v+.021)],5120-i*12,tiles[[1,3,0,2,1][i]])
quad('石栏',[(-.11,.507),(.213,.510),(.229,.531),(-.11,.534)],5230,tiles[4])
stoneBG=swatch('栏影',.19)
for i in range(10):
 u=.015*i-.017
 quad('栏影',[(u,.456),(u+.005,.456),(u+.005,.516),(u,.516)],5500,stoneBG)
for k in range(2):
 y=9050+k*2000
 m=swatch('远檐',.234+.035*k)
 u=.72+k*.078
 quad('山墙',[(u,.167-.047*k),(1.18,.13-.047*k),(1.14,.515),(u-.06,.544)],y,m)
 quad('远檐',[(u-.045,.167-.047*k),(.99,.004-.035*k),(1.09,.12),(u-.048,.204-.047*k)],y-240,swatch('檐影',.205))
for k in range(2):
 tree=swatch('雾中枝影',.214+.105*k,(.95,.97,.95))
 paths=[];Y=8150+1400*k
 def branch(u,v,a,L,w,dep):
    seq=[];n=8
    for i in range(n):
        seq.append((*at(u,v,Y),w*(1-.5*i/n)))
        a+=rn(-.125,.125)
        u+=L*sin(a)/n;v-=L*cos(a)*.75/n
        if i==5 and dep>1:branch(u,v,a+rn(-1.13,1.07),L*rn(.51,.78),w*.47,dep-1)
    paths.append(seq)
    if dep>0:
        for sgn in [-1,1]:branch(u,v,a+sgn*rn(.31,.83),L*rn(.53,.78),w*rn(.43,.76),dep-1)
 branch(-.166-.013*k,.451+.04*k,.66+.27*k,.246,.039-k*.006,6)
 tube('槭树｜远枝',paths,(1+Y/1800)*450,tree,False,1)
def shape(name,u,v,Y,profile,m):
    x,y,z=at(u,v,Y);sc=450*(1+Y/1800)
    a=np.arange(64)[None,:]*twopi/64;rr=np.array(profile)[:,0,None]*sc;h=np.array(profile)[:,1,None]*sc
    return mesh(name,np.stack([x+rr*np.sin(a),y-rr*np.cos(a),z+h+0*a],2).reshape(-1,3),grid(len(profile),64),m)
# Near canopy with smaller silhouettes merging into fog
rng=random.Random(568)
for k in range(3):
 Y=12500+k*1860
 leaves=[];paths=[]
 for i in range(18):
    u,v=rng.uniform(-.05,.32),rng.uniform(-.11,.042)
    path=[]
    for j in range(10):
        path.append((*at(u,v,Y),.91-.086*j))
        u+=rng.uniform(-.014,.021);v+=rng.uniform(.004,.022)
        if j>=3:
            for ix in range(4):
                rr=rng.uniform(5,26)
                leaves.append((*at(u+rng.uniform(-.036,.036),v+rng.uniform(-.032,.031),Y),rr,rr,rr*.68,.38))
    paths.append(path)
 tree=swatch('枝叶｜雾影',.272+.042*k,(.94,.992,.975))
 mesh('雨林｜疏叶',*balls(leaves,6),tree)
 tube('雨林｜枝梢',paths,9,tree,False,1)
# distant chains and their catch basin
for i,(u,Y,w,pitch,top,col) in enumerate([(.389,2480,.045,.053,.563,.066),(.325,5050,.019,.023,.477,.188)]):
 matfar=swatch('远链',col,(.96,.982,.99))
 for j in range(25):
    v=top-pitch*j
    if v<-.1:break
    A=np.arange(30)[None,:]*twopi/30
    radii=np.array([.14,.34,.49,.47,.46])[:,None]*w
    heights=np.array([0,.10,.41,.65,.73])[:,None]*w+np.array([0,0,0,.036,.105])[:,None]*w*np.cos(A*5+j)
    sc=450*(1+Y/1800);x,y,z=at(u,v,Y)
    mesh('远盏',np.stack([x+radii*sc*np.sin(A),y-radii*sc*np.cos(A),z+heights*sc],2).reshape(-1,3),grid(5,30),matfar)
 tube('远链',[[at(u,-.18,Y),at(u,top+.003,Y)]],w*450*(1+Y/1800)*.056,matfar)
 shape('庭钵',u,top+.002,Y,[(.092,-.018),(.111,-.016),(.157,-.016),(.158,-.027),(.15,-.077),(.126,-.125),(.124,-.201),(.116,-.21),(.01,-.215)] if not i else [(.073,-.017),(.065,-.082),(.052,-.11),(.001,-.156)],swatch('庭钵',.028+.074*i))
 shape('水光',u,top+.002,Y,[(.001,-.014),(.151 if not i else .074,-.014)],swatch('薄光',.264))
# soft uneven undergrowth
for l in range(4):
 Y=6880+l*1600
 bushes=[]
 for i in range(54):
    u=rn(-.1,.22) if i<30 else rn(.645,1.25)
    v=.541-.077*math.exp(-((u-.131)/.051)**2)-.085*math.exp(-((u-.94)/.22)**2)+rn(-.031,.019)
    xyz=at(u,v,Y)
    radi=rn(.008,.044)*450*(1+Y/1800)
    bushes.append((*xyz,radi,radi,radi*rn(1,2.5),.02))
 mesh('庭影｜青苔',*balls(bushes,8),swatch('雾中庭树',.160+.034*l,(.93,.989,.957)))
# single amber garden lantern kept far behind the rainfall
Y=8500;u=.587;v=.594
slate=swatch('灯笼｜石',.116,(1,.96,.89));shade=swatch('灯笼｜阴',.098,(1,.96,.9));ochre=swatch('灯笼｜暖纸',.29,(1.38,.88,.51))
shape('石灯座',u,v,Y,[(.001,-.04),(.054,-.04),(.053,-.016),(.024,-.006),(.022,.116),(.045,.123),(.051,.139),(.027,.146)],slate)
shape('纸灯',u,v,Y,[(.037,.139),(.037,.217)],ochre)
shape('灯檐',u,v,Y,[(.017,.209),(.073,.209),(.067,.221),(.040,.237),(.014,.268),(.015,.282),(.004,.292)],shade)
for du in [-.036,-.013,.018,.036]:
 tube('灯格',[[at(u+du,v-.11,Y-84),at(u+du,v-.16,Y-84)]],7,shade)
exec(compile((root/'source/optics.py').read_text(),'optics.py','exec'))
if mode not in ['A','B']:
 exec(compile((root/'source/garden.py').read_text(),'garden.py','exec'))
# animated geometry is baked into relative, native Alembic caches
bpy.ops.wm.alembic_import(filepath=str(root/'cache'/'Rain.abc'),as_background_job=False)
for o in s.objects:
 if o.name in ['Cascade','Ripples','Streaks','Garden','Pavement']:
    o.data.materials.append({'Pavement':pavingspray,'Garden':farstream,'Cascade':water,'Ripples':pool,'Streaks':mist}[o.name])
    if o.name in ['Garden','Streaks']:o.visible_shadow=False;o.visible_glossy=False;o.visible_transmission=False
    for mod in o.modifiers:
        if mod.type=='MESH_SEQUENCE_CACHE':mod.use_vertex_interpolation=False
for cf in bpy.data.cache_files:cf.filepath='//cache/Rain.abc'
s.frame_set(1)
for f,label in [(1,'蓄珠'),(20,'触水'),(35,'缓退'),(55,'瓦上雨'),(91,'远链'),(123,'停稳'),(138,'风动'),(154,'来水'),(169,'分流'),(191,'接通'),(209,'倾盆'),(227,'浪涌'),(249,'余韵')]:s.timeline_markers.new(label,frame=f)
for area in bpy.context.screen.areas:
 if area.type=='VIEW_3D':
    area.spaces.active.region_3d.view_perspective='CAMERA';area.spaces.active.overlay.show_overlays=False
    area.spaces.active.region_3d.view_camera_zoom=9
s.render.filepath='//frames/'
bpy.ops.wm.save_as_mainfile(filepath=str(root/'檐下听雨_电影节奏版.blend'),relative_remap=False)
print('SAVED',len(s.objects),flush=True)
