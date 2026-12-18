"""Small-scale action outside the particle support. All strokes, satellites and wakes have individual clocks."""
from meshes import *
from timeline import *
from basin import data,branch,spray_data,pond,overflow,case,thin_lip,detaching
import numpy as np
from math import exp
def hero(parts,spheres,t):
    for e in drops:
        start=e['release'];age=t-start;dt=t-e['t'];grow=e['grow'];k=e['k']
        if age < -grow or dt>.34:continue
        base=157+k*140;r=e['r'];a=e['angle'];x=e['x0'];y=e['y0'];j=e['index']
        if age<0:
            # Pendant neck woven into the rolled drain. Letting the contact line creep prevents a held pose.
            wet=smooth(age,-grow,-.029)
            u=smooth(age,-.145,.017);pin=smooth(age,-.069,.008)
            rr=r*(.10+.90*wet)
            aa=a+(.089+.021*sin(j))*(1-wet)+.011*sin(14*age+2.5*j)*(1-u)
            rad=20.43+.46*u+.31*(1-wet)
            x=rad*sin(aa);y=-rad*cos(aa)
            z=base-1.02-rr*.68-u*(3.30+1.01*rr)
            # Cubic interpolation around the belly gives a smooth shoulder and a pinched isthmus.
            s=np.array([0,.009,.023,.049,.081,.123,.172,.221,.273,.324,.374,.43,.48,.535,.585,.632,.681,.725,.77,.812,.859,.907,.954,1.])
            za=z-(1.065+.276*u)*rr
            zz=za+(base+1.02-za)*s
            belly=np.sqrt(np.maximum(0,1-((s-.359)/.359)**2))
            neck=.73-.61*pin
            tube=neck+.52*smooth(age,-.13,-.05)*np.exp(-((s-.982)/.11)**2)+.17*np.exp(-((s-.91)/.18)**2)
            size=rr*np.sqrt(np.maximum(.0001,belly**2*(1-.16*u)+np.square(tube)*ramp(s,.32,.69)))
            size*=1-.159*pin*np.exp(-((s-.69)/.087)**2)
            size[0]=.008
            ax=x-.37*(1-s)*sin(j+8*age)
            ay=y+.21*(1-s)*cos(j+10*age)
            speed=np.column_stack([0*s,0*s,-(1-s)*(1.85+39*exp(-((age+.069)/.065)**2))])
            parts.append(packet(ax,ay,zz,size,speed,36 if t<7.2 else 18))
            continue
        if dt<.006:
            z=e['z0']-age*(e['v']+.5*gravity*age)
            dx=e['vx'];dy=e['vy']
            anchor=x+age*dx;ay=y+age*dy
            vz=-e['v']-age*gravity
            # Approximate the second capillary mode at constant volume.
            kappa=1.057+.34*exp(-19*age)+(.156*exp(-3.36*age))*sin(44*age+1.796)
            rad=r/sqrt(kappa)
            spheres.append((anchor,ay,z,rad,rad,r*kappa,.045*sin(34*age)*exp(-3.8*age),dx,dy,vz))
            if age<.13:
                w=r*(.54-.33*smooth(age,0,.117))
                spheres.append((x,y,base-1.42,w,w,r*(2.14-1.78*smooth(age,-.019,.085)),0,0,0,17.3))
            # A small secondary bead pinches off only from the heaviest pendants.
            if (j in [0,3,7,11,17,23]) and age>.019:
                aa=age-.019
                rs=r*(.248+.046*cos(j))
                spheres.append((x+aa*dx*.87,y+aa*dy*.91,base-6.1-aa*(e['v']*.62+.5*gravity*aa),rs,rs,rs*1.24,.017,dx*.87,dy*.91,-e['v']*.62-gravity*aa))
        if not k and .06<dt<.34 and e['bounce']>.48:
            # Free-surface recoil, then a small returning bead. Simulated drop and ring positions coincide.
            alpha=dt-.071
            speed=81.3+e['bounce']*29.9
            z=5.08+alpha*(speed-gravity*.5*alpha)
            if z>-.24:
                rad=(.72+.54*e['bounce'])*smooth(dt,.06,.089)
                spheres.append((e['x']+alpha*4.2,e['y']-alpha*.8,z,rad,rad,rad*(1.21+.27*cos(41*alpha)),.054,4.2,-.8,speed-gravity*alpha))
