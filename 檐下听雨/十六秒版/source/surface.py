import numpy as np
from skimage.measure import marching_cubes
from water import lip,rim
import ctypes as c,sys
sp=c.CDLL('cache/splat.dylib').splat
sp.argtypes=[c.c_void_p,c.c_int,c.c_int,c.c_int,c.c_void_p,c.c_int,c.c_float]
sp.restype=None
for f in range(1,253):
 vel=np.fromfile('cache/flow%03d.bin'%f,'f').reshape(-1,6); a=vel[:,:3]
 if len(a)<1:continue
 pitch=1.22
 start=np.floor(a.min(0)/pitch)-9
 size=(np.ceil(a.max(0)/pitch)-start+10).astype(int)
 vol=np.zeros(size,'f')
 points=np.require(np.hstack([a/pitch-start,vel[:,3:]]),dtype='f',requirements=['C'])
 sp(vol.ctypes.data,*size,points.ctypes.data,len(points),6.05/pitch)
 # field convention XYZ, make triangulated skin outward
 v,tri,n,_=marching_cubes(vol,.65,gradient_direction='ascent',method='lorensen')
 v=(v+start)*pitch
 err=np.mean(np.sum(n[tri[:,0]]*np.cross(v[tri[:,1]]-v[tri[:,0]],v[tri[:,2]]-v[tri[:,0]]),axis=1))
 if err<0:tri=tri[:,::-1]
 # fractional mm capillary texture advected down the free surface
 x,y,z=v.T
 T=(f-1)/24
 p=((z-157)%140)
 amp=.17+.97*np.clip((p-77)/22,0,1)+.87*np.clip((144-z)/38,0,1)
 q=z+T*399
 transit=(540-np.clip(z,0,540))*.00144
 jet=np.clip((T-4.59-transit)/.99,0,1)*np.maximum(np.clip((p-81)/31,0,1),np.clip((147-z)/34,0,1))*np.clip((42-np.hypot(x,y))/15,0,1)
 v+=n*(jet*(1.13+.71*np.sin(x*.11+y*.15+q*.25+np.sin(.14*x+T*5))+.47*np.cos(x*.38-y*.23-q*.32)))[:,None]

 v+=n*(amp*(.39*np.sin(.31*x+.21*y+q*.33+np.cos(y*.43))+.34*np.sin(.37*y-.19*x+q*.24)+.29*np.sin(.55*x-.25*y-q*.22)))[:,None]
 # Subtle deflection in the free lower jet during the wind gusts, held
 # fixed at the outlet. It is advected at its own downward speed.
 elapsed=np.clip((145-z)/145,0,1)
 gate=np.clip((T-5.34)/1.13,0,1)*np.clip((53-np.hypot(x,y))/25,0,1)
 gtime=T-.216*elapsed
 v[:,0]+=gate*elapsed*(3.42*np.sin(6.1*gtime)+2.11*np.cos(10.15*gtime)-4.3*np.exp(-((gtime-7.55)/.39)**2))
 v[:,1]+=gate*elapsed*(2.18*np.cos(5.41*gtime))
 # Match the high-frequency fluted shell of the final copper after reconstructing the field.
 # Displace the liquid skin only where the proxy and petal radii diverge.
 x,y,z=v.T;theta=np.arctan2(x,-y);r=np.hypot(x,y)
 for k in range(3):
    h=z-(157+140*k)
    H=np.clip(h,0,80)
    R0=np.sqrt(20.6**2+72*H-.68*H*H)
    R1=rim(H,theta,k)
    inset=np.clip((r-R0+14)/11,0,1)*np.clip((R0+12-r)/9,0,1)
    inset*=np.clip((h+1.3)/3,0,1)*np.clip((lip(theta,k)-h+4)/6,0,1)
    adjusted=(R1-R0)*inset
    fac=1+adjusted/np.maximum(1,r)
    x*=fac;y*=fac
 np.savez('cache/fluid%03d'%f,v=v.astype('f'),f=tri.astype('i'))
 print(f,len(a),len(v),err,flush=True)
