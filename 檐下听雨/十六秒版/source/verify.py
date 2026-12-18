"""Decode and test both deliverables. All shots and comparison strips are direct decodes."""
from pathlib import Path
import os,subprocess as sp,json,csv,hashlib,itertools
from PIL import Image,ImageDraw
import numpy as np
import soundfile as sf
root=Path(__file__).resolve().parent.parent
os.chdir(root)
refs=root.parent/'汇水修订版'
video=root/'檐下听雨_16秒.mp4'
master=root/'檐下听雨_16秒_母版.mp4'
qc=root/'check';shots_folder=root/'关键帧'
qc.mkdir(exist_ok=True);shots_folder.mkdir(exist_ok=True)
def digest(p):
    with open(p,'rb') as h:return hashlib.file_digest(h,'sha256').hexdigest()
def ff(path,*args):
    return sp.check_output(['ffmpeg','-v','error','-xerror','-nostdin','-i',str(path),*args])
def verify(p):
    ff(p,'-map','0:v','-map','0:a','-f','null','-')
    d=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-count_frames','-show_format','-of','json',str(p)]))
    v,a=d['streams']
    assert (v['codec_name'],v['width'],v['height'],v['avg_frame_rate'],v['nb_read_frames'],v['pix_fmt'])==('h264',1080,1440,'24/1','384','yuv420p')
    assert (a['codec_name'],a['channels'],a['sample_rate'])==('aac',2,'48000')
    assert abs(float(v['duration'])-16)<.001 and abs(float(a['duration'])-16)<.001
    assert abs(float(a['start_time'])-float(v['start_time']))<.001
    stamps=sp.check_output(['ffprobe','-v','error','-select_streams','v','-show_entries','frame=best_effort_timestamp_time','-of','json',str(p)])
    ts=np.array([float(x['best_effort_timestamp_time']) for x in json.loads(stamps)['frames']])
    assert np.allclose(ts,np.arange(384)/24,atol=.00001)
    d.update(sha256=digest(p),audio=ff(p,'-map','0:a','-c:a','copy','-f','hash','-').decode().strip())
    return d
info={'playback':verify(video),'master':verify(master)}
assert video.stat().st_size<49_000_000
assert info['playback']['audio']==info['master']['audio']
if refs.exists():
    for i in range(1,124):
        assert digest(refs/f'frames/{i:03}.png')==digest(root/f'frames/{i:03}.png')
    for p in Path('cache/wind').glob('*.pc2'):
        original=refs/p
        n=(original.stat().st_size-32)//(264*12)
        a=np.memmap(original,dtype='<f',mode='r',offset=32,shape=(264,n,3))
        b=np.memmap(p,dtype='<f',mode='r',offset=32,shape=(384,n,3))
        assert np.array_equal(a,b[:264])
    for row in (refs/'check/工程清单.sha256').read_text().splitlines():
        h,p=row.split('  ',1)
        assert digest(refs/p)==h,p
    assert digest(refs/'檐下听雨_汇水修订版_可迁移工程.zip')=='236e1e8623d816be0a75acf96cf489058f14e507044fd589dfa674b02ea43fda'
    info['opening_raw_frames_verified']=123;info['original_tree_frames_verified']=264
def stream(p):
    return sp.Popen(['ffmpeg','-hide_banner','-loglevel','error','-xerror','-threads','2','-i',str(p),'-map','0:v:0','-pix_fmt','rgb24','-f','rawvideo','-'],stdout=sp.PIPE)