def wet_chain(parts,bead,t):
    if t<8.55 or t>13.5:return
    for k in (0,1,2):
        base=157+k*140
        h=np.linspace(97 if k else 14,0,84 if k else 24)
        z=base+1.92-h
        # Select the exposed flank on alternating links before opening a second route.
        for side in (1,-1):
            if side<0 and not k:continue
            lag=h*.00349;u=t-lag
            q=film(u,k)
            q=q*.81 if side>0 else np.maximum(q-3.09,0)*.28
            if not np.any(q>.05):continue
            phase=.14*h+11.38*t+1.28*k
            x=side*(6.79+1.11*np.sin(.157*h-.34*k)+.86*np.sin(phase)*ramp(q,0,4)+.44*np.sin(.32*h+18*t))
            y=-1.98+1.85*np.sin(.174*h-1.8*t+k)+.53*np.cos(.073*h-12*t)
            if side<0:y=1.2+.64*np.cos(h*.15-1.96*t)
            rad=np.sqrt(q*1000/(pi*(430+4.1*h)))*(.98+.16*np.sin(.15*h-12.87*t)+.13*np.cos(.32*h-14*t))
            rad*=1+.51*np.exp(-((np.mod(h-147*t+side*7,33)-16)/3.21)**2)
            sel=np.flatnonzero(rad>.076)
            if len(sel)<3:continue
            s=slice(sel[0],sel[-1]+1);rr=rad[s].copy()
            if sel[0]>0:
                r=max(.46,min(1.48,rr[1]*1.45))
                bead.append((x[sel[0]],y[sel[0]],z[sel[0]],r,r,r*1.21,0,0,0,-142))
            rr[[0,-1]]=.022
            speed=np.column_stack([np.zeros(len(rr)),np.zeros(len(rr)),-141.-.81*h[s]])
            parts.append(packet(x[s],y[s],z[s],rr,speed,12))
def foreground(f):
    t=(f-1)/fps;parts=[];drips=[]
    file=branch/f'fluid{f:03d}.npz'
    if file.exists():
        with np.load(file) as a:parts.append(part(a['v'],a['f'],a['vel']))
    elif (branch/f'points{f:03d}.bin').exists() and (branch/f'points{f:03d}.bin').stat().st_size:
        raise FileNotFoundError(file)
    hero(parts,drips,t);wet_chain(parts,drips,t)
    if drips:parts.append(beads(drips,32 if t<7.2 else 14))
    return merge(parts)
def mists(f,variant=0):
    t=(f-1)/fps;pts=[]
    for T,x,y,v,tilt,r,L,d in rain:
        z=(T-t)*v
        if z>732 or z<(-262 if (x+63)**2+y*y>247**2 else 0):continue
        if variant>=2:L*=1.67 if d<.83 else 1.85
        pts.append((x+tilt*z,y,z,r,r,L,tilt,-v*tilt,0,-v))
    return beads(pts,8)
def spray(f,variant=0):
    t=(f-1)/24
    dots=list(spray_data(f))
    if variant>=4:dots.extend(detaching(f))
    # Sub-millimetre crown fragments and the occasional rim scatter. They return to the surface.
    for d in drops:
        if d['k'] or d['r']<2.69:continue
        age=t-d['t']-.018
        if age<0 or age>.21:continue
        for j in range(int(3+d['bounce']*6)):
            a=2.4*j+.56*d['index']
            vel=35+59*(.5+.5*sin(15*j));vz=50+62*(.5+.5*cos(17*j+d['index']*3))
            z=.74+age*(vz-.5*gravity*age)
            if z<0:continue
            r=.165+.267*(.5+.5*sin(4.6*j+3.1*d['index']))
            x=d['x']+(4+vel*age)*cos(a);y=d['y']+(4+vel*age)*sin(a)
            dots.append((x,y,z,r,r,1.35*r,.04*cos(a),vel*cos(a),vel*sin(a),vz-gravity*age))
    return beads(dots,10 if t<7.2 else 8)

