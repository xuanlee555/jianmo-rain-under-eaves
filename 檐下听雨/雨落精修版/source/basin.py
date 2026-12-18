"""Stone and water share a polar lip profile. Axes in millimetres. The low gates are actual stone cuts."""
import os,numpy as np,math
from meshes import *
from timeline import root,pace,frames,fps,gravity,opening,drops,wind,shower,option
from functools import lru_cache
from pathlib import Path
case=os.getenv('WATER_CASE','main')
branch=root/'cache'/case
poolfile=branch/f'pool_{option}'
# The largest worn step is left of the axis. Smaller channels turn and fork over the rounded face.
notches=[(-.678,.066,3.68),(-.395,.039,2.81),(-.253,.054,2.38),
         (.068,.038,3.03),(.141,.027,2.50),(.377,.037,2.72),(.608,.055,2.76)]
def angles(n):
    return 2*np.pi*np.arange(n)/n-np.pi
def abrasion(a,b=0):
    # Acquired offset narrows the flow below the peak, never a moving cut in the stone.
    w=np.zeros_like(a+b)
    for j,(phi,s,d) in enumerate(notches):
        at=phi+b*(.012*np.sin(4*b+3.21*j)+.009*np.cos(5.32*b-2.1*j))
        w+=d*np.exp(-np.square((a-at)/(s*(1-.22*b))))
    return w
def crest(a):
    return 7.42-1.14*abrasion(a)+.40*np.sin(16*a+1)+.26*np.sin(34*a-.6)+.13*np.cos(61*a)+.19*np.cos(120*a+.2)-.36*np.cos(5*a-.1)
def detail(a,b):
    return (.43*np.sin(13*a+1.15*b)+.26*np.cos(31*a-.46*b)
           +.47*np.sin(101*a+1.23*b+.61*np.sin(43*a-2.8*b))
           +.27*np.sin(187*a+.57*b+1.61*np.sin(74*a+.87*b))
           +.18*np.cos(242*a+3.71*b+.62*np.cos(61*a+.61*b)))
# s increases outwards across the rim, then down the outside wall.
profile=np.array([
[-118,8,-121],[-91,185,-106],[-59,230,-62],[-24,241,-20],[-10,242.4,-7],
[-4,243,-3.4],[0,244,1.6],[3,246.2,3.54],[8,250.8,5.12],[13,255.7,6.15],[17,259.5,6.43],
[21,263.7,6.04],[25,267.2,4.91],[28,269.5,3.04],[31,270.8,.28],[36,271.85,-4.39],
[41,272.1,-9.52],[48,271.74,-16.5],[58,270.47,-26.43],[73,267.55,-41.2],[95,261.7,-62.4],
[125,248.8,-89.1],[160,235,-118.2],[200,179,-146],[280,2,-149]],float)
def profile_at(a,s):
    r=np.interp(s,profile[:,0],profile[:,1])
    z=np.interp(s,profile[:,0],profile[:,2])
    k=ramp(s,5,81)
    channel=abrasion(a,k)
    rough=.255+.54*(1-ramp(channel,.15,2.19))+.09*ramp(s,31,71)
    top=ramp(s,-9,11)*ramp(s,54,19)
    # Roll between the normal of the upper face and the wall.
    w=ramp(s,22,37);d=detail(a,s*.18)
    r=r+(.76*np.sin(13*a)+.48*np.cos(25*a+.8)+rough*d+.21*detail(a+1,s*.33))*(.72+.28*w)-w*channel*.37
    z=z+top*(crest(a)-6.43)+rough*(.84*detail(a+1.2,s*.23)+.35*detail(a-.69,s*.43))
    z+=.22*np.cos(51*a+.13*s)+.12*np.sin(218*a-.49*s)
    return r,z
def stone():
    u=np.unique(np.r_[np.linspace(-118,-10,18),np.linspace(-10,78,101),np.linspace(78,160,24),np.linspace(160,280,6)])
    a=angles(1536)[None,:];s=u[:,None]
    r,z=profile_at(a,s)
    rng=np.random.default_rng(16121)
    rough=(.145+.62*(1-ramp(abrasion(a,ramp(s,13,78)),.12,1.97)))*ramp(r,25,180)
    r+=rng.normal(size=r.shape)*rough*.75
    z+=rng.normal(size=z.shape)*rough*.51
    v=np.stack([-63+r*np.sin(a),-r*np.cos(a),z],-1).reshape(-1,3)
    # Increasing s travels outwards over the top and then down the wall.
    f=grid(len(u),a.shape[1])[:,::-1]
    return part(v,f)
