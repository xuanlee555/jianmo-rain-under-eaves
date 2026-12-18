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
# Relative to the onset of the roof inlet simulation (5.50 seconds).
drops=[[-5.255,-3.606,-2.891,-2.58,-1.92,-1.511,-.942,-.726,.098,.482,.856,1.07,1.27,1.48,1.76,2.0,2.13],
       [-3.221,-2.557,-1.771,-1.348,-.826,-.408,.296,.581,.894,1.143,1.32,1.58,1.832,2.13],
       [-3.794,-2.86,-2.61,-2.242,-1.626,-1.006,-.647,.19,.473,.699,.965,1.165,1.31,1.633,1.86]]
def drip(k,j,start):
    if start==-5.255:
        return -16.48,-12.83,3.74,.555
    if start==-3.606:
        return 14.72,-15.05,3.26,.488
    angle=[-1.31,.73,-.60,1.27,.32,-1.03][(j+2*k)%6]+rot[k]
    x,y=21*sin(angle),-21*cos(angle)
    r=3.02+.71*sin(3.95*j+2.8*k)
    stop=(sqrt(32**2+2*g*(146 if k==0 else 112))-32)/g
    return x,y,r,stop
imp=np.loadtxt('cache/impact.csv',delimiter=',')
imp=imp[np.hypot(imp[:,1],imp[:,2])<172]
crashes=[]
for T in np.arange(1.415,5.6,.052):
 pts=imp[np.abs(imp[:,0]-T)<.026]
 if len(pts)>5:
    x,y=np.median(pts[:,1:3],axis=0);q=min(1,len(pts)/220)
    crashes.append((T,x,y,q))
rng=random.Random(500)
showers=[]
for i in range(4940):
    T=rng.uniform(-3.48,6.24);x=rng.uniform(-490,239);y=rng.uniform(-425,950)
    thin=smooth(T,-3.34,-1.61)*(1-.72*smooth(T,-.82,.02))
    squall=smooth(T,.41,3.10)
    if rng.random()>.067*thin+.68*squall:continue
    if abs(x)<65 and abs(y)<66:continue
    speed=rng.uniform(1030,1920)
    w=.030+.068*smooth(T,-.14,1.24)+.055*math.exp(-((T-.626)/.47)**2)+.036*sin(3*T)
    showers.append((T,x,y,speed,w+rng.uniform(-.016,.038),rng.uniform(.2,.48),rng.uniform(6,16)*(1+.55*squall)))
for i in range(2580):
    T=rng.uniform(2.54,6.31);x=rng.uniform(-472,220);y=rng.uniform(-430,795)
    if rng.random()>smooth(T,2.60,3.95):continue
    if abs(x)<70 and abs(y)<72:continue
    showers.append((T,x,y,rng.uniform(1390,2100),rng.uniform(.069,.138)+.038*sin(T*3),rng.uniform(.179,.414),rng.uniform(9,23)))
# Separate mid-ground rain curtain behind the hero and ahead of the garden.
for i in range(1810):
    T=rng.uniform(-3.2,6.3);x=rng.uniform(-592,308);y=rng.uniform(940,2370)
    if rng.random()>.095*smooth(T,-3.1,-1.77)+.78*smooth(T,.16,3.42):continue
    showers.append((T,x,y,rng.uniform(1200,1950),rng.uniform(.045,.152),rng.uniform(.47,.97),rng.uniform(14,42)))
# hits on stone basin. plane center x=-63 mm
ripples=[(T,x,y,r*1.4) for T,x,y,*_,r,L in showers if math.hypot(x+63,y)<242]
for j,start in enumerate(drops[0]):
    x,y,r,d=drip(0,j,start);ripples.append((start+d,x*.90,y*.90,1.2*r))
ripples.extend([(-2.63,-104,44,1.28),(-2.206,-172,76,1.07),(-1.85,-215,-56,1.48),(-1.44,-163,-44,1.22),(-1.038,-11,133,1.2),(-.74,-142,18,1.57),(.24,-177,91,1.15),(.79,-116,-104,1.46),(1.27,-256,-31,1.25)])
rng=random.Random(101)
splash=[]
for T,x,y,q in crashes:
    for i in range(int(13*q+2)):
        a=rng.random()*twopi;spd=rng.uniform(63,208);r=rng.uniform(.31,1.07);vz=rng.uniform(65,263)
        splash.append((T+rng.uniform(-.022,.022),x,y,a,spd,r,vz))
