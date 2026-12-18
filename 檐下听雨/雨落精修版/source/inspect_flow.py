"""Projection of the simulated control points. Interior is colored by depth, exterior wetting in amber."""
from pathlib import Path
import numpy as np,sys,os
from PIL import Image,ImageDraw
root=Path(__file__).resolve().parent.parent;os.chdir(root)
from math import sin,cos,pi
def rim(h,a,k):
    q=np.cos(6*(a-[-.23,.29,-.08][k]))
    return np.sqrt(20.6**2+72*h-.68*h*h)+np.minimum(1,h*.03)*(1.63*q-1.37*((1-q)/2)**8+1.1*np.sin(a*3+1.1*k)+.32*np.sin(11*a+.09*h+k))+np.maximum(h-64,0)*.28
def inspect(path,frames,fac=1.29):
    folder=Path('cache')/path
    sep,sub,pace,gain,*bore=np.loadtxt(folder/'settings.txt')
    width=192;height=562
    projection=Image.new('RGB',(len(frames)*width*3,height*3),(15,18,23))
    draw=ImageDraw.Draw(projection)
    for i,f in enumerate(frames):
        v=np.fromfile(folder/f'points{f:03}.bin','f').reshape(-1,6)
        v=v[np.argsort(-v[:,1])]
        x,y,z=v[:,:3].T
        outside=np.zeros(len(x),bool)
        for k in range(3):
            h=z-157-140*k
            outside|=(h>=0)&(h<=70)&(np.hypot(x,y)>rim(np.clip(h,0,78),np.arctan2(x,-y),k))
        rgb=np.clip(((55-y[:,None])*.008*np.array([180,192,173])+[12,49,82]),0,255).astype('uint8')
        rgb[outside]=np.array([236,156,59])
        for (px,py,pz),c in zip(v[:,:3],rgb):
            if abs(px)>95:continue
            a,b=(px+i*width+width/2)*3,(height-3-pz)*3
            r=sep*1.5
            draw.ellipse((a-r,b-r,a+r,b+r),fill=tuple(c))
        for k in range(3):
            for sign in [-1,1]:
                a=(np.pi/2)*sign
                points=[((i*width+width/2+sign*rim(h,a,k))*3,(height-3-(157+140*k)-h)*3) for h in range(66)]
                draw.line(points,(238,226,201),4)
    projection=projection.resize((int(width*fac)*len(frames),int(height*fac)),Image.Resampling.LANCZOS)
    draw=ImageDraw.Draw(projection)
    for i,f in enumerate(frames):draw.text((8+i*int(width*fac),6),f'{f:03}  {(f-1)/24:.2f}s',fill='white')
    projection.save(root/'preview'/(path+'_profile.jpg'),quality=96)
    ledger=np.genfromtxt(folder/'ledger.csv',names=True,delimiter=',')
    print('f   time  upper    mid    low    ext_u  ext_m  ext_l | sustained input mL/s, total into basin mL')
    for j in range(96,len(ledger),12):
        r=ledger[j];print('%d %5.2f '%(r['frame'],r['second']),' '.join('%6.1f'%(r[q]*sep**3/1000) for q in ('upper_n','mid_n','low_n','upper_outer','mid_outer','low_outer')),'|',round((ledger[j]['landed_n']-ledger[j-12]['landed_n'])*sep**3/1000*2/pace),round(ledger[j]['landed_n']*sep**3/1000))
if __name__=='__main__':inspect(sys.argv[1],[int(a) for a in sys.argv[2:]] or [313,353,388,425,462,501])