def grit():
    rng=np.random.default_rng(1048)
    a=rng.uniform(-pi,pi,3860)
    s=rng.uniform(2,30,len(a));r,z=profile_at(a,s)
    size=(.22+1.47*rng.random(len(a))**1.88)*(1-.66*ramp(abrasion(a),.75,2.1))
    x=-63+r*np.sin(a);y=-r*np.cos(a)
    return part(*balls(np.column_stack([x,y,z-.15*size,size,size*rng.uniform(.57,1.3,len(x)),size*rng.uniform(.44,1.18,len(x)),rng.uniform(-.41,.38,len(x))]).tolist(),6))
def disk(t):
    # Bilinear sample at fixed interior vertices, with a separate annular edge for shared water contact.
    p=t['coords'];return p[:,0],p[:,1]
def index_grid(x,y,n):
    step=(n-1)/496
    fx=np.clip((x+63+248)*step,0,n-1.001);fy=np.clip((y+248)*step,0,n-1.001)
    ix=fx.astype('i');iy=fy.astype('i');ax=fx-ix;ay=fy-iy
    return ((iy*n+ix).astype('i'),np.asarray(ax,'f'),np.asarray(ay,'f'))
def bilinear(z,idx):
    n=z.shape[1];v0=z.reshape(-1)
    i,x,y=idx
    return (1-y)*((1-x)*v0[i]+x*v0[i+1])+y*((1-x)*v0[i+n]+x*v0[i+n+1])
@lru_cache(1)
def data():
    d=np.load(str(poolfile)+'.npz')
    m={q:d[q] for q in d.files}
    n=int(m['N'])
    h=np.memmap(str(poolfile)+'.bin',dtype='f',mode='r',shape=(frames,n,n))
    x,y=disk(m)
    m['field']=h;m['idx']=index_grid(x,y,n)
    return m
def timeinterp(table,t):
    q=np.clip(t*fps,0,frames-1.001)
    i=np.asarray(q,dtype='i');f=q-i
    return table[i]*(1-f)+table[i+1]*f
def spray_data(f):
    t=(f-1)/fps;D=data()
    a=D['spray'];sel=(a[:,0]<=t)&(t<a[:,0]+a[:,7])
    p=a[sel]
    if not len(p):return []
    age=t-p[:,0]
    x=p[:,1]+age*p[:,3];y=p[:,2]+age*p[:,4]
    vz=p[:,5]-age*gravity
    z=age*(p[:,5]-.5*gravity*age)+p[:,8]+.37
    r=p[:,6]
    return np.stack([x,y,z,r,r,r*(1+np.abs(vz)*.0015),np.zeros_like(r),p[:,3],p[:,4],vz],-1)
@lru_cache(2)
def height(f):
    d=data();t=(f-1)/24
    x,y=disk(d)
    z=bilinear(d['field'][f-1],d['idx']).astype('f')
    for e in drops:
        if e['k']:continue
        age=t-e['t'];R=e['r'];strength=e['bounce']
        if -.022<age<.34:
            mx=(abs(x-e['x'])<29)&(abs(y-e['y'])<29)
            r=np.hypot(x[mx]-e['x'],y[mx]-e['y'])
            # The brief water-air cavity closes into a pointed recoil. Longer waves are integrated.
            z[mx]+=(-1.69*np.exp(-(r/4.8)**2-((age-.010)/.021)**2)
                 +2.47*np.exp(-((r-6.13)/3.09)**2-((age-.041)/.031)**2)
                 +(4.45+2.53*strength)*np.exp(-(r/3.04)**2-((age-.088)/.033)**2)
                 -.77*np.exp(-(r/5.34)**2-((age-.15)/.042)**2))*R/3.25
    # A light breeze reaches the surface first. Its longer bands break up later with short ripples.
    weather=shower(t)
    w=.034+.17*wind(t)+.39*weather+.27*smooth(t,12.44,15.67)
    for kx,ky,ph,om,amp in d['spec']:
        z+=w*amp*np.sin(kx*x+ky*y+ph-om*t)
    # Pressure centroid and local advection, not a fixed ring at the foot of the chain.
    cx,cy,flow,lateral=d['center'][f-1]
    if flow>.01:
        region=np.where((np.abs(x-cx)<96)&(np.abs(y-cy)<96))[0]
        u=x[region]-cx;v=y[region]-cy
        r=np.hypot(u,v);th=np.arctan2(v,u)
        q=np.clip(flow,0,1.3)**.75
        eddy=(.55*np.sin(.42*u-.32*v+17*t+np.sin(.3*u+.3*v+19*t))
             +.39*np.cos(.64*u+.51*v-21*t+np.cos(.4*v-16*t))+.32*np.sin(.28*u+.44*v-41*t))
        wav=1.4*np.sin(th*5-10.9*t+.56*eddy)+1.3*np.cos(th*9+14*t+eddy)
        z[region]+=q*((2.4+.81*wav)*np.exp(-((r-18.5-wav)/6.3)**2)
                       +2.2*eddy*np.exp(-r*r/1830)-2.33*np.exp(-r*r/163))
    z+=d['level'][f-1]
    xx=np.hypot(x+63,y)
    z+=.44*np.exp(-np.square((xx-242.5)/1.54))
    return z