def moving(f):
    t=(f-133)/24
    parts=[];d=[];rain=[]
    file='cache/fluid%03d.npz'%(f-132)
    if os.path.exists(file):
        with np.load(file) as a:parts.append((a['v'],a['f']))
    for k in range(3):
        base=157+140*k
        for j,start in enumerate(drops[k]):
            x,y,r,stop=drip(k,j,start)
            age=t-start
            if start in (-5.255,-3.606):
                age*=((sqrt(32**2+2*g*146)-32)/g)/stop
                stop=(sqrt(32**2+2*g*146)-32)/g
            if age<-.33 or age>stop+.014:continue
            if age<0:
                wet=smooth(age,-.415 if start==-5.255 else -.33,-.051)
                stretch=smooth(age,-.13,.025)
                rr=r*(.12+.88*wet)
                z=base-1-rr*.69-stretch*7
                if start==-5.255:
                    curve=np.array([0,.025,.078,.14,.245,.33,.44,.55,.65,.74,.83,.92,1.])
                    heights=z-rr*1.2+(base+1.7-z+rr*1.2)*curve
                    widths=rr*np.array([.001,.41,.69,.91,1,.954,.78,.545,.466-.383*stretch,.46-.362*stretch,.53-.27*stretch,.74,.84])
                    parts.append(cylinder(x+curve*0,y+curve*0,heights,widths,36))
                    continue
                d.append((x,y,z,rr,rr,rr*(1.1+.49*stretch),0))
                # hourglass neck extends up into the wet rim
                h=np.linspace(0,1,24 if start==-5.255 else 13)
                rad=(.87-.48*stretch+.39*np.cos(h*twopi)+.09*h)*rr
                parts.append(cylinder(x+h*0,y+h*0,z+(base-z+1)*h,rad))
            else:
                z=base-10.35-32*age-.5*g*age**2
                sc=1-.1*age/stop
                rz=r*(1.11+.39*math.exp(-age*13)+.09*sin(47*age))
                # Volume-preserving change in width as the pendant relaxes, damped surface-tension wobble
                rxy=r*sqrt(r/max(.6*r,rz))
                d.append((x*sc,y*sc,z,rxy,rxy,rz,.044*math.exp(-age*3)*sin(74*age)))
                if age<.095:
                    d.append((x,y,base-1.2,r*.6,r*.6,r*(2.7-19*age),0))
                if j%4==2 and age>.05 and age<stop-.018:
                    d.append((x*sc,y*sc,z+7+age*16,r*.35,r*.35,r*.47,0))
        # trough-fed surface runnels travel downward over the petals and rejoin falling body
        for j in [0,1,2,3,4,5]:
            a0=rot[k]+(j+.5)*pi/3
            start=2.12+.12*(2-k)+.39*sin(j*3.67+k)
            W=smooth(t,start,start+.62)
            if W<.005:continue
            u=np.linspace(max(0,1-1.18*W),1,82)
            h=lip(a0,k)*u
            a=a0+.024*np.sin(.142*h+6*t+j)+.036*np.sin(.04*h+k)
            R=rim(h,a,k)+.9
            z=h+base
            rad=(.98+.45*cos(j+3*k)+W*(1.9+.85*sin(j*7+k)))*(.93+.24*np.sin(.29*h+19*t)+.14*np.sin(.6*h+27*t+k))*(.5+.5*W)
            if u[0]==0:
                h2=np.linspace(-29,-.3,22);R=np.r_[20.6+.61*h2,R];a=np.r_[np.full(len(h2),a[0]),a]
                z=np.r_[base+h2,z];rad=np.r_[rad[0]*(1+.23*np.sin(.32*h2+t*23)),rad]
            rad[[0,-1]]=.012
            parts.append(cylinder(R*np.sin(a),-R*np.cos(a),z,rad,12))
            # Fluted, wetting sheet wider than the bead flowing down its channel.
            if W>.14:
                v=np.linspace(-1,1,13)[None,:]
                aa=a[:,None]+v*(.038+.063*W+.024*np.sin(z[:,None]*.23+t*18+k))
                hh=np.maximum(0,z[:,None]-base)
                outer=rim(hh,aa,k)+.95+(1-v*v)*(.21+.6*W+.23*np.sin(z[:,None]*.4+t*26))
                outer=np.where(hh<.001,R[:,None]-.3,outer)
                outer-=.5*v**8
                film=np.stack([outer*np.sin(aa),-outer*np.cos(aa),z[:,None]+0*v],2).reshape(-1,3)
                parts.append((film,grid(len(z),13,False)))
                # diverging lip veins rejoining the jet under gravity
                if W>.92 and j%2==0:
                    xtra=np.linspace(-53,0,44)
                    r2=20.6+.31*xtra+4*np.sin(xtra*.065+t*7+j)*np.sin(xtra*.061)
                    phi=a0+.13*np.sin(xtra*.082+2*t)
                    ww=W*(1.42+1.12*sin(3.1*t+j)**2)*(.86+.28*np.sin(.31*xtra+22*t)+.13*np.cos(.6*xtra+15*t))
                    ww[[0,-1]]=.01
                    parts.append(cylinder(r2*np.sin(phi),-r2*np.cos(phi),base+xtra,ww,12))
            if u[0]>0:
                rr=rad[1]*1.35;d.append((R[0]*sin(a[0]),-R[0]*cos(a[0]),z[0],rr,rr,rr*1.3,0))
    for T,x,y,a,s,r,w in splash:
        dt=t-T
        if dt<=0 or dt>=2*w/g:continue
        L=11+dt*s
        d.append((x+L*cos(a),y+L*sin(a),1.4+dt*(w-.5*g*dt),r,r,r*1.28,.12*cos(a)))
    for T,x,y,v,slant,r,L in showers:
        z=(T-t)*v
        if z<(-275 if y>490 else 0) or z>710:continue
        rain.append((x+slant*z,y,z,r,r,L,slant))
    # Cup-lip scatter generated by the stronger incident flow. Ballistic return to wet petals.
    for k in (0,1):
        z0=157+140*k
        for index in range(91):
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
    age=t+4.7
    if .028<age<.252:
        k=age-.028
        h=k*(99.3-.5*887*k)
        r=1.50+.18*math.sin(k*38)
        d.append((-14.82,-11.54,h+1.1,r,r,r*(1.5-.45*math.sin(k*13)),.052))
    # Water overtops low spots in the stone rim as the basin fills.
    for i,angle in enumerate([-.86,-.52,-.435,-.21,-.155,.05,.12,.43,.58]):
        onset=2.96+.38*sin(3.79*i)+.34*(i%3)
        weight=smooth(t,onset,onset+.58)
        if weight<=0:continue
        b=np.linspace(0,1,61)*weight
        # a traveling front crosses the lip before dropping over the stone
        r=np.interp(b,[0,.087,.19,.30,.39,.52,.69,1],[239,247,258,267,272,273.8,275,276])
        zz=np.interp(b,[0,.087,.19,.30,.39,.52,.69,1],[3.5,5.45,7.18,5.88,1,-13,-35,-105])
        phi=angle+.006*np.sin(14*b+5*t+i)*b+.004*np.cos(23*b+11*t)
        a=phi[:,None]+np.linspace(-1,1,10)[None,:]*(.009+.038*(.5+.5*sin(i*4.8)))*(.95+.18*np.sin(b*25+t*14))[:,None]
        r=r[:,None]+.57*np.cos(6*a+38*b[:,None]+14*t)+.24*np.sin(53*a-26*b[:,None]-11*t)
        w=np.stack([-63+r*np.sin(a),-r*np.cos(a),zz[:,None]+.31*np.sin(a*45+33*b[:,None]+13*t)],2)
        parts.append((w.reshape(-1,3),grid(len(r),10,False)))
        if weight<.96:d.append((*w[-1,5],1.8,1.8,2.6,0))
    # Secondary spray carried by the lateral surge. Launch at the intersection
    # with the moving pool, never as a static corona at the bottom of a cup.
    for T0,x0,y0,aa,rho,R,v0 in swirls:
        dt=t-T0
        if dt<0 or dt>2*v0/g:continue
        H=3.9*smooth(t,1.56,3.83)+.67*smooth(t,3.02,4.32)+dt*(v0-g*.5*dt)
        rad=9+rho*dt
        x1=x0+rad*cos(aa);y1=y0+rad*sin(aa)
        vx=rho*cos(aa)
        d.append((x1,y1,H,R,R,R*(1.1+abs(v0-g*dt)*.0013),.27*vx/max(1,rho)))
    # Narrow secondary droplets falling from the visibly wet outer seams.
    for j in range(30):
        k=j%3
        onset=2.51+j*.098+.11*sin(j*12.46)
        a=rot[k]+(.5+[0,5,1,4][j%4])*pi/3
        age=t-onset
        if age<-.09 or age>.462:continue
        z0=157+140*k
        if age>=0:
            z1=z0-4.4-151*age-.5*g*age**2
            if z1<0 or (k and z1<z0-117):continue
            rad=24.7+26*age
            r=(.686+.45*sin(4.5*j)**2)*1.17
            d.append((rad*sin(a),-rad*cos(a),z1,r,r,1.62*r,.018))
        else:
            rr=1.17*smooth(age,-.09,0)
            if rr>.01:d.append((23.5*sin(a),-23.5*cos(a),z0-.54,rr,rr,rr*3,0))
    parts.append(balls(d,24 if t<-3.24 else 12))
    return join(parts),balls(rain,6)