# Diffuse rear chains: exact cup pitch and depth of the inherited scene.
def garden(f):
    t=(f-1)/fps;parts=[];points=[]
    for i,(u,Y,w,pitch,top) in enumerate([(.389,2480,.045,.053,.563),(.325,5050,.019,.023,.477)]):
        fac=1+Y/1800
        x0=-105.5+(u-.5)*450*fac
        for j in range(24):
            vv=top-j*pitch
            if vv<-.09:break
            z=210-.055*Y+(.5-vv)*600*fac
            height=pitch*600*fac
            start=7.02+.061*(13-j)+.285*i
            lead=smooth(t,start,start+.54)
            if not lead:continue
            # First a few broken beads slip between the links.
            span=height-(.55*w*450*fac if j>0 else -.001)
            a=t-.083*(13-j)-.26*i
            rate=.12*smooth(a,6.8,8.16)+.28*smooth(a,8.04,10.41)+.60*smooth(a,10.11,12.98)
            rate*=1+.7*swell(t)*smooth(t,13.61,16.0)+.09*sin(a*8.7)+.023*cos(j*.86+a*11.5)
            r=max(.05,rate)**.67
            h=np.linspace(span*lead,0,23);q=h/span
            age=t-.0031*h
            phi=10.31*age+1.57*j
            if rate<.30:
                x=(a*.84+j*.38)%1
                for p in [x,(x+.461)%1]:
                    rr=lead*(2.2+2.4*rate)*(1-.18*i)
                    points.append((x0+.9*sin(phi[-1]),Y-4,z-span*p,rr,rr,rr*1.74,0,0,0,-218))
            size=(2.2+7.58*r)*lead*(1-.3*i)
            R=size*(.96+.16*np.sin(phi)+.14*np.cos(phi*1.55+1.41*q))
            X=x0+(.56+1.13*r)*np.sin(phi)+r*1.42*np.cos(1.63*phi)
            R[[0,-1]]=.11
            speed=np.column_stack([np.zeros_like(q),np.zeros_like(q),-153-93*q])
            if rate>.1:
                parts.append(packet(X,np.full_like(q,Y-3.55),z-h,R,speed,10))
                if rate>.44:
                    xedge=X+(1.03+.39*np.sin(phi*.91+.69))*(1 if j%2 else -1)*R
                    parts.append(packet(xedge,np.full_like(q,Y-6.8),z-h,.41*R,speed,8))
    if points:parts.append(beads(points,8))
    return merge(parts)
pave=[]
pr=random.Random(11597)
for i in range(6591):
    T=pr.uniform(6.85,21.24)
    if pr.random()>shower(T,.85)*.84:continue
    Y=pr.uniform(1557,5650);X=pr.uniform(-727,385)
    if (X+227)**2+(Y-2480)**2<170**2 or (X+403)**2+(Y-5050)**2<140**2:continue
    Z=-244 if X>-393 else -204+43*int((-X-393)/220)
    pave.append((T,X,Y,Z,pr.uniform(6,32),pr.uniform(0,twopi)))
def pavement(f):
    t=(f-1)/fps
    dots=[]
    for T,X,Y,Z,H,a in pave:
        age=t-T
        if age<0 or age>.166:continue
        for i in range(3):
            life=.096+.027*i;u=age/life
            if u>1:continue
            phi=a+2.17*i;h=u*(1-u)*4*H*(1-.24*i)
            r=(1.65+.45*sin(a))*(1-.64*u)
            dots.append((X+cos(phi)*u*H,Y+sin(phi)*u*H,Z+h,r,r,r*(1.26+.74*abs(2*u-1)),.22*cos(phi),cos(phi)*H/life,sin(phi)*H/life,(1-2*u)*4*H*(1-.24*i)/life))
    return beads(dots,6)
def frame_parts(f,variant=0):
    result=dict(Cascade=foreground(f),Streaks=mists(f,variant),Ripples=pond(f),Garden=garden(f),Pavement=pavement(f),
                Overflow=thin_lip(f,variant) if variant>=4 else overflow(f,variant),Spray=spray(f,variant))
    if variant>=2:
        from froth import air
        result["Foam"]=air(f)
    return result
