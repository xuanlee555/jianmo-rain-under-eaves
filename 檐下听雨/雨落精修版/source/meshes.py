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
@lru_cache(64)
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

# All geometry routines use millimetres and mm/s of display time until the cache export.
def ramp(x,a,b):
    u=np.clip((x-a)/(b-a),0,1)
    return u*u*(3-2*u)
def part(v,f,speed=(0,0,0)):
    v=np.ascontiguousarray(v,'f').reshape(-1,3)
    return v,np.asarray(f,'i').reshape(-1,3),np.broadcast_to(np.asarray(speed,'f'),v.shape)
def merge(parts):
    if not parts:return part(*balls([],6))
    if len(parts)==1:return parts[0]
    v,f=join([(a,b) for a,b,_ in parts]);return v,f,np.vstack([q for _,_,q in parts]).astype('f')
def beads(samples,n=10):
    if not len(samples):return part(*balls([],6))
    a=np.asarray(samples,'f')
    v,f=balls(a[:,:7].tolist(),n)
    return part(v,f,np.repeat(a[:,7:10],len(v)//len(samples),axis=0))
def swept(x,y,z,r,speed,n=12):
    return part(*cylinder(x,y,z,r,n),np.repeat(speed,n,axis=0))
def packet(x,y,z,r,speed,n=12):
    # smooth cap to both ends of a run, with no open rings
    v,f=cylinder(x,y,z,r,n)
    L=len(v);a=np.arange(n);b=(a+1)%n
    f=np.vstack([f,np.stack([a,0*a+L,b],1),np.stack([a+L-n,b+L-n,0*a+L+1],1)])
    return part(np.vstack([v,[x[0],y[0],z[0]],[x[-1],y[-1],z[-1]]]),f,np.vstack([np.repeat(speed,n,axis=0),speed[0],speed[-1]]))
