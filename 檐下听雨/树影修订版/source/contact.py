from pathlib import Path
from PIL import Image
import numpy as np
files=sorted(Path('preview/firm').glob('*.png'))
for label,frames in [('during',[121,131,141,147,155,163]),('heavy',[193,203,209,217,231,249])]:
 if len(files)==0 or int(files[-1].stem)<max(frames):continue
 out=Image.new('RGB',(352*4,256*3))
 dif=[]
 for k,f in enumerate(frames):
    pair=[Image.open('preview/%s/%03d.png'%(kind,f)) for kind in ['light','firm']]
    for j,im in enumerate(pair):out.paste(im,(352*(2*(k%2)+j),256*(k//2)))
    dif.append(np.mean(np.abs(np.asarray(pair[0],float)-np.asarray(pair[1],float))[:201,:178,:]))
 out.save('preview/'+label+'.png');print(dif)
