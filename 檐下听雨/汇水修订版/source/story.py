from pathlib import Path
from PIL import Image,ImageDraw
import sys
name=sys.argv[1]
folder=Path('preview')/name
samples=[int(f.stem) for f in sorted(folder.glob('*.png'))]
im=Image.new('RGB',(210*8,442*((len(samples)+7)//8)),(23,24,25))
for j,num in enumerate(samples):
    img=Image.open(folder/f'{num:03d}.png')
    W,H=img.size
    crop=img.crop((int(W*.433),0,int(W*.98),int(H*.86))).resize((210,442),Image.Resampling.LANCZOS)
    ImageDraw.Draw(crop).text((3,6),f'{(num-1)/24:.2f}',fill='white',stroke_width=1,stroke_fill='black')
    im.paste(crop,(210*(j%8),442*(j//8)))
im.save('preview/'+name+'.jpg',quality=95)
