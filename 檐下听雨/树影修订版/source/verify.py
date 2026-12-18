from pathlib import Path
import os,sys,json,hashlib,subprocess as sp
from PIL import Image
import numpy as np
root=Path(__file__).resolve().parent.parent;os.chdir(root)
def sha(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def audio(p):
    return sp.check_output(['ffmpeg','-v','error','-i',str(p),'-map','0:a:0','-c:a','copy','-f','hash','-']).decode().strip()
def validate(path,w,h):
  sp.run(['ffmpeg','-v','error','-xerror','-nostdin','-i',str(path),'-map','0:a','-map','0:v','-f','null','-'],check=True)
  meta=json.loads(sp.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-of','json',str(path)]))
  v,a=meta['streams']
  assert (v['codec_name'],v['width'],v['height'],v['avg_frame_rate'],v['nb_read_frames'])==('h264',w,h,'24/1','264')
  assert (a['codec_name'],a['sample_rate'],a['channels'])==('aac','48000',2)
  assert all(abs(float(s['duration'])-11)<1e-5 and abs(float(s['start_time']))<1e-5 for s in (v,a))
  stamps=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','v','-show_entries','frame=best_effort_timestamp_time','-of','json',str(path)]))
  ts=np.array([float(x['best_effort_timestamp_time']) for x in stamps['frames']])
  assert max(abs(ts-np.arange(264)/24))<1e-5
  meta.update(sha256=sha(path),audio_hash=audio(path),pts='264 evenly spaced, 24 fps')
  return meta
old=root.parent/'电影节奏版';orig=old/'檐下听雨_电影节奏版.mp4'
new=root/'檐下听雨_树影修订版.mp4';compare=root/'树冠动态对比_左旧右新.mp4'
result={'film':validate(new,1080,1440),'comparison':validate(compare,1344,504)}
assert result['film']['audio_hash']==result['comparison']['audio_hash']==audio(orig)
assert sha(root/'cache/Rain.abc')==sha(old/'cache/Rain.abc')
assert sha(root/'檐下听雨.wav')==sha(old/'檐下听雨.wav')
for f in [root.parent/'檐下听雨.mp4',root.parent/'雨势版/檐下听雨_雨势版.mp4',orig]:
    assert sha(f)==json.loads((f.parent/'check/全片验证.json').read_text())['verification']['sha256']
for line in (old/'check/工程清单.sha256').read_text().splitlines():
    h,name=line.split('  ',1)
    assert sha(old/name)==h,name
assert sha(old/'檐下听雨_可迁移工程.zip')=='e2eacd9cdc53e413203f2b5aacef0da06e8c110c27293ed81c4f9d0e02306185'
def parse(p):
 return sp.Popen(['ffmpeg','-v','error','-nostdin','-i',str(p),'-map','0:v','-f','rawvideo','-pix_fmt','rgb24','pipe:1'],stdout=sp.PIPE)
a,b,c=[parse(p) for p in (orig,new,compare)]
change=[]; seen=set()
proof=Image.new('RGB',(1344,504*2))
for f in range(1,265):
 def take(proc,h,w):return np.frombuffer(proc.stdout.read(h*w*3),dtype=np.uint8).reshape(h,w,3)
 oo=take(a,1440,1080);nn=take(b,1440,1080);cc=take(c,504,1344)
 seen.add(hashlib.sha256(nn).digest())
 target=np.hstack((oo[:504,:672],nn[:504,:672]))
 mae=np.mean(np.abs(cc.astype('i')-target))
 assert mae<2.6,(f,mae)
 d=np.abs(nn.astype('i')-oo)
 change.append([f,mae,np.mean(d[:504,:672]),np.mean(d[688:]),np.mean(d[649:695]),np.mean(nn.max(2)<3)])
 if f in [142,211]:
    im=Image.fromarray(cc)
    im.save('check/旧左新右_F%03d.png'%f)
    proof.paste(im,(0,0 if f==142 else 504))
 if f in (16,124,142,175,217,239):Image.fromarray(nn).save('check/修订_F%03d.png'%f)
assert all(x.wait()==0 for x in [a,b,c])
assert len(seen)==264
proof.save('树冠前后_两场风.png')
d=np.array(change)
np.savetxt('check/成片轨迹.csv',d,delimiter=',',header='frame,comparison_error,canopy_change,lower_change,seam_change,black',fmt='%.5f')
result['decoded_mean_abs_delta']=dict(zip(['compare','crown','lower','seam','black'],d[:,1:].mean(0).tolist()))
result['unique_frames']=len(seen)
result['original_hashes_ok']=True
result['rain_cache_sha256']=sha('cache/Rain.abc')
Path('check/成片核验.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
print('VERIFIED',result['decoded_mean_abs_delta'],len(seen),audio(orig))
