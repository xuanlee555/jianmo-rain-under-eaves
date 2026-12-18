"""The print stage. No camera framing or retiming; inputs are the actual Cycles renders.
Image data are 8-bit AgX PNG. Work in float for glow and grading. Pass RGB48 to ffmpeg.
"""
import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.interpolate import PchipInterpolator
import os,subprocess as sp,sys,time
from pathlib import Path
from PIL import Image
root=Path(__file__).resolve().parent.parent
H=1440;W=1080
def ease(s,a,b):
 x=max(0,min(1,(s-a)/(b-a)));return x*x*(3-2*x)
Y,X=np.mgrid[0:H,0:W].astype(np.float32)
field=(np.square(X/W-.544)*1.75+np.square(Y/H-.475)*2.44)
field=np.minimum(field,1.3)
vig=field**1.42
def decode(f):
 raw=np.asarray(Image.open(root/'frames'/f'{f:03d}.png').convert('RGB'))
 assert raw.shape==(H,W,3)
 return raw
def resize(x,w,h):
 return np.asarray(Image.fromarray(x).resize((w,h),Image.Resampling.BILINEAR))
def smoothhalf(x,sigma):
 return resize(gaussian_filter(resize(x,W//4,H//4),sigma/4),W,H)
def glow(x,lum,warm):
 # Shallow diffusion around wet highlights, softer halation around the lantern.
 white=np.square(np.maximum(0,lum-.506))
 hot=warm*np.maximum(0,lum-.356)
 whitebase=smoothhalf(white,5.4)*.195+smoothhalf(white,33.6)*.202
 amber=smoothhalf(hot,11.2)*.295+smoothhalf(hot,57.1)*.693
 return whitebase,amber
ix=np.linspace(0,1,65536)
curves_x=[0,.032,.072,.116,.221,.365,.55,.79,.933,1]
curves_y=[
 [0,.032,.072,.116,.221,.365,.55,.79,.933,1],
 [.022,.037,.069,.108,.199,.351,.562,.819,.94,.972],
 [.020,.032,.061,.098,.18,.317,.527,.81,.944,.975],
 [.025,.038,.067,.105,.194,.341,.557,.821,.948,.973],
]
curves=[PchipInterpolator(curves_x,yp)(ix).astype('f') for yp in curves_y]
def grade(rgb,f,style=3,withgrain=True):
 t=(f-1)/24.
 if not style:return rgb.astype('f')/255.
 c=rgb.transpose(2,0,1).astype('f')/255.
 r,g,b=c
 l=.2126*r+.7152*g+.0722*b
 orange=np.clip((r-b)*2.72,0,1.0)
 white,amber=glow(c,l,orange)
 storm=ease(t,5.26,8.8)
 # Screen illumination and density are driven by the passing weather.
 vigamp=(.111,.166,.136)[style-1]
 expo=1.03-(.019,.036,.031)[style-1]*storm
 lprint=l*expo*(1-vigamp*vig)
 y=curves[style][np.int32(np.clip(lprint*65535.0,0,65535))]
 weight=np.minimum(1,l*13)
 shadow=weight*(1-l)
 middle=4*l*(1-l)
 strength=(.70,1.14,.865)[style-1]
 sat=((.985,.922,.951)[style-1]-.086*storm+.08*orange)
 silver=white*strength
 halation=amber*strength
 # The mix of green and blue is strongest in window reflections.
 finish=np.stack([
   y+sat*(r-l)-strength*(.013*middle+.0036*shadow)+silver*.91+halation,
   y+sat*(g-l)+strength*(.0041*middle+.0048*shadow)+silver+halation*.52,
   y+sat*(b-l)+strength*((.0044+.009*storm)*middle+.0112*shadow)+silver*1.02+halation*.204],axis=-1)
 if withgrain:
    rng=np.random.default_rng(39174+f)
    grain=rng.standard_normal((H,W),dtype='f')
    micro=gaussian_filter(grain,.53)
    sigma=(.00246+.00284*middle)*(.845+.135*strength)
    finish+=((.67*grain+.615*micro)*sigma)[:,:,None]
 return np.clip(finish,0,1)
def looktest(frames):
 out=Image.new('RGB',(len(frames)*324,432*4))
 for j,f in enumerate(frames):
    im=decode(f)
    for i in range(4):
        a=grade(im,f,i)
        out.paste(Image.fromarray(np.round(255*a).astype('uint8')).resize((324,432),Image.Resampling.LANCZOS),(324*j,432*i))
 out.save(root/'preview'/'调色选择.png')
def encode(video,style):
 os.chdir(root)
 # The two encodes share the same 16-bit graded RGB input. The portable
 # encode is never derived from the compressed master.
 chain="[0:v]scale=in_range=full:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd+full_chroma_int,format=yuv420p,split=2[master][small]"
 audio=['-c:a','aac','-b:a','288k','-ar','48000','-ac','2']
 params=['-map','1:a:0','-c:v','libx264','-threads','3','-pix_fmt','yuv420p','-preset','slow','-profile:v','high','-g','24','-bf','3','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv',*audio,'-movflags','+faststart']
 cmd=['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pixel_format','rgb48le','-video_size','1080x1440','-framerate','24','-i','pipe:0','-i','檐下听雨.wav','-filter_complex',chain,
      '-map','[master]',*params,'-crf','11','檐下听雨_16秒_母版.mp4',
      '-map','[small]',*params,'-crf','15','-maxrate','21M','-bufsize','30M',video]
 process=sp.Popen(cmd,stdin=sp.PIPE)
 ts=time.time()
 try:
    for f in range(1,385):
        rgb=grade(decode(f),f,style)
        process.stdin.write(np.rint(rgb*65535).astype('<u2').tobytes())
        if f%12==0:print(f,round(time.time()-ts,2),flush=True)
 finally:
    process.stdin.close()
    code=process.wait()
 assert code==0,code
 assert Path(video).stat().st_size<49000000
if __name__=='__main__':
 if len(sys.argv)>1 and sys.argv[1]=='test':looktest([int(f) for f in sys.argv[2:]])
 else:encode(sys.argv[1] if len(sys.argv)>1 else '檐下听雨_16秒.mp4',3)