def pond(f):
    d=data();x,y=disk(d)
    z=height(f);v=np.column_stack([x,y,z])
    return part(v,d['tri'])

@lru_cache(2)
def spill_grid(M,variant):
    a=angles(M)[None,:].astype('f')
    path=np.r_[np.linspace(-5,31,35),np.linspace(32,56,19),np.linspace(57.65,113.,31)].astype('f')
    s=path[:,None]
    R,Z=profile_at(a,s)
    # The field crosses the crown before gravity starts to dominate. A delayed head feeds each row.
    b=ramp(s,9,93)
    tau=.097*ramp(s,-3,17)+.036*ramp(s,15,27)+.352*np.sqrt(np.maximum(0,s-22)/80)
    tau=tau*(1+.07*np.cos(a*16)+.037*np.sin(a*42))
    if variant==1:tau*=1.18
    bend=.012*b*np.sin(s*.087+13*a)+.006*b*np.cos(.167*s+8*a)
    ell=(a-bend+np.pi)*M/(2*np.pi)
    ix=(np.floor(ell).astype('i'))%M
    fx=ell-np.floor(ell)
    return a,s,R.astype('f'),Z.astype('f'),b,tau,ix,fx
def spill_value(f,variant=0):
    t=(f-1)/fps;d=data();M=int(d['M'])
    a,s,R,Z,b,tau,ix,fx=spill_grid(M,variant)
    # The source is evaluated across the neighbour footprint instead of independent ribbons.
    q0=(t-tau)*fps;q=np.clip(q0,0,frames-1.001)
    I=q.astype('i');r=q-I
    h=d['head'];iy=(ix+1)%M
    head=(1-r)*((1-fx)*h[I,ix]+fx*h[I,iy])+r*((1-fx)*h[I+1,ix]+fx*h[I+1,iy])
    u=t-tau
    # Runoff lines contract, shift across small asperities, momentarily part and leave a meniscus.
    seed=.38*np.cos(131*a+.138*s+21*u)+.29*np.sin(207*a-.218*s-27*u)+.23*np.cos(76*a+.13*s+7.63*u)+.34*np.sin(34*a-7.26*u)
    fast=np.sin(64*a+19.5*u+.9*np.cos(31*a+11.25*u))+np.cos(138*a+37.3*u)
    if variant==1:
        drive=head+.19*seed+b*(.52*seed+.36*fast-.71)+.08
        amount=1.48*np.maximum(0,drive+.054)**.83/(1+1.85*b)
    else:
        drive=head+.16*seed+b*(.38*seed+.30*fast-.47)+.03
        if variant>=2:drive+=b*(.22*fast-.29)+.135*seed
        amount=1.04*np.maximum(0,drive+.11)**.79/(1+1.37*b)
    gate=ramp(drive,-.035,.37)
    outer=(amount+.31+.083*fast)*gate-.75*(1-gate)
    # The stone is rougher than the travelling sheet. Above head it hides the inactive geometry.
    if variant>=2:
        w0=.25*np.sin(134*a+.39*s+34*u+.68*np.sin(59*a-17.2*u))+.21*np.sin(67*a+.25*s+13.37*u)
        ripple=.16*np.sin(216*a-.43*s-37*u)+.083*np.cos(277*a+.51*s+16.8*u)
        outer+=(w0+ripple)*gate*ramp(s,11,31)
    theta=1.57*ramp(s,20,36)+.19*ramp(s,38,88)
    r0=R+np.sin(theta)*outer
    z0=Z+np.cos(theta)*outer
    # Where dry the top must be occluded on both sides of the rounded shoulder.
    eta=height(f)[-M:][None,:]-.42*ramp(s,-5,5.8)
    # Gravity draws down the stream slightly as it accelerates over the crest.
    eta=eta*(1-.50*ramp(s,-4,17))+(d['level'][f-1]+d['wash'][f-1][None,:]-.14)*(.50*ramp(s,-4,17))
    eta-=.17*ramp(s,5,17)
    turn=ramp(s,5,19.8)
    z0=(1-turn)*eta+turn*z0
    r0=(1-ramp(s,-5,1))*np.maximum(242,242+(s+5)*.312)+ramp(s,-5,1)*r0
    r0[0]=242;z0[0]=height(f)[-M:]
    # Outside the actual channels no isolated patches should shine through the back of the rock.
    drag=ramp(s,20,40)*(1-gate)
    r0-=drag*.47
    vv=np.stack([-63+r0*np.sin(a),-r0*np.cos(a),z0],axis=-1)
    vv[0,:]=np.column_stack([d['coords'][-M:],height(f)[-M:]])
    return vv,gate,amount
