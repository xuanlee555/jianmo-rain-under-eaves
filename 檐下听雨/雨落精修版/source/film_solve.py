"""Solve thin-film transport from the crest over the stone and release a few free beads."""
import ctypes as c
import os,sys
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter1d,gaussian_filter
from basin import branch,poolfile,data,angles,profile_at,detail,gravity,pi,frames,fps,root,case,ramp,notches
def main():
    d=data();M=int(d['M']);a=angles(M)
    col=np.where((a>-.99)&(a<.853))[0];theta=a[col][None,:]
    start=321;ds=1.12;dx=266*2*pi/M
    s=np.arange(13.,102.,ds)[:,None]
    R,Z=profile_at(theta,s)
    wave=detail(theta,.15*s)
    tang=gaussian_filter(R,.97,mode='nearest')
    geo=gaussian_filter(Z,.97,mode='nearest')
    slope=ramp(s,18,32)
    L=(1-slope)*geo+slope*tang
    V=56.+.715*np.sqrt(np.maximum(0,2*gravity*(geo[0:1]-geo+1.33)))
    V*=np.clip(1+.095*wave,.726,1.29)
    X=-56.*np.gradient(L,axis=1)/dx+8.3*np.sin(74*theta+.096*s)+5.1*np.cos(49*theta-.08*s)
    X=np.clip(X,-43,43)
    fields=np.ascontiguousarray(np.stack([V,X,wave],-1),'f')
    head=d['head'][start-1:,col]
    supply=67.*np.maximum(0,head+.015)**1.37
    # A time-varying leading edge, coupled to the local incoming head.
    t=np.arange(start-1,frames)[:,None]/fps
    supply*=np.maximum(.29,1+.19*np.sin(theta*111+21*t+1.7*np.sin(theta*12+6.1*t))+.15*np.cos(theta*68-17.2*t)+.12*np.sin(theta*247+29.8*t))
    supply=np.ascontiguousarray(supply,'f')
    H,W=R.shape
    result=np.zeros((len(head),H,W,2),'f')
    fun=c.CDLL(str(root/'cache'/'film.dylib')).transport
    fun.argtypes=[c.c_void_p]*3+[c.c_int]*4+[c.c_float]*2
    fun.restype=None
    fun(fields.ctypes.data,supply.ctypes.data,result.ctypes.data,H,W,len(head),22,ds,dx)
    assert np.all(np.isfinite(result)) and np.min(result)>=-1.e-6
    rng=np.random.default_rng(61807)
    drops=[]
    # Release droplets where the downslope film reaches the crest of an actual asperity.
    bank=np.zeros(len(notches))
    for f in range(len(head)):
        for j,(phi,sig,_) in enumerate(notches):
            if abs(phi)>.82:continue
            near=np.where(abs(theta[0]-phi)<sig*1.44)[0]
            row=round((35.1+2.39*np.cos(2.7*j)-13)/ds)
            flux=V[row,near]*result[f,row,near,0]
            bank[j]+=flux.sum()*dx/24*.143
            if np.max(flux)<16 or bank[j]<22:continue
            # Most of the film stays on stone. A passing ridge can shed a small secondary drop.
            if rng.random()<.41:continue
            center=rng.choice(near,p=flux/flux.sum())
            thick=result[f,row,center,0]
            if thick<.17:continue
            r=np.clip(.65+.59*thick+rng.uniform(-.24,.41),.68,1.99)
            bank[j]=max(0,bank[j]-max(19.,4*pi/3*r**3))
            angle=theta[0,center]
            A=R[row,center]+.45+thick*.76
            B=Z[row,center]-.3
            vx=rng.uniform(6.6,31.4)
            vy=X[row,center]*.57
            vz=V[row,center]*rng.uniform(.62,1.21)
            drops.append(((start-1+f)/fps+rng.uniform(-.016,.016),angle,A,B,vx,vy,vz,r,j))
    print('FILM',case,'mm',np.round(np.percentile(result[...,0],[0,90,98,99,99.9,100]),3),'free beads',len(drops))
    q=np.clip(result[...,0]*1024,0,65535).astype('uint16')
    m=(np.clip(result[...,1],0,1)*255).astype('uint8')
    np.savez_compressed(branch/'film.npz',s=s.ravel().astype('f'),columns=col,start=start,depth=q,damp=m,drops=np.array(drops))
    visible=(q*.0009765625>.098)
    active=np.column_stack([np.arange(start,505),t,visible[:,4].sum(1)*dx,visible[:,19].sum(1)*dx,visible[:,34].sum(1)*dx,visible[:,57].sum(1)*dx])
    np.savetxt(branch/'film.csv',active,delimiter=',',fmt='%.5f',header='frame,time,crest_mm,lip_mm,front_mm,wall_mm',comments='')
    print(active[::12].round(2))
    # An optical wetting field outlasts the passing crest. Row order matches the parametrized stone.
    from PIL import Image
    target=branch/'wet';target.mkdir(exist_ok=True)
    retained=np.zeros((H,W))
    for j in range(1,start):Image.new('L',(W,H),color=0).save(target/f'trace_{j:03d}.png')
    for i in range(len(result)):
        trace=np.clip(.18*result[i,:,:,0]+.81*result[i,:,:,1],0,1)
        retained=np.maximum(retained*.976,gaussian_filter(trace,(2.21,1.81)))
        Image.fromarray(np.rint(retained[::-1,:]*255).astype('uint8')).save(target/f'trace_{i+start:03d}.png')
if __name__=='__main__':main()
