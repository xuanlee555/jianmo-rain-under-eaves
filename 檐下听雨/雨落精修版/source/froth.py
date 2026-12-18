"""Entrained air and capillary spray. One short-lived bubble cloud per sampled packet of incoming water."""
from basin import branch,data,frames,fps,pace,gravity,ramp,height,beads,pi,root
from functools import lru_cache
import numpy as np
@lru_cache(1)
def clouds():
    h=np.load(branch/'projectedHits.npy')
    d=data();rng=np.random.default_rng(84127)
    sep=np.loadtxt(branch/'settings.txt')[0]
    # Keep the number proportional to flux, not to simulation resolution.
    A=h[rng.random(len(h))<float(sep**3)/485]
    t,x,y,vz,dx,dy,idx=A.T
    reach=np.hypot(x,y)
    angle=np.arctan2(y,x)+rng.uniform(-1.23,1.23,len(t))
    t=t+rng.uniform(.009,.035,len(t))
    speed=rng.uniform(16.,96.,len(t))*np.clip(vz/2110,.4,1.21)
    rr=rng.uniform(3.8,13.1,len(t))
    X=x+rr*np.cos(angle);Y=y+rr*np.sin(angle)
    VX=speed*np.cos(angle)+dx*.047;VY=speed*np.sin(angle)+dy*.047
    R=.25+1.12*rng.uniform(.09,1,len(t))**2.48
    life=rng.uniform(.061,.31,len(t))*(1+.39*(R>.88))
    use=(np.hypot(X+63,Y)+np.hypot(VX,VY)*life<236)&(reach<144)
    return np.column_stack([t,X,Y,VX,VY,R,life,angle])[use]
def under_surface(f,x,y):
    d=data();v=d['coords'];step=v[1,0]-v[0,0]
    # The disk interior is a masked regular grid. Store the reverse index for bilinear reconstruction.
    if 'reverse' not in d:
        side=int(np.ceil(484/step))
        n=len(v)-int(d['M'])
        px,py=np.rint((v[:n].T+np.array([[305],[242]]))/step).astype('i')
        reverse=np.zeros((side+1,side+1),'i')
        reverse[py,px]=np.arange(n,dtype='i')
        d['reverse']=reverse
    idx=d['reverse']
    xx=(x+305)/step;yy=(y+242)/step
    i=xx.astype('i');j=yy.astype('i')
    a=xx-i;b=yy-j
    h=height(f)
    return ((1-a)*(1-b)*h[idx[j,i]]+a*(1-b)*h[idx[j,i+1]]+
                (1-a)*b*h[idx[j+1,i]]+a*b*h[idx[j+1,i+1]])
def air(f):
    if f<235:return beads([],8)
    now=(f-1)/24;A=clouds()
    sel=(A[:,0]<=now)&(now<A[:,0]+A[:,6])
    if not sel.any():return beads([],8)
    t,X,Y,VX,VY,R,life,a=A[sel].T
    d=now-t;wet=d/life
    x=X+VX*(d-.82*d*d);y=Y+VY*(d-.82*d*d)
    x+=.58*np.sin(23*d+a);y+=.61*np.cos(28*d+a)
    rad=R*(.52+.48*ramp(wet,0,.14))*np.sqrt(np.clip((1-wet)*3,0,1))
    h=under_surface(f,x,y)
    z=h-.117*rad
    v=np.column_stack([x,y,z,rad,rad,rad*.75,.053*np.cos(a),VX*(1-1.64*d),VY*(1-1.64*d),np.zeros_like(z)])
    # A few crumbs of foam cling together and split immediately in the return flow.
    sel=(R>.71)&(wet<.65)
    if sel.any():
        p=v[sel].copy()
        p[:,0]+=rad[sel]*np.cos(1.22+a[sel])*1.46
        p[:,1]+=rad[sel]*np.sin(1.22+a[sel])*1.46
        p[:,2]=under_surface(f,p[:,0],p[:,1])
        p[:,3:6]*=.52
        v=np.vstack([v,p])
    return beads(v,8)
