from PIL import Image
import os,sys,json,numpy as np
from pathlib import Path
base=Path(os.getenv('AUDIT','frames'))
bad=[]
for p in sorted(base.glob('[0-9][0-9][0-9].png')):
 try:
    im=Image.open(p)
    a=np.asarray(im.resize((270,360),Image.Resampling.BILINEAR),dtype='f')
    b=np.max(a,axis=2)
    z=np.mean(b<2)
    center=b[178:200,172:208].mean()
    if z>.005:bad.append(int(p.stem))
    if int(p.stem)%10==0 or z>.005: print(p.stem,round(z.item(),4),round(center.item(),2))
 except Exception: pass
print('BAD',len(bad),bad)
