"""Full decode, presentation times, six stems, old-to-new pairing and contact cues."""
import csv,hashlib,json,os,subprocess as sp
from pathlib import Path
from PIL import Image
import numpy as np
import soundfile as sf
root=Path(__file__).resolve().parent.parent;os.chdir(root)
old=root.parent/'树影修订版'
source=old/'檐下听雨_树影修订版.mp4'
video=root/'檐下听雨_汇水修订版.mp4';ab=root/'汇水对比_左旧右新.mp4'
check=root/'check'
shots=root/'关键帧'
shots.mkdir(exist_ok=True)
def digest(path):
 with open(path,'rb') as h:return hashlib.file_digest(h,'sha256').hexdigest()
def audio(path):return sp.check_output(['ffmpeg','-v','error','-nostdin','-i',str(path),'-map','0:a','-c:a','copy','-f','hash','-']).decode().strip()
def verify(path,w):
 sp.run(['ffmpeg','-v','error','-xerror','-nostdin','-i',str(path),'-map','0:v','-map','0:a','-f','null','-'],check=True)
 info=json.loads(sp.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-of','json',str(path)]))
 v,a=info['streams']
 assert (v['width'],v['height'],v['codec_name'],v['avg_frame_rate'],v['nb_read_frames'],v['pix_fmt'])==(w,1440,'h264','24/1','264','yuv420p')
 assert (a['codec_name'],a['channels'],a['sample_rate'])==('aac',2,'48000')
 assert abs(float(v['duration'])-11)<.001 and abs(float(a['duration'])-11)<.001
 assert abs(float(v['start_time'])-float(a['start_time']))<.001
 stamps=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','v','-show_entries','frame=best_effort_timestamp_time','-of','json',str(path)]))
 pts=np.array([float(x['best_effort_timestamp_time']) for x in stamps['frames']])
 assert np.max(abs(pts-np.arange(264)/24))<.00001
 info.update(sha256=digest(path),aac=audio(path),timestamps='264 frames, 24 fps, zero start')
 return info
res=dict(new=verify(video,1080),comparison=verify(ab,2160))
assert res['new']['aac']==res['comparison']['aac']
for f in (root.parent/'檐下听雨.mp4',root.parent/'雨势版/檐下听雨_雨势版.mp4',root.parent/'电影节奏版/檐下听雨_电影节奏版.mp4'):
 assert digest(f)==json.loads((f.parent/'check/全片验证.json').read_text())['verification']['sha256']
for row in (old/'check/工程清单.sha256').read_text().splitlines():
 h,p=row.split('  ',1)
 assert digest(old/p)==h,p
assert digest(old/'檐下听雨_树影修订版_可迁移工程.zip')=='afe967bfcef5c8e44b0894fc91d913d3562b989a33dea9aa1a7e33caaa611ab8'
assert digest(root.parent/'电影节奏版/檐下听雨_可迁移工程.zip')=='e2eacd9cdc53e413203f2b5aacef0da06e8c110c27293ed81c4f9d0e02306185'
for f in Path('cache/wind').glob('*.pc2'):assert digest(f)==digest(old/f)
for i in range(1,92):assert digest(old/f'frames/{i:03d}.png')==digest(Path(f'frames/{i:03d}.png'))
res['originals_and_six_wind_caches_verified']=True
res['raw_intro_reused_frames']=91
def decoder(path):
 return sp.Popen(['ffmpeg','-v','error','-nostdin','-xerror','-threads','2','-i',str(path),'-map','0:v','-pix_fmt','rgb24','-f','rawvideo','pipe:1'],stdout=sp.PIPE)
a,b,c=[decoder(p) for p in (source,video,ab)]
def take(proc,w):
 return np.frombuffer(proc.stdout.read(1440*w*3),dtype=np.uint8).reshape(1440,w,3)
selected={16:'01_单滴',106:'02_雨打石阶',151:'03_贴链细流',173:'04_上盏先汇',190:'05_下盏断续',201:'06_细股入钵',213:'07_中等流量',228:'08_逐渐充沛',249:'09_倾盆'}
six=[106,151,173,190,213,249];stage=[158,179,192,205,217,238]
film=Image.new('RGB',(1170,1040))
pairs=Image.new('RGB',(1560,1560))
seen=set();metrics=[];last=None
for i in range(1,265):
 left,new,pair=take(a,1080),take(b,1080),take(c,2160)
 seen.add(hashlib.sha256(new).digest())
 err1=np.abs(pair[::4,:1080:4].astype('i')-left[::4,::4]).mean()
 err2=np.abs(pair[::4,1080::4].astype('i')-new[::4,::4]).mean()
 assert err1<3.6 and err2<3.6,(i,err1,err2)
 gray=new[::2,::2].mean(2)
 delta=np.abs(gray-last) if last is not None else gray*0.
 metrics.append([i,(i-1)/24,err1,err2,gray.mean(),delta.mean(),delta[90:155,353:446].mean(),delta[263:327,350:455].mean(),delta[444:590,330:466].mean(),delta[590:655,295:485].mean(),np.mean(gray<3)])
 last=gray
 if i in selected:
    im=Image.fromarray(new)
    im.save(shots/(selected[i]+f'_F{i:03d}.png'))
 if i in six:
    j=six.index(i)
    film.paste(Image.fromarray(new).resize((390,520),Image.Resampling.LANCZOS),(390*(j%3),520*(j//3)))
 if i in stage:
    j=stage.index(i)
    pairs.paste(Image.fromarray(pair).resize((780,520),Image.Resampling.LANCZOS),(780*(j%2),520*(j//2)))
assert a.wait()==b.wait()==c.wait()==0 and len(seen)==264
film.save(shots/'汇水进程_手机六联.png');pairs.save(shots/'同时间左旧右新.png')
m=np.array(metrics);assert np.max(m[:,10])<.01
np.savetxt(check/'帧差核验.csv',m,fmt='%.6f',delimiter=',',header='frame,time,old_error,new_error,mean,MAD,upper_motion,mid_motion,last_motion,pond_motion,black')
res.update(unique_frames=len(seen),comparison_mean_abs_delta=m[:,2:4].mean(0).tolist(),black_max=float(m[:,10].max()))
def rms(x):return round(float(20*np.log10(np.sqrt(np.mean(x*x))+1e-12)),3)
def pcm(path):
 raw=sp.check_output(['ffmpeg','-v','error','-nostdin','-i',str(path),'-map','0:a','-f','f32le','-'])
 return np.frombuffer(raw,np.float32).reshape(-1,2)[:528000]
audio_old=pcm(source);snd=pcm(video);assert snd.shape==(528000,2)
assert np.max(np.abs(snd))<.98
peak=float(np.argmax(np.max(np.abs(snd[:62400]),1))/48000)
assert abs(peak-.8)<.04
res.update(initial_contact=peak,end_RMS=rms(snd[-480:]),stereo_correlation=float(np.corrcoef(snd.T)[0,1]),levels={})
for start,end in [(0.,3.5),(3.5,5.5),(5.5,7),(7,8),(8,9),(9,11)]:
 sl=slice(int(start*48000),int(end*48000))
 res['levels'][f'{start}-{end}']={'old':rms(audio_old[sl]),'new':rms(snd[sl])}
assert np.array_equal(sf.read(root.parent/'电影节奏版/声部/01_风与檐下空气.wav')[0],sf.read('声部/01_风与檐下空气.wav')[0])
master,r=sf.read('檐下听雨.wav');assert master.shape==(528000,2) and r==48000
tot=sum(sf.read(p)[0] for p in Path('声部').glob('*.wav'))
assert abs(tot-master).max()<1.e-6
res['wind_stem_unchanged']=True
(check/'成片核验.json').write_text(json.dumps(res,ensure_ascii=False,indent=2))
print('PASS',res['levels'],'peak',peak,'frames',len(seen),'pair',res['comparison_mean_abs_delta'])
