import os,random,math
import numpy as np
from math import sin,cos,pi,sqrt
from functools import lru_cache
twopi=2*pi
rot=[-.23,.29,-.08]
def lip(a,k): return 62+(15+2*np.sin(a*3+k))*((1+np.cos(6*(a-rot[k])))*.5)**1.38+1.7*np.sin(3*a+k)
def rim(h,a,k):
    q=np.cos(6*(a-rot[k]))
    return np.sqrt(20.6**2+72*h-.68*h*h)+np.minimum(1,h*.03)*(1.63*q-1.37*((1-q)/2)**8+1.1*np.sin(a*3+1.1*k)+.32*np.sin(11*a+.09*h+k)) + (np.maximum(h-64,0)*.28)
def smooth(x,a,b):
    u=max(0,min(1,(x-a)/(b-a)))
    return u*u*(3-2*u)
def join(parts):
    verts=[];tris=[];offset=0
    for v,f in parts:
        verts.append(v);tris.append(f+offset);offset+=len(v)
    return np.concatenate(verts).astype('f'),np.concatenate(tris).astype('i')
@lru_cache(None)
def grid(H,W,loop=True):
    ij=np.arange(H*W,dtype='i').reshape(H,W)[:-1]
    nx=np.roll(ij,-1,axis=1)
    if not loop: ij,nx=ij[:,:-1],nx[:,:-1]
    a,b=ij.ravel(),nx.ravel()
    return np.vstack([np.stack([a,b,b+W],1),np.stack([a,b+W,a+W],1)])
def cylinder(cx,cy,z,r,n=12):
    a=np.arange(n)[None,:]*twopi/n
    x=cx[:,None]+r[:,None]*np.cos(a)
    y=cy[:,None]+r[:,None]*np.sin(a)
    return np.stack([x,y,z[:,None]+0*a],2).reshape(-1,3),grid(len(z),n)
