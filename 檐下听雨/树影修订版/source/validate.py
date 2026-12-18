from PIL import Image
from pathlib import Path
import numpy as np
import sys
f=int(sys.argv[1]);file=Path(sys.argv[2]);old=Path('../电影节奏版/frames')/file.name
a=np.asarray(Image.open(file)).astype('i');b=np.asarray(Image.open(old)).astype('i')
assert a.shape==(720,1080,3),a.shape
black=np.mean(a.max(2)<3)
seam=np.abs(a[580:675]-b[580:675])
assert black<.028,(f,black)
assert seam.mean()<2.25 and np.quantile(seam,.99)<11,(f,seam.mean(),np.quantile(seam,.99))
print('checked',f,'dark',round(black,5),'transition delta',round(seam.mean(),4),'p99',np.quantile(seam,.99),flush=True)
