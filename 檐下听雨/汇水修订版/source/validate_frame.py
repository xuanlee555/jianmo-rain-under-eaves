"""Fail closed on incomplete frames, severe shading loss, or incorrect film dimensions."""
from pathlib import Path
from PIL import Image
import numpy as np
import sys
def statistics(path):
    frame=int(path.stem)
    with Image.open(path) as im:
        assert im.size==(1080,1440),im.size
        im.load()
        a=np.asarray(im)
    dark=np.mean(np.max(a[::3,::3],axis=2)<3)
    b=a[360:470,670:910,:]
    silhouette=np.mean(np.max(b,axis=2)<3)
    if dark>.012 or (frame>102 and silhouette>.25):raise ValueError(('silhouette',dark,silhouette))
    return frame,dark,silhouette
if __name__=='__main__':
 for x in sys.argv[1:]:
    f,black,flower=statistics(Path(x))
    print('OK FRAME',f,round(black,5),round(flower,5),flush=True)
