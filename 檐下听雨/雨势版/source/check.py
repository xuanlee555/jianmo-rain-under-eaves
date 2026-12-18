"""Decode the delivered movie. Author no new stills except direct grabs and their comparison."""
from pathlib import Path
import os,subprocess as sp,json,csv,hashlib
from PIL import Image,ImageDraw
import numpy as np
root=Path(__file__).resolve().parent.parent
os.chdir(root)
video='檐下听雨_雨势版.mp4'
Path('check').mkdir(exist_ok=True)
Path('同机位').mkdir(exist_ok=True)
def ff(*args):return sp.check_output(['ffmpeg','-v','error','-xerror','-nostdin','-i',video,*args])
ff('-map','0:v','-map','0:a','-f','null','-')
info=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-count_frames','-show_format','-of','json',video]))
v,a=info['streams']
assert (v['codec_name'],v['width'],v['height'],v['avg_frame_rate'],v['nb_read_frames'])==('h264',1080,1440,'24/1','192')
assert (a['codec_name'],a['channels'],a['sample_rate'])==('aac',2,'48000')
assert abs(float(v['duration'])-8)<.001 and abs(float(a['duration'])-8)<.022
stamps=sp.check_output(['ffprobe','-v','error','-select_streams','v','-show_entries','frame=best_effort_timestamp_time','-of','json',video])
ts=np.array([float(x['best_effort_timestamp_time']) for x in json.loads(stamps)['frames']])
assert np.allclose(ts,np.arange(192)/24,atol=.00001)
stream=sp.Popen(['ffmpeg','-hide_banner','-loglevel','error','-xerror','-i',video,'-map','0:v:0','-pix_fmt','rgb24','-f','rawvideo','-'],stdout=sp.PIPE)
shots={17:'01_单滴',32:'02_第一圈涟漪',95:'03_小雨',127:'04_过渡',179:'05_倾盆'}
comparison4=Image.new('RGB',(1560,520))
comparison=Image.new('RGB',(1170,520))
sha=set();stats=[];last=None;frame_shots={}
for idx in range(192):
 f=idx+1;raw=stream.stdout.read(1440*1080*3)
 assert len(raw)==1440*1080*3
 sha.add(hashlib.sha256(raw).hexdigest())
 a1=np.frombuffer(raw,np.uint8).reshape(1440,1080,3)
 y=a1[:,:,0]*.2126+a1[:,:,1]*.7152+a1[:,:,2]*.0722
 delta=np.abs(y-last) if last is not None else np.zeros_like(y)
 stats.append([f,round(idx/24,4),*[round(t,4) for t in (y.mean(),y.std(),delta.mean(),delta[:1032,0:620].mean(),delta[185:307,696:906].mean(),delta[528:651,696:906].mean(),delta[886:1180,656:933].mean(),delta[1180:1290,627:1017].mean())]])
 last=y
 img=Image.fromarray(a1)
 if f in shots:
    path=f'同机位/{shots[f]}_F{f:03}.png'
    img.save(path)
    thumb=img.resize((390,520),Image.Resampling.LANCZOS)
    if f in (95,127,179):comparison.paste(thumb,((95,127,179).index(f)*390,0))
    if f in (17,95,127,179):comparison4.paste(thumb,((17,95,127,179).index(f)*390,0))
    frame_shots[path]=round(idx/24,6)
 if idx%24==0: sheet=Image.new('RGB',(8*183,3*464),(17,19,23))
 roi=img.crop((531,0,1080,1392)).resize((183,464),Image.Resampling.LANCZOS)
 dr=ImageDraw.Draw(roi);dr.text((3,3),str(f),fill='white',stroke_width=1,stroke_fill='black')
 sheet.paste(roi,(idx%8*183,(idx%24)//8*464))
 if idx%24==23:sheet.save(f'check/动作_{idx//24+1}.jpg',quality=94)
assert stream.wait()==0 and len(sha)==192
comparison4.save('同机位/单滴至倾盆_手机四联.png')
comparison.save('同机位/手机并排_390px每帧.png')
with open('check/帧差.csv','w') as output:
 w=csv.writer(output);w.writerow(['frame','seconds','luma','contrast','avg_delta','background','upper','middle','lower','pool']);w.writerows(stats)
pcm=np.frombuffer(ff('-map','0:a','-f','f32le','-'),np.float32).reshape(-1,2)[:384000]
assert len(pcm)>=383000
info['verification']={'decoded_unique_frames':len(sha),'timebase_checked':True,'shots':frame_shots,'rms_halfsecond_dbfs':[round(20*np.log10(np.sqrt((pcm[i:i+24000]**2).mean())).item(),2) for i in range(0,len(pcm),24000)],'stereo_peak':float(np.max(abs(pcm))),'correlation':float(np.corrcoef(pcm.T)[0,1]),'sha256':hashlib.sha256(Path(video).read_bytes()).hexdigest()}
print(json.dumps(info['verification'],ensure_ascii=False,indent=2))
Path('check/全片验证.json').write_text(json.dumps(info,ensure_ascii=False,indent=2)+'\n')
print('Verification passed',float(v['duration']),float(a['duration']),v['width'],v['height'])