# Wave packets on a height field. Each packet expands from one measured or authored impact.
N=336
y,x=np.mgrid[-251:251:complex(N),-314:188:complex(N)].astype('f')
# Deterministic capillary-wave spectrum on the foreground water.
wind_rng=random.Random(7097)
spectrum=[]
for i in range(36):
    a=wind_rng.uniform(0,twopi);wavelength=8.5*(6.92**(i/35.))
    w=twopi/wavelength;omega=sqrt(g*w+10.8*w**3)
    spectrum.append((w*cos(a),w*sin(a),wind_rng.uniform(0,twopi),omega,.023*(wavelength/8.5)**.91))
swirls=[]
for T,X,Y,q in crashes:
    for i in range(int(q*13)):
        swirls.append((T+wind_rng.uniform(-.021,.024),X,Y,wind_rng.random()*twopi,wind_rng.uniform(45,280),wind_rng.uniform(.22,.78),wind_rng.uniform(47,281)))
_rng=np.random.default_rng(2924)
_grain=_rng.standard_normal((40,121,149)).astype("f")
def turbulence(u,v,t):
    # Cubic easing of a continuous stochastic field. The advected layers
    # are rotated independently, with different spatial / temporal scales.
    def split(q,period):
        k=np.floor(q)
        frac=q-k
        return k.astype('i')%period,(k.astype('i')+1)%period,frac*frac*(3-2*frac)
    i,I,a=split(u,149);j,J,b=split(v,121)
    k=math.floor(t);c=t-k;c=c*c*(3-2*c)
    def field(k):
        g=_grain[k%40]
        return (1-a)*((1-b)*g[j,i]+b*g[J,i])+a*((1-b)*g[j,I]+b*g[J,I])
    return (1-c)*field(k)+c*field(k+1)
