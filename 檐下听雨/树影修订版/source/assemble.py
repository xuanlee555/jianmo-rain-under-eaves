"""Join the new Cycles camera region to the unaffected original raw frames.
Integer-aligned cuts only. No displacement of pixels, no motion estimation and no image warp.
The new tree movements come solely from six animated 3D meshes."""
from pathlib import Path
import numpy as np,sys,csv,os
from PIL import Image
root=Path(__file__).resolve().parent.parent
os.chdir(root)
records=[]
for f in range(1,265):
    path=f'{f:03}.png'
    a=np.array(Image.open('cache/top/'+path))
    old=np.array(Image.open(Path('../电影节奏版/frames')/path))
    assert old.shape==(1440,1080,3) and a.shape==(720,1080,3)
    assert np.mean(a.max(2)<3)<.028
    diff=a.astype('int16')-old[:720].astype('int16')
    # The first locked shot has no exposed canopy. Start the render region at
    # the top edge as the camera clears the eaves. At dolly end the band is
    # below the silhouette, behind the courtyard walls.
    t=(f-1)/24
    p=np.clip((t-1.25)/3.94,0,1)
    p=p*p*p*(10+p*(-15+6*p))
    left=149+447*p
    right=183+233*p
    X=np.clip((np.arange(1080)-535)/156,0,1);X=X*X*(3-2*X)
    edge=left*(1-X)+right*X
    alpha=np.clip((edge[None,:]+72-np.arange(720)[:,None])/72,0,1)
    alpha*=alpha*(3-2*alpha)
    a3=alpha[:,:,None]
    new=old.copy()
    new[:720]=np.rint(old[:720]+diff*a3).astype('uint8')
    assert np.array_equal(new[668:],old[668:])
    blend=np.abs(diff[(alpha>0)&(alpha<1)])
    # Compare the native spatial gradients at the join with the same pixels
    # in the original image. The transition is always well inside the crop.
    delta=new[:720].astype('i')-old[:720].astype('i')
    seam=np.abs(np.diff(delta,axis=0))[(alpha[1:]>.01)&(alpha[1:]<.99)]
    records.append((f,float(blend.mean()),float(np.quantile(blend,.99)),float(seam.mean()),float(np.quantile(seam,.99)),int(np.max(seam))))
    Image.fromarray(new).save(root/'frames'/path,compress_level=2)
with open(root/'check'/'region.csv','w') as out:
    w=csv.writer(out);w.writerow(['frame','delta_mean','delta_p99','vertical_gradient_change_mean','vertical_gradient_change_p99','max_change']);w.writerows(records)
a=np.array(records)
print('Region mean',np.mean(a,0),'max',np.max(a,0),'max delta at',a[np.argmax(a[:,1])])
