from PIL import Image, ImageDraw
from pathlib import Path
import sys
files=sorted(Path('preview/motion').glob('*.png'))
for start in [0,24]:
 im=Image.new('RGB',(8*134,360*3))
 for i,file in enumerate(files[start:start+24]):
  img=Image.open(file).crop((133,0,267,360))
  ImageDraw.Draw(img).text((2,4),file.stem,fill='white')
  im.paste(img,(i%8*134,i//8*360))
 im.save(f'preview/grid{start}.jpg',quality=92)