def pond(f):
    t=(f-133)/24
    z=.13*np.sin(x*.061+y*.028+2.2*t)+.086*np.cos(x*.027-y*.067+3.23*t)
    z*=.24+.76*smooth(t,-4.7,-3.23)
    for T,X,Y,A in ripples:
        age=t-T
        if age<0 or age>1.55:continue
        r=np.sqrt((x-X)**2+(y-Y)**2)
        s=r-137*age
        if T<-4.50:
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
        s=r-167*age+1.3*np.sin(.13*yy+.07*xx+t*7.5)
        z[sub]+=A*smooth(age,0,.045)*np.exp(-age*2.55)*(1.0*np.cos(.281*s+.44*sin(25*T))*np.exp(-((s-7)/19)**2) + np.exp(-age*15)*(-6.3*np.exp(-r*r/232)+np.exp(-((r-19)/9)**2)*(6.1+1.7*np.sin(np.arctan2(yy,xx)*7+1.1*np.sin(.35*xx+.42*yy)+T*24))))
    q=smooth(t,1.48,2.83)
    breeze=.225*math.exp(-((t-.33)/.30)**2)+.06*smooth(t,-3.67,-1.58)
    if t>-3.67:
        for kx,ky,a,w,amp in spectrum:
            z+=(q+breeze)*amp*np.sin(kx*x+ky*y-w*t+a)
        # A front sweeps from the left in the brief pause before the downpour.
        drift=x+130-517*(t-.155)
        z+=.43*np.cos(.27*drift+np.sin(.032*y))*np.exp(-((drift+36)/130)**2)*np.exp(-((t-.32)/.55)**2)
    if t>1.41:
        # The arrival patch follows the measured pressure centroid with ca. 40 ms lag.
        hot=[(X,Y,A*math.exp(-((t-T-.048)/.055)**2)) for T,X,Y,A in crashes if -.023<t-T<.169]
        if hot:
            strength=sum(q0 for _,_,q0 in hot)
            X=sum(x0*q0 for x0,_,q0 in hot)/strength
            Y=sum(y0*q0 for _,y0,q0 in hot)/strength
            i=max(0,int((Y+251-90)/1.5));j=max(0,int((X+314-90)/1.5))
            sl=np.s_[i:i+122,j:j+122]
            xx=x[sl]-X;yy=y[sl]-Y
            r=np.sqrt(.9*xx*xx+1.1*yy*yy)
            w=turbulence(.096*xx+.062*yy-3*t,.108*yy-.038*xx-1.7*t,t*9)
            a=xx+1.8*w;b=yy+2.3*w
            field=1.65*w+1.11*turbulence(.23*a-.12*b+4*t,.18*b+.11*a-4.6*t,12*t)+.51*turbulence(.33*a+.16*b-6*t,.36*b-.17*a+9*t,11*t)
            z[sl]+=min(1.35,strength*.99)*np.exp(-r*r/1727)*np.clip(field,-3.6,4.2)
    z+=3.91*smooth(t,1.56,3.83)+.68*smooth(t,3.02,4.32)
    z-=np.minimum(14,np.maximum(0,np.hypot(x+63,y)-245)*2)
    radius=np.hypot(x+63,y)
    scale=np.minimum(1,(251+.06*(radius-251))/np.maximum(radius,1))
    xx=(x+63)*scale-63
    yy=y*scale
    return np.stack([xx,yy,z],2).reshape(-1,3),grid(N,N,False)

