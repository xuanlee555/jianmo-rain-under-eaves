"""Finish the original AgX RGB frames. The lossless RGB intermediate feeds both the master and the mobile print."""
from pathlib import Path
from functools import lru_cache
import os,sys,time,subprocess as sp
import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.interpolate import PchipInterpolator
from PIL import Image
root=Path(__file__).resolve().parent.parent;os.chdir(root)
H,W,count=1440,1080,504
def ease(s,a,b):
    x=min(1,max(0,(s-a)/(b-a)));return x*x*(3-2*x)
@lru_cache(6)
def window(height,width):
    y,x=np.mgrid[0:height,0:width].astype('f')
    return np.minimum(((x/width-.541)**2*1.61+(y/height-.462)**2*2.32),1.24)**1.45
def plane(x,w,h):
    return np.asarray(Image.fromarray(x).resize((w,h),Image.Resampling.BILINEAR))
def haze(x,amount):
    h,w=x.shape;W=max(1,w//4);H=max(1,h//4)
    return plane(gaussian_filter(plane(x,W,H),max(.38,amount*w/1080*.25)),w,h)
curves_x=[0,.026,.06,.103,.177,.235,.368,.552,.755,.895,1]
curves_y=[
 [0,.026,.06,.103,.177,.235,.368,.552,.755,.895,1],
 [.022,.032,.057,.094,.151,.204,.332,.548,.782,.921,.969],
 [.029,.039,.069,.101,.157,.203,.329,.543,.777,.914,.963],
 [.019,.032,.061,.098,.158,.211,.352,.569,.791,.917,.967],
 [.022,.035,.062,.097,.154,.202,.332,.54,.778,.913,.97],
]
curves=[PchipInterpolator(curves_x,y)(np.linspace(0,1,65536)).astype('f') for y in curves_y]
def grade(src,f,style=4,grain=True):
    if style==0:return src
    t=(f-1)/24
    h,w=src.shape[:2]
    r,g,b=np.moveaxis(src,2,0)
    light=.2126*r+.7152*g+.0722*b
    warm=np.minimum(1,np.maximum(0,(r-b)*2.49))
    bloom=np.maximum(light-.47,0)**2
    hot=warm*np.maximum(0,light-.307)
    silver=haze(bloom,5.7)*.162+haze(bloom,27.7)*.149
    gold=haze(hot,12.7)*.252+haze(hot,56.1)*.69
    storm=ease(t,9.92,15.2)
    base=(1.018,1.007,1.04,1.014)[style-1]
    fall=(.024,.038,.023,.026)[style-1]
    vignette=(.131,.146,.124,.147)[style-1]
    y=light*(base-fall*storm)*(1-vignette*window(h,w))
    printed=curves[style][np.uint16(np.clip(y*65535+.5,0,65535))]
    sat=(.946,.891,.928,.922)[style-1]-(.085,.127,.066,.115)[style-1]*storm+.084*warm
    shadow=np.minimum(1,light*13)*(1-light)
    mid=4*light*(1-light)
    cold=(.97,.389,.77,.677)[style-1]
    shift=(.0,.008,.003,.002)[style-1]
    rgb=np.stack([
        printed+sat*(r-light)-cold*(.0151*mid+.0038*shadow)+silver*.91+gold+shift*shadow,
        printed+sat*(g-light)+cold*(.0034*mid+.00401*shadow)+silver+gold*.515,
        printed+sat*(b-light)+cold*((.0053+.0087*storm)*mid+.0117*shadow)+silver*.997+gold*.23-shift*shadow],-1)
    if grain:
        rng=np.random.default_rng(1357+f*17)
        grains=rng.standard_normal((h,w),dtype='f')
        texture=.63*grains+.586*gaussian_filter(grains,.58)
        sigma=.00189+.00245*mid
        rgb+=(texture*sigma)[:,:,None]
    return np.clip(rgb,0,1)
def proposals(inputs):
    paths=[Path(q) for q in inputs]
    w=329;h=438
    im=Image.new('RGB',(w*len(paths),h*5))
    for i,path in enumerate(paths):
        z=np.asarray(Image.open(path).convert('RGB')).astype('f')/255
        f=int(path.stem)
        for j in range(5):
            p=Image.fromarray(np.rint(grade(z,f,j)*255).astype('uint8'))
            im.paste(p.resize((w,h),Image.Resampling.LANCZOS),(i*w,j*h))
    im.save('preview/色调试印.jpg',quality=97)
def finish_rgb(folder,style):
    # Keep 16-bit values all the way to the Rec.709 conversion. FFV1 here is a local lossless print buffer only.
    src=sp.Popen(['ffmpeg','-nostdin','-v','error','-threads','2','-framerate','24','-start_number','1','-i',
                  str(folder/'%03d.png'),'-pix_fmt','rgb48le','-frames:v',str(count),'-f','rawvideo','pipe:1'],stdout=sp.PIPE)
    sink=sp.Popen(['ffmpeg','-y','-nostdin','-v','error','-f','rawvideo','-pixel_format','rgb48le','-video_size','1080x1440',
                   '-framerate','24','-i','pipe:0','-c:v','ffv1','-level','3','-slices','12','-threads','3','-pix_fmt','gbrp16le',
                   'cache/graded.mkv'],stdin=sp.PIPE)
    tic=time.time()
    try:
        for f in range(1,count+1):
            buf=src.stdout.read(H*W*6);assert len(buf)==H*W*6,(f,len(buf))
            raw=np.frombuffer(buf,'<u2').reshape(H,W,3).astype('f')/65535.
            out=grade(raw,f,style)
            sink.stdin.write(np.rint(out*65535).astype('<u2').tobytes())
            if f%12==0:print(f,'printed',round(time.time()-tic,2),flush=True)
    finally:
        src.stdout.close();sink.stdin.close()
        ret=[src.wait(),sink.wait()]
    assert not any(ret),ret
if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='test':proposals(sys.argv[2:])
    else:finish_rgb(root/'frames',int(sys.argv[1]) if len(sys.argv)>1 else 4)
