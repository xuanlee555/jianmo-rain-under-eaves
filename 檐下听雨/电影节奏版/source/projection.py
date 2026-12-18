import numpy as np
from PIL import Image,ImageDraw
im=Image.new('RGB',(6*320,1060),'#303740')
dr=ImageDraw.Draw(im)
for ix,f in enumerate([67,87,98,112,123,132]):
 x0=ix*320+160
 for z in [157,297,437]:
  for sign in [-1,1]:
   dr.line([(x0+sign*np.sqrt(20.6**2+72*h-.68*h*h)*2,1050-2*(z+h)) for h in range(73)],fill='#b37442',width=4)
 a=np.fromfile('cache/flow%03d.bin'%f,'f').reshape(-1,6)
 for x,y,z,*v in sorted(a,key=lambda p:-p[1]):
  dr.circle((x0+x*2,1050-z*2),3.3,fill=(int(172-y*.84),int(190-y*.65),int(198-y*.58)))
 dr.text((x0,5),str(f))
im.save('preview/solver.jpg',quality=90)
