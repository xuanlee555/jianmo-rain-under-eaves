"""Narrow-band free surface reconstruction. Positions mm, velocity per display second.
The velocity field is sampled at the isosurface so Cycles can blur changing topology.
"""
from pathlib import Path
import os,sys,time,ctypes as c
import numpy as np
from scipy.spatial import cKDTree
from skimage.measure import marching_cubes
from meshes import beads,merge,part,ramp,lip,rim
from concurrent.futures import ProcessPoolExecutor
root=Path(__file__).resolve().parent.parent
os.chdir(root)
lib=c.CDLL(str(root/'cache'/'splat.dylib'))
sp=lib.splat
sp.argtypes=[c.c_void_p,c.c_int,c.c_int,c.c_int,c.c_void_p,c.c_int,c.c_float]
sp.restype=None
sm=lib.smoothMesh
sm.argtypes=[c.c_void_p,c.c_int,c.c_void_p,c.c_int,c.c_int]
sm.restype=None

def frame(args):
    case,f,pitch,rough,support=args
    t0=time.time();folder=root/'cache'/case
    sep,sub,pace,gain,*bore=np.loadtxt(folder/'settings.txt')
    weight=0.
    if (folder/'run.txt').exists():
        q=(folder/'run.txt').read_text().split()
        if len(q)>=16:weight=float(q[14])
    a=np.fromfile(folder/f'points{f:03d}.bin','f').reshape(-1,6)
    # Outlying individual spray can cover a very large domain. Split clusters before meshing.
    if not len(a):return (f,0,0,0)
    t=(f-1)/24
    r=np.hypot(a[:,0],a[:,1])
    R=max(78,min(122,float(np.percentile(r,99.94))+6)) if len(a)>150 else 81
    parts=[]
    mask=(r>R)
    if mask.any():
        b=a[mask]
        sc=sep*.57
        # Sub-grid satellites leave on the same trajectories as the free surface.
        rs=np.full(len(b),sc)
        parts.append(beads(np.column_stack([b[:,:3],rs,rs,1.23*rs,np.zeros(len(b)),b[:,3:]*pace]),8))
        a=a[~mask]
    if len(a)>0:
        xyz=a[:,:3]
        origin=np.floor(xyz.min(0)/pitch)-int(np.ceil(2.5*sep/pitch)+2)
        size=(np.ceil(xyz.max(0)/pitch)-origin+int(np.ceil(2.5*sep/pitch)+3)).astype(int)
        field=np.zeros(size,'f')
        pts=np.require(np.column_stack([xyz/pitch-origin,a[:,3:]]),dtype='f',requirements='C')
        sp(field.ctypes.data,*size,pts.ctypes.data,len(pts),support*sep/pitch)
        threshold=.555
        if field.max()>threshold:
            v,tri,n,_=marching_cubes(field,threshold,gradient_direction='ascent',method='lorensen')
            del field
            v=np.ascontiguousarray((v+origin)*pitch,'f')
            tri=np.ascontiguousarray(tri,'i')
            test=tri[::7]
            err=np.mean(np.sum(n[test[:,0]]*np.cross(v[test[:,1]]-v[test[:,0]],v[test[:,2]]-v[test[:,0]]),axis=1))
            if err<0:tri=np.ascontiguousarray(tri[:,::-1])
            sm(v.ctypes.data,len(v),tri.ctypes.data,len(tri),4)
            # Four closest projected velocities. The weighting approaches zero at the kernel support.
            dist,ix=cKDTree(xyz).query(v,k=min(len(xyz),4))
            if len(xyz)==1:
                vel=np.broadcast_to(a[0,3:],v.shape).copy()
            else:
                wt=np.square(np.maximum(0,1-dist/(sep*2.23)))
                vel=(np.einsum('ij,ijk->ik',wt,a[ix,3:])/np.maximum(wt.sum(1,keepdims=True),1e-8)).astype('f')
            # Small waves convect with the throat flow. No static bump on free-falling beads.
            x,y,z=v.T
            radius=np.hypot(x,y);theta=np.arctan2(x,-y)
            free=ramp(-vel[:,2],220,1380)
            distance=np.maximum(0,157-z)
            q=z+t*455-0.39*distance
            zz=(z-157)%140
            wet=(.38+.62*free)*ramp(t,10.6,12.8)
            # Adjust detail in the film: its thin contact edge must stay seated on copper.
            shell=np.zeros(len(v),'f')
            for k in range(3):
                h=z-(157+140*k)
                sub=(h>0)&(h<81)&(radius>18)
                if sub.any():
                    h0=h[sub];r=radius[sub];a0=theta[sub]
                    R=rim(h0,a0,k)
                    phase=a0-[-.765,.822,2.1][k]
                    dz=(-1.72*np.cos(phase)-1.28*np.cos(2*phase+.39)+.87*np.sin(5*a0+2.13*k))*weight
                    shell[sub]=ramp(h0,2,15)*ramp(h0-lip(a0,k)-dz,4,-2)*ramp(r-R,1,4)
            amp=rough*wet*(1-.43*shell)
            value=(.55*np.sin(.28*x+.19*y+.32*q+.64*np.sin(.17*y+.21*q))
                  +.31*np.cos(.35*y-.28*x+.23*q+np.sin(.22*x+4.5*t))
                  +.25*np.sin(.53*x-.25*y-.26*q)+.19*np.cos(.52*y+.24*x+.48*q))
            v+=n*(amp*value)[:,None]
            parts.append(part(v,tri,vel*pace))
    v,fcs,vel=merge(parts)
    assert np.isfinite(v).all() and np.isfinite(vel).all()
    np.savez(folder/f'fluid{f:03d}.npz',v=v,f=fcs,vel=vel)
    return (f,len(v),len(fcs),round(time.time()-t0,3))

def run():
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument('case')
    p.add_argument('frames',nargs='?',default='217:505')
    p.add_argument('--pitch',type=float,default=.84)
    p.add_argument('--rough',type=float,default=.25)
    p.add_argument('--support',type=float,default=1.55)
    p.add_argument('--workers',type=int,default=3)
    p.add_argument('--skip',action='store_true')
    a=p.parse_args()
    F=list(range(*map(int,a.frames.split(':')))) if ':' in a.frames else list(map(int,a.frames.split(',')))
    if a.skip:F=[f for f in F if not (root/'cache'/a.case/f'fluid{f:03}.npz').exists()]
    with ProcessPoolExecutor(max_workers=a.workers) as ex:
        for z in ex.map(frame,[(a.case,f,a.pitch,a.rough,a.support) for f in F]):print(*z,flush=True)
if __name__=='__main__':run()
