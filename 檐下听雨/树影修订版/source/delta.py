from pathlib import Path
import numpy as np
from PIL import Image
import sys
for p in sorted(Path('frames').glob('*.png')):
 try:
    new=np.array(Image.open(p),dtype='int16')
    old=np.array(Image.open(Path('../电影节奏版')/p),dtype='int16')
    d=np.max(np.abs(new-old),axis=2)
 except Exception:continue
 print(p.stem,*(str(tuple([round(x.mean(),3),round(x.max().item(),3),int((x>5).sum())])) for x in [d[:520,:670],d[:650,670:],d[650:765],d[765:1100],d[1100:]]))
 if int(p.stem) in (1,63,121,143,151,217,239):
    Image.fromarray(np.minimum(d*4,255).astype('uint8')).resize((405,540)).save('preview/delta'+p.name)