def garden(f):
    t=(f-1)/24
    forms=[]; specks=[]
    for i,(u,Y,w,pitch,top) in enumerate([(.389,2480,.045,.053,.563),(.325,5050,.019,.023,.477)]):
        fac=1+Y/1800
        x0=-105.5+(u-.5)*450*fac
        for j in range(24):
            vv=top-j*pitch
            if vv<-.09:break
            z=210-.055*Y+(.5-vv)*600*fac
            length=pitch*600*fac*.62
            front=smooth(t,1.71+.072*(13-j)+i*.34,2.81+.078*(13-j)+.3*i)
            if not front: continue
            H=np.linspace(0,1,22)
            rain=smooth(t,5.74,8.8)
            a=6.56*t+j*1.7+H*3.2
            R=(4.22+7.43*rain)*front*(.905+.22*np.sin(a)+.17*np.cos(a*1.47))*(1-.28*i)
            X=x0+1.1*np.sin(a)+rain*1.6*np.cos(1.64*a)
            forms.append(cylinder(X,np.full_like(H,Y-5.6),z-H[::-1]*length,R,10))
            if front>.57:
                xedge=X+R*(1.17+.31*np.sin(a*.94+1.06))
                forms.append(cylinder(xedge,np.full_like(H,Y-7.8),z-H[::-1]*length,.36*R,6))
    if not forms: return balls([],6)
    return join(forms)

# Paving and step impacts form very low spray at their actual depths. Rendered
# in a separate cache object with a cool, partially transparent material.
pave=[]
rng_p=random.Random(1574)
for i in range(3280):
    T=rng_p.uniform(2.24,11.3)
    if rng_p.random()>.047*smooth(T,2.4,3.8)+.67*smooth(T,6.23,8.73):continue
    Y=rng_p.uniform(1557,5650)
    X=rng_p.uniform(-727,385)
    if (X+227)**2+(Y-2480)**2<170**2:continue
    if (X+403)**2+(Y-5050)**2<140**2:continue
    Z=-244 if X>-393 else -204+43*int((-X-393)/220)
    pave.append((T,X,Y,Z,rng_p.uniform(9,42),rng_p.uniform(0,twopi)))
def pavement(f):
    t=(f-1)/24
    micro=[]
    for T,X,Y,Z,H,a in pave:
        age=t-T
        if age<0 or age>.156:continue
        for i in range(3):
            k=age/(.096+.025*i)
            if k>1:continue
            a1=a+i*2.17
            h=k*(1-k)*H*4*(1-.22*i)
            r=2.1*(1-.53*k)
            micro.append((X+cos(a1)*k*H,Y+sin(a1)*k*H,Z+h,r,r,r*(1.22+1.7*abs(2*k-1)),.28*cos(a1)))
    return balls(micro,6)
