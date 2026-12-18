"""Project each joint in its own camera and subtract that same camera's rest pose."""
import json,csv,numpy as np
from pathlib import Path
from scipy.ndimage import gaussian_filter1d
from PIL import Image
from canopy import project,cam,norm
root=Path(__file__).resolve().parent.parent
data=np.load(root/'cache/wind/poses0.npz')
j=data['joints']; q=data['tips']
b=np.load(root/'cache/rest0.npz')
twigs=b['points'][:,:,:3]
tips=b['leaves'].reshape(-1,4,3)[:,2,:]
out=[]
xx=np.arange(162,199)
def measure(stem,frame,axis):
    # Median profile perpendicular to the branch, referenced to x=180.
    cx=np.interp(xx,axis[:,0],axis[:,1])
    central=np.interp(180,axis[:,0],axis[:,1])
    pts=np.rint(cx[None,:]+np.arange(-29,30)[:,None]).astype(int)
    crop=np.array(Image.open(stem/f'{frame:03}.png').crop((162,185,199,411)),float)
    pts=np.clip(pts-185,0,225)
    luma=crop.mean(axis=2)[pts,xx[None,:]-162]
    p=gaussian_filter1d(np.median(luma,1),5)
    k=np.argmin(p[16:43])+16
    return central+k-29+.5*(p[k-1]-p[k+1])/max(.0001,p[k-1]-2*p[k]+p[k+1])
def y180(a):return np.interp(180,a[:,0],a[:,1])
anchor=cam[0,1]
for idx,x in enumerate(cam):
    c,old=x[0],x[1]
    neutral=project(twigs[210],c@anchor)
    former=project(twigs[210],c@old)
    now=project(j[idx,210],c@anchor)
    if idx<120:continue
    off=y180(neutral)
    out.append([idx+1,idx/24,off,y180(former),y180(now),y180(former)-off,y180(now)-off,
      measure(root.parent/'电影节奏版'/'frames',idx+1,former),measure(root/'frames',idx+1,now)])
x=np.array(out)
with open(root/'check/斜枝测量.csv','w') as f:
    w=csv.writer(f);w.writerow(['frame','s','neutral_y','old_projected_y','new_projected_y','old_sway_excl_camera','new_sway_excl_camera','old_profile_y','new_profile_y']);w.writerows(out)
for lo,hi in [(5,7),(8,11)]:
   v=x[(x[:,1]>=lo)&(x[:,1]<hi)]
   print(lo,hi,'old corrected span',np.ptp(v[:,5]),'new',np.ptp(v[:,6]),'old image range',v[:,7].min(),v[:,7].max(),'new',v[:,8].min(),v[:,8].max())
   print('sample',v[::7].round(3))
