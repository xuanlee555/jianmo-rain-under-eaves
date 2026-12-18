"""Decode every frame and both audio channels, test time grid, save decoded keyframes."""
from pathlib import Path
import os,subprocess as sp,json,csv,hashlib
from PIL import Image,ImageDraw
import numpy as np
root=Path(__file__).resolve().parent.parent
os.chdir(root)
video='檐下听雨_电影节奏版.mp4'
qc=root/'check'; shots_folder=root/'关键帧'
qc.mkdir(exist_ok=True);shots_folder.mkdir(exist_ok=True)
def ff(*args):return sp.check_output(['ffmpeg','-v','error','-xerror','-nostdin','-i',video,*args])
ff('-map','0:v','-map','0:a','-f','null','-')
info=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-count_frames','-show_format','-of','json',video]))
v,a=info['streams']
assert (v['codec_name'],v['width'],v['height'],v['avg_frame_rate'],v['nb_read_frames'],v['pix_fmt'])==('h264',1080,1440,'24/1','264','yuv420p')
assert (a['codec_name'],a['channels'],a['sample_rate'])==('aac',2,'48000')
assert abs(float(v['duration'])-11)<.001 and abs(float(a['duration'])-11)<.022
assert abs(float(a['start_time'])-float(v['start_time']))<.001
stamps=sp.check_output(['ffprobe','-v','error','-select_streams','v','-show_entries','frame=best_effort_timestamp_time','-of','json',video])
ts=np.array([float(x['best_effort_timestamp_time']) for x in json.loads(stamps)['frames']])
assert np.allclose(ts,np.arange(264)/24,atol=.00001)
stream=sp.Popen(['ffmpeg','-hide_banner','-loglevel','error','-xerror','-i',video,'-map','0:v:0','-pix_fmt','rgb24','-f','rawvideo','-'],stdout=sp.PIPE)
shots={5:'01_蓄珠',16:'02_悬滴',22:'03_触水',32:'04_波环',78:'05_缓退',114:'06_庭雨',148:'07_风起',175:'08_接续',206:'09_倾盆',239:'10_浪涌',261:'11_余韵'}
strip=[16,78,175,239]
grid=[16,32,78,114,175,239]
before_after=[16,239]
four=Image.new('RGB',(1560,520))
six=Image.new('RGB',(3*390+6,2*520+3),(19,24,24))
pair=Image.new('RGB',(1440,960))
sha=set();stats=[];last=None;frame_shots={};leftshow=[]
for idx in range(264):
 f=idx+1;raw=stream.stdout.read(1440*1080*3)
 assert len(raw)==1440*1080*3
 sha.add(hashlib.sha256(raw).hexdigest())
 a1=np.frombuffer(raw,np.uint8).reshape(1440,1080,3)
 y=a1[:,:,0]*.2126+a1[:,:,1]*.7152+a1[:,:,2]*.0722
 delta=np.abs(y-last) if last is not None else np.zeros_like(y)
 stats.append([f,round(idx/24,4),*[round(t,5) for t in (y.mean(),y.std(),delta.mean(),delta[:1020,0:568].mean(),delta[185:307,696:906].mean(),delta[528:651,696:906].mean(),delta[886:1180,656:933].mean(),delta[1180:1290,627:1017].mean(),np.mean(y<=2),np.mean(y>=253))]])
 last=y
 img=Image.fromarray(a1)
 if f in shots:
    path=shots_folder/f'{shots[f]}_F{f:03}.png'
    img.save(path)
    thumb=img.resize((390,520),Image.Resampling.LANCZOS)
    if f in grid:
        z=grid.index(f);six.paste(thumb,(393*(z%3),523*(z//3)))
    if f in strip:four.paste(thumb,(390*strip.index(f),0))
    if f in before_after:pair.paste(img.resize((720,960),Image.Resampling.LANCZOS),(720*before_after.index(f),0))
    frame_shots[str(path.relative_to(root))]=round(idx/24,6)
 if idx%24==0: sheet=Image.new('RGB',(8*225,3*300),(17,19,23))
 roi=img.resize((225,300),Image.Resampling.LANCZOS)
 dr=ImageDraw.Draw(roi);dr.text((3,3),str(f),fill='white',stroke_width=1,stroke_fill='black')
 sheet.paste(roi,(idx%8*225,(idx%24)//8*300))
 if idx%24==23:sheet.save(qc/f'动作_{idx//24+1:02}.jpg',quality=94)
 if f in (123,132,141,150,159,168,177,186,195,204,213,222,231,240,249,258):
    leftshow.append(img.crop((0,0,564,1116)).resize((235,465),Image.Resampling.LANCZOS))
assert stream.wait()==0 and len(sha)==264
four.save(shots_folder/'单滴至浪涌_手机四联.png')
six.save(shots_folder/'镜头节奏_手机六联.png')
pair.save(shots_folder/'前后对照.png')
left=Image.new('RGB',(8*235,465*2))
for j,frame in enumerate(leftshow):left.paste(frame,(j%8*235,j//8*465))
left.save(qc/'遮挡主链_看庭院.jpg',quality=93)
with open(qc/'帧差.csv','w') as output:
 w=csv.writer(output);w.writerow(['frame','seconds','luma','contrast','avg_delta','left_court','upper','middle','lower','pool','black','white']);w.writerows(stats)
pcm=np.frombuffer(ff('-map','0:a','-f','f32le','-'),np.float32).reshape(-1,2)[:528000]
assert len(pcm)>=527900
rms=lambda arr:round(float(20*np.log10(max(.000001,np.sqrt(np.mean(arr**2))))),2)
initial_el=np.sum(pcm[:int(1.3*48000),:]**2,1)
impacttime=np.argmax(initial_el)/48000
assert abs(impacttime-.8)<.04
assert np.max(abs(pcm))<.99
assert rms(pcm[-480:]) < -55
metrics=np.array(stats)
assert metrics[:,10].max()<.01 and metrics[:,11].max()<.01
assert np.min(metrics[1:,4])>0
rain={'light':round(float(np.mean(metrics[124:147,5])),4),'torrential':round(float(np.mean(metrics[219:259,5])),4)}
info['verification']={'decoded_unique_frames':len(sha),'timebase_checked':True,'shots':frame_shots,'rms_halfsecond_dbfs':[rms(pcm[i:i+24000]) for i in range(0,len(pcm),24000)],'first_contact_peak_seconds':round(float(impacttime),5),'stereo_peak':float(np.max(abs(pcm))),'end_10ms_dbfs':rms(pcm[-480:]),'correlation':float(np.corrcoef(pcm.T)[0,1]),'left_court_luma_delta':rain,'max_clipped_black_fraction':float(metrics[:,10].max()),'max_clipped_white_fraction':float(metrics[:,11].max()),'sha256':hashlib.sha256(Path(video).read_bytes()).hexdigest()}
print(json.dumps(info['verification'],ensure_ascii=False,indent=2))
(qc/'全片验证.json').write_text(json.dumps(info,ensure_ascii=False,indent=2)+'\n')
print('Verification passed',float(v['duration']),float(a['duration']),v['width'],v['height'])