@lru_cache(None)
def ballbase(n):
    z=np.linspace(-pi/2,pi/2,n//2+2)[1:-1,None];a=np.arange(n)[None,:]*twopi/n
    v=np.stack([np.cos(z)*np.cos(a),np.cos(z)*np.sin(a),np.sin(z)+0*a],2).reshape(-1,3)
    L=len(v);f=grid(n//2,n);a=np.arange(n);b=(a+1)%n
    return np.vstack([v,[0,0,-1],[0,0,1]]),np.vstack([f,np.stack([a,0*a+L,b],1),np.stack([a+L-n,b+L-n,0*a+L+1],1)])
def balls(lst,n=10):
    if not lst:lst=[(-500,0,-300,.01,.01,.01,0)]
    ar=np.asarray(lst)
    v,f=ballbase(n)
    vs=ar[:,None,:3]+ar[:,None,3:6]*v[None,:,:]
    vs[:,:,0]+=(vs[:,:,2]-ar[:,2:3])*ar[:,6:7]
    return vs.reshape(-1,3),(np.arange(len(lst))[:,None,None]*len(v)+f[None,:,:]).reshape(-1,3)
# staging in display seconds, same slow motion ratio as the particle solve
g=9810*(.0018*9*24)**2
drops=[[-.34,.089,.50,.94,1.19,1.47,1.66,1.91,2.14,2.36,2.58,2.88,3.21,3.56,3.83],[-.12,.20,.64,.97,1.29,1.46,1.70,1.94,2.32,2.7,3.04,3.41,3.75,3.95],[-.025,.34,.77,.91,1.09,1.34,1.61,1.91,2.23,2.49,2.84,3.26,3.56,3.89]]
# Preroll relative to the first four-second shot. Negative times separate isolated falls from drizzle.
drops[0].extend([-3.22,-2.115,-1.54,-1.095])
drops[1].extend([-1.817,-1.18,-.637])
drops[2].extend([-1.99,-1.323,-.824,-.405])
def drip(k,j,start):
    if start==-3.22:
        return -16.48,-12.83,3.96,.68
    if start==-2.115:
        return 14.72,-15.05,3.47,.528
    angle=[-1.31,.73,-.60,1.27,.32,-1.03][(j+2*k)%6]+rot[k]
    x,y=21*sin(angle),-21*cos(angle)
    r=3.02+.71*sin(3.95*j+2.8*k)
    stop=(sqrt(32**2+2*g*(146 if k==0 else 112))-32)/g
    return x,y,r,stop
imp=np.loadtxt('cache/impact.csv',delimiter=',')
imp=imp[np.hypot(imp[:,1],imp[:,2])<172]
crashes=[]
for T in np.arange(1.415,4.64,.052):
 pts=imp[np.abs(imp[:,0]-T)<.026]
 if len(pts)>5:
    x,y=np.median(pts[:,1:3],axis=0);q=min(1,len(pts)/220)
    crashes.append((T,x,y,q))
rng=random.Random(500)
showers=[]
for i in range(1780):
    T=rng.uniform(-1.5,5.6);x=rng.uniform(-550,260); y=rng.uniform(-470,1040)
    if rng.random()>.145+.855*smooth(T-.22,.69,2.82): continue
    if abs(x)<66 and abs(y)<69:continue
    speed=rng.uniform(1120,2060)
    showers.append((T,x,y,speed,rng.uniform(.044,.099),rng.uniform(.22,.50),rng.uniform(6,19)))
# A denser curtain of longer fine streaks builds only after the main inlet has filled
for i in range(1500):
    T=rng.uniform(3.012,5.25);x=rng.uniform(-478,199); y=rng.uniform(-426,720)
    if rng.random()>smooth(T,3.01,3.96):continue
    if abs(x)<70 and abs(y)<78:continue
    showers.append((T,x,y,rng.uniform(1270,2130),rng.uniform(.059,.115),rng.uniform(.18,.416),rng.uniform(6,24)))
# hits on stone basin. plane center x=-63 mm
ripples=[(T,x,y,r*1.4) for T,x,y,*_,r,L in showers if math.hypot(x+63,y)<242]
for j,start in enumerate(drops[0]):
    x,y,r,d=drip(0,j,start);ripples.append((start+d,x*.90,y*.90,1.2*r))
ripples.extend([(-.55,-133,7,1.9),(-.12,-224,-47,1.45),(.235,-191,99,1.1),(.79,-109,-94,1.36),(1.27,-241,-62,1.3)])
rng=random.Random(101)
splash=[]
for T,x,y,q in crashes:
    for i in range(int(10*q+2)):
        a=rng.random()*twopi;spd=rng.uniform(63,208);r=rng.uniform(.36,1.28);vz=rng.uniform(65,263)
        splash.append((T+rng.uniform(-.022,.022),x,y,a,spd,r,vz))
def moving(f):
    t=(f-85)/24
    parts=[];d=[];rain=[]
    file='cache/fluid%03d.npz'%(f-84)
    if os.path.exists(file):
        with np.load(file) as a:parts.append((a['v'],a['f']))
    for k in range(3):
        base=157+140*k
        for j,start in enumerate(drops[k]):
            x,y,r,stop=drip(k,j,start)
            age=t-start
            if start in (-3.22,-2.115):
                age*=((sqrt(32**2+2*g*146)-32)/g)/stop
                stop=(sqrt(32**2+2*g*146)-32)/g
            if age<-.33 or age>stop+.014:continue
            if age<0:
                wet=smooth(age,-.33,-.04)
                stretch=smooth(age,-.13,.025)
                rr=r*(.12+.88*wet)
                z=base-1-rr*.69-stretch*7
                d.append((x,y,z,rr,rr,rr*(1.1+.49*stretch),0))
                # hourglass neck extends up into the wet rim
                h=np.linspace(0,1,24 if start==-3.22 else 13)
                rad=(.87-.48*stretch+.39*np.cos(h*twopi)+.09*h)*rr
                parts.append(cylinder(x+h*0,y+h*0,z+(base-z+1)*h,rad))
            else:
                z=base-10.6-32*age-.5*g*age**2
                sc=1-.1*age/stop
                rz=r*(1.11+.39*math.exp(-age*13)+.09*sin(47*age))
                d.append((x*sc,y*sc,z,r,r,rz,0))
                if age<.095:
                    d.append((x,y,base-1.2,r*.6,r*.6,r*(2.7-19*age),0))
                if j%3==1 and age>.03 and start!=-2.115:
                    d.append((x*sc,y*sc,z+7+age*16,r*.35,r*.35,r*.47,0))
        # trough-fed surface runnels travel downward over the petals and rejoin falling body
        for j in [0,1,3,4,5]:
            a0=rot[k]+(j+.5)*pi/3
            start=2.12+.12*(2-k)+.39*sin(j*3.67+k)
            W=smooth(t,start,start+.62)
            if W<.005:continue
            u=np.linspace(max(0,1-1.18*W),1,82)
            h=lip(a0,k)*u
            a=a0+.024*np.sin(.142*h+6*t+j)+.036*np.sin(.04*h+k)
            R=rim(h,a,k)+.9
            z=h+base
            rad=(.98+.40*cos(j+3*k)+W*(1.66+.82*sin(j*7+k)))*(.93+.24*np.sin(.29*h+19*t)+.14*np.sin(.6*h+27*t+k))*(.5+.5*W)
            if u[0]==0:
                h2=np.linspace(-29,-.3,22);R=np.r_[20.6+.61*h2,R];a=np.r_[np.full(len(h2),a[0]),a]
                z=np.r_[base+h2,z];rad=np.r_[rad[0]*(1+.23*np.sin(.32*h2+t*23)),rad]
            rad[[0,-1]]=.012
            parts.append(cylinder(R*np.sin(a),-R*np.cos(a),z,rad,10))
            if u[0]>0:
                rr=rad[1]*1.35;d.append((R[0]*sin(a[0]),-R[0]*cos(a[0]),z[0],rr,rr,rr*1.3,0))
    for T,x,y,a,s,r,w in splash:
        dt=t-T
        if dt<=0 or dt>=2*w/g:continue
        L=11+dt*s
        d.append((x+L*cos(a),y+L*sin(a),1.4+dt*(w-.5*g*dt),r,r,r*1.28,.12*cos(a)))
    for T,x,y,v,slant,r,L in showers:
        z=(T-t)*v
        if z<0 or z>710:continue
        rain.append((x+slant*z,y,z,r,r,L,slant))
    # Cup-lip scatter generated by the stronger incident flow. Ballistic return to wet petals.
    for k in (0,1):
        z0=157+140*k
        for index in range(66):
            seed=219*k+index
            a=seed*2.399+1.06
            age=t-(2.12-.19*k+index*.041+.08*sin(5*seed))
            V0=92+98*(.5+.5*cos(seed*8.16))
            if age<=0 or age>2*V0/g:continue
            span=39+42*age
            h=lip(a,k)-6+V0*age-.5*g*age*age
            radius=.52+.55*(.5+.5*sin(seed*1.856))
            d.append((span*sin(a),-span*cos(a),z0+h,radius,radius,radius*1.29,.041))
    # Rebound bead at the first isolated impact, born at the surface
    age=t+2.54
    if .028<age<.252:
        k=age-.028
        h=k*(99.3-.5*887*k)
        r=1.50+.18*math.sin(k*38)
        d.append((-14.82,-11.54,h+1.1,r,r,r*(1.5-.45*math.sin(k*13)),.052))
    parts.append(balls(d,24 if t<-1.56 else 12))
    return join(parts),balls(rain,6)
# Wave packets on a height field. Each packet expands from one measured or authored impact.
N=336
y,x=np.mgrid[-251:251:complex(N),-314:188:complex(N)].astype('f')
def pond(f):
    t=(f-85)/24
    z=.13*np.sin(x*.061+y*.028+2.2*t)+.086*np.cos(x*.027-y*.067+3.23*t)
    z*=.24+.76*smooth(t,-2.54,-1.48)
    for T,X,Y,A in ripples:
        age=t-T
        if age<0 or age>1.55:continue
        r=np.sqrt((x-X)**2+(y-Y)**2)
        s=r-137*age
        if T<-2.51:
            # Rapid cavity, rim, recoil column, then a damped train of free rings.
            z+=(-5*np.exp(-(r/4.6)**2)*np.exp(-((age-.017)/.023)**2)
                 +3.7*np.exp(-((r-6.7)/3.2)**2)*np.exp(-((age-.045)/.035)**2)
                 +7.9*np.exp(-(r/3.7)**2)*np.exp(-((age-.082)/.043)**2))
            s=r-126*age
            z+=3.24*smooth(age,0,.068)*np.exp(-age*1.91)*np.cos(.37*s)*np.exp(-((s+6)/(13+13*age))**2)
            continue
        z+=A*smooth(age,0,.052)*np.exp(-age*1.85)*(.7*np.cos(.46*s)*np.exp(-((s+5)/(12+8*age))**2)+2.7*np.exp(-r*r/21)*np.exp(-age*23))
    for T,X,Y,A in crashes:
        age=t-T
        if age<0 or age>1.06:continue
        i=max(0,int((Y+251-210*age-64)/1.5));j=max(0,int((X+314-210*age-64)/1.5)); n=int((210*age+64)*1.34)+2
        sub=np.s_[i:i+n,j:j+n];xx=x[sub]-X;yy=y[sub]-Y;r=np.sqrt(xx*xx+yy*yy)
        s=r-167*age
        z[sub]+=A*smooth(age,0,.045)*np.exp(-age*2.55)*(1.0*np.cos(.281*s+.44*sin(25*T))*np.exp(-((s-7)/19)**2) + np.exp(-age*15)*(-6.3*np.exp(-r*r/232)+np.exp(-((r-19)/9)**2)*(6.6+3*np.sin(xx*.51+T*47)*np.cos(yy*.43+t*25))))
    q=smooth(t,1.48,2.83)
    fxy=.28*np.sin(.089*x-.13*y+4.65*t)+.28*np.cos(.19*x+.19*y-6.5*t)
    z+=q*(fxy+.16*np.sin(.28*x+fxy*3.2-.31*y+8.7*t)+.08*np.cos(.52*x+.25*y+12*t))
    for T,X,Y,A in crashes:
        if 0<t-T<.13:
            r=np.sqrt((x-X)**2+(y-Y)**2)
            z+=A*smooth(t-T,0,.045)*smooth(t-T,.13,.065)*np.exp(-r*r/1824)*(2.1*np.sin(x*.34+y*.18+t*31)*np.cos(y*.36-.18*x+t*14)+1.28*np.cos(x*.84-.36*y-27*t))
    z-=np.minimum(14,np.maximum(0,np.hypot(x+63,y)-245)*2)
    radius=np.hypot(x+63,y)
    scale=np.minimum(1,(251+.06*(radius-251))/np.maximum(radius,1))
    xx=(x+63)*scale-63
    yy=y*scale
    return np.stack([xx,yy,z],2).reshape(-1,3),grid(N,N,False)