def overflow(f,variant=0):
    d=data()
    if f<290 or (f<400 and d['level'][f-1]<1.31):
        # A narrow submerged contact band follows the quiet waterline before it reaches the lip.
        M=int(d['M']);a=angles(M)[None,:].astype('f')
        r=np.linspace(242.,250.3,9)[:,None].astype('f')
        z0=height(f)[-M:][None,:]-.34*ramp(r,242,247)-2.3*ramp(r,247,250)
        v=np.stack([-63+r*np.sin(a),-r*np.cos(a),z0],axis=-1)
        v[0,:]=np.column_stack([d['coords'][-M:],height(f)[-M:]])
    else:
        v,gate,amount=spill_value(f,variant)
    # Zero velocity is intentional for the contact mesh, whose deformation is under 1 pixel per exposure.
    return part(v.reshape(-1,3),grid(v.shape[0],v.shape[1])[:,::-1])

@lru_cache(1)
def thin_data():
    with np.load(branch/'film.npz') as d:result={k:d[k] for k in d.files}
    M=int(data()['M']);a=angles(M)[None,:];path=result['s']
    # The fringe meets the height field along exactly the same ring of vertices.
    s=np.r_[np.linspace(-5,path[0],19,endpoint=False),path][:,None]
    R,Z=profile_at(a,s)
    result.update(a=a.astype('f'),path=s.astype('f'),R=R.astype('f'),Z=Z.astype('f'))
    return result
def thin_lip(f,variant=4):
    d=data();M=int(d['M']);t=(f-1)/24
    fp=thin_data();A=fp['a'];s=fp['path'];r=fp['R'];z=fp['Z']
    table=fp['columns'];idx=f-int(fp['start'])
    front=height(f)[-M:][None,:]
    # Keep a submerged contact ring before there is any overtopping.
    if idx<0:
        S=s[:20];rr=r[:20];Z=z[:20];depth=rr*0;wet=rr*0
    else:
        S=s;rr=r;Z=z
        depth=np.zeros_like(r);wet=np.zeros_like(r)
        depth[19:,table]=fp['depth'][idx]/1024
        wet[19:,table]=fp['damp'][idx]/255
        depth[:19]=depth[19:20];wet[:19]=wet[19:20]
    angle=1.57*ramp(S,21,35)+.19*ramp(S,38,89)
    # Small disturbances are transported along the sheet, not painted onto the rock.
    tau=.115*ramp(S,9,26)+.31*np.sqrt(np.maximum(0,S-25)/73)
    q=t-tau
    grains=(.44*np.sin(151*A+.333*S+27*q+.59*np.sin(63*A+17*q))
            +.28*np.sin(205*A-.53*S-38*q)+.27*np.cos(89*A+.217*S+17.63*q)
            +.235*np.sin(211*A+.076*S+47*q))
    gate=ramp(depth+.022*wet,.026,.176)
    outer=(-2.26+2.08*wet)*(1-gate)+gate*(.27+depth*(1.19+.35*grains)+.17*grains)
    rp=rr+np.sin(angle)*outer
    zp=Z+np.cos(angle)*outer
    # The rising meniscus reaches the inner side of the stone before the lip draws down the water.
    eta=front-.42*ramp(S,-5,5.8)
    eta=eta*(1-.61*ramp(S,-4,17))+(d['level'][f-1]+d['wash'][f-1][None,:]-.13)*(.61*ramp(S,-4,17))
    eta-=.18*ramp(S,5,17)
    y=ramp(S,5.5,18.1)
    zp=(1-y)*eta+y*zp
    rp=(1-ramp(S,-5,1))*np.maximum(242,242+(S+5)*.312)+ramp(S,-5,1)*rp
    v=np.stack([-63+rp*np.sin(A),-rp*np.cos(A),zp],-1)
    v[0]=np.column_stack([d['coords'][-M:],front[0]])
    return part(v.reshape(-1,3),grid(len(S),M)[:,::-1])
def detaching(f):
    if f<321:return []
    t=(f-1)/24
    out=[]
    for t0,phi,R,Z,v0,vlat,vz,rad,sector in thin_data()['drops']:
        age=t-t0
        if age<-.043 or age>.34:continue
        p=max(0,age)
        a=phi+vlat*p/R
        u=R+p*v0;z=Z-p*(vz+.5*gravity*p)
        if z<-83:continue
        width=rad*smooth(age,-.043,.017)
        if width<.06:continue
        out.append((-63+u*sin(a),-u*cos(a),z,width,width,width*(1.41+.29*cos(33*p+sector)),.04*sin(a),v0*sin(a)+vlat*cos(a),-v0*cos(a)+vlat*sin(a),-vz-gravity*p))
    return out