p1=stream(video);p2=stream(master)
shots={16:'01_第一滴',30:'02_波环',84:'03_缓退',124:'04_停稳',150:'05_挂丝',184:'06_串珠',205:'07_断续细流',230:'08_逐盏汇水',241:'09_持续入钵',255:'10_中等流量',271:'11_初入强雨',295:'12_杯沿漫流',324:'13_风过庭院',349:'14_满钵',380:'15_雨未歇'}
grid=[16,30,84,150,205,241,271,324,380]
strip=[16,150,241,349]
nine=Image.new('RGB',(3*390+6,3*520+6),(18,24,25))
four=Image.new('RGB',(4*390,520))
fingerprints=[set(),set()];stats=[];last=None;frame_shots={};tail=[]
for idx in range(384):
    f=idx+1; out=[]
    for k,p in enumerate([p1,p2]):
        raw=p.stdout.read(1440*1080*3);assert len(raw)==1440*1080*3
        fingerprints[k].add(hashlib.sha256(raw).hexdigest())
        out.append(np.frombuffer(raw,np.uint8).reshape(1440,1080,3))
    a1,mst=out
    y=a1[::2,::2].mean(2)
    delta=np.abs(y-last) if last is not None else np.zeros_like(y)
    diff=np.mean(abs(a1[::4,::4].astype('i')-mst[::4,::4]))
    assert diff<4.8,(f,diff)
    stats.append([f,round(idx/24,4),*[round(float(t),6) for t in (y.mean(),y.std(),delta.mean(),delta[:510,:284].mean(),delta[92:154,348:453].mean(),delta[264:325,348:453].mean(),delta[444:590,328:466].mean(),delta[590:645,314:508].mean(),np.mean(y<=2),np.mean(y>=253),diff)]])
    last=y
    if f in shots:
        path=shots_folder/f'{shots[f]}_F{f:03}.png'; Image.fromarray(mst).save(path)
        frame_shots[str(path.relative_to(root))]=round(idx/24,6)
        thumbnail=Image.fromarray(a1).resize((390,520),Image.Resampling.LANCZOS)
        if f in grid:
            z=grid.index(f);nine.paste(thumbnail,(393*(z%3),523*(z//3)))
        if f in strip:four.paste(thumbnail,(390*strip.index(f),0))
    if idx%24==0:sheet=Image.new('RGB',(8*222,3*296),(17,19,23))
    roi=Image.fromarray(a1).resize((222,296),Image.Resampling.LANCZOS)
    ImageDraw.Draw(roi).text((2,4),str(f),fill='white',stroke_width=1,stroke_fill='black')
    sheet.paste(roi,(idx%8*222,(idx%24)//8*296))
    if idx%24==23:sheet.save(qc/f'连续动作_{idx//24+1:02}.jpg',quality=94)
    if f>=265:tail.append(y[::2,::2].copy())
assert p1.wait()==0 and p2.wait()==0
assert all(len(x)==384 for x in fingerprints)
nine.save(shots_folder/'从单滴到大雨_九帧.png')
four.save(shots_folder/'起承转合_手机四联.png')
with open(qc/'帧差.csv','w') as f:
    w=csv.writer(f);w.writerow(['frame','seconds','luma','contrast','avg_delta','left_court','upper','middle','lower','pool','black','white','play_to_master']);w.writerows(stats)
tail=np.array(tail,dtype='f')
lagdiff=[float(np.mean(np.abs(tail[lag:]-tail[:-lag]))) for lag in range(1,97)]
m=np.asarray(stats)
assert np.min(m[1:,4])>0
assert m[:,10].max()<.01 and m[:,11].max()<.01
assert max(abs(np.diff(m[255:275,2])))<4
pcm=np.frombuffer(ff(video,'-map','0:a','-f','f32le','-'),np.float32).reshape(-1,2)[:768000]
assert pcm.shape==(768000,2) and np.max(np.abs(pcm))<.98
def rms(x):return round(float(20*np.log10(max(.000001,np.sqrt(np.mean(x*x))))),2)
impact=np.argmax(np.sum(pcm[:62400]**2,axis=1))/48000
assert abs(impact-.80)<.04 and rms(pcm[-480:])< -45
levels=[rms(pcm[i:i+24000]) for i in range(0,len(pcm),24000)]
x,r=sf.read('檐下听雨.wav');assert x.shape==(768000,2) and r==48000
stems=sorted(Path('声部').glob('*.wav'));assert len(stems)==6
assert np.max(np.abs(x-sum(sf.read(p)[0] for p in stems)))<1e-6
if refs.exists():assert np.max(abs(x[:249600]-sf.read(refs/'檐下听雨.wav')[0][:249600]))<.000002
info['verification']={'master_and_playback_unique':list(map(len,fingerprints)),'equally_spaced_pts':True,'keyframes':frame_shots,'rms_half_second_dbfs':levels,'impact_s':round(float(impact),5),'end_10ms_dbfs':rms(pcm[-480:]),'end_400_to_200ms_dbfs':rms(pcm[-19200:-9600]),'stereo_corr':float(np.corrcoef(pcm.T)[0,1]),'tail_min_lag_difference':min(lagdiff),'tail_min_1frame_delta':float(m[268:,4].min()),'boundary_123_delta':float(m[123,4]),'boundary_264_delta':float(m[264,4]),'max_clip':float(m[:,10:12].max()),'play_vs_master_mae':float(m[:,-1].mean())}
print(json.dumps(info['verification'],indent=2,ensure_ascii=False))
(qc/'成片核验.json').write_text(json.dumps(info,indent=2,ensure_ascii=False)+'\n')
print('PASS',video.stat().st_size,master.stat().st_size)
