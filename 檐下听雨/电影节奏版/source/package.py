"""Create a portable project with relative Alembic and audio paths and no render intermediates."""
import os,sys,tempfile,zipfile,hashlib,subprocess
from pathlib import Path
root=Path(__file__).resolve().parent.parent
os.chdir(root)
stem='檐下听雨_电影节奏版'
prefix=Path(stem)
main=[stem+'.blend',stem+'.mp4','檐下听雨.wav','时间表.md','制作与复现.md','cache/Rain.abc','cache/impact.csv']
audit=['工程检查.json','移机记录.csv','缓存帧表.json','机位验证.json','帧差.csv','全片验证.json','水股截面.csv','灯影轨迹.csv','遮挡主链_看庭院.jpg']
files=list(map(Path,main))+[Path('check')/f for f in audit if (Path('check')/f).is_file()]
for sub in ['source','声部','关键帧']:
    files+=sorted(f for f in Path(sub).iterdir() if f.is_file() and f.suffix in {'.cpp','.py','.sh','.txt','.wav','.png'})
tar=Path('檐下听雨_可迁移工程.zip')
temp=tar.with_suffix('.zip.tmp')
def sha(p):
    with open(p,'rb') as h:return hashlib.file_digest(h,'sha256').hexdigest()
man=Path('check/工程清单.sha256')
man.write_text(''.join(f'{sha(p)}  {p}\n' for p in files))
files.append(man)
with zipfile.ZipFile(temp,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=5,allowZip64=True) as z:
 for p in files:
    print('pack',p,flush=True)
    z.write(p,str(prefix/p),compress_type=zipfile.ZIP_STORED if p.suffix in {'.png','.jpg','.mp4'} else zipfile.ZIP_DEFLATED)
with tempfile.TemporaryDirectory(prefix='工程移机复核_',dir=root/'check') as td:
 with zipfile.ZipFile(temp,'r') as z:
    z.extractall(td)
 project=Path(td)/prefix
 for entry in (project/man).read_text().splitlines():
    h,p=entry.split('  ',1)
    assert sha(project/p)==h,p
 subprocess.run(['blender','--factory-startup','-b',stem+'.blend','--python-exit-code','1','-P','source/gates.py'],cwd=project,check=True)
os.replace(temp,tar)
print('portable project verified',len(files),tar.stat().st_size,sha(tar),flush=True)
