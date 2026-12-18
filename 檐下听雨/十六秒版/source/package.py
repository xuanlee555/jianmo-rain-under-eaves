from pathlib import Path
import hashlib,os,subprocess,tempfile,zipfile
root=Path(__file__).resolve().parent.parent;os.chdir(root)
stem='檐下听雨_16秒'
files=list(map(Path,[stem+'.blend',stem+'.mp4',stem+'_母版.mp4','时间表.md','制作与复现.md','檐下听雨.wav','cache/Rain.abc','cache/start.npz','cache/impact.csv','cache/ledger.csv','cache/camera.npy']))
files+=sorted(Path('cache/wind').glob('*.pc2'))+sorted(Path('cache').glob('rest*.npz'))
files+=sorted(p for p in Path('source').iterdir() if p.is_file() and p.suffix in {'.py','.sh','.txt','.cpp'})
files+=sorted(p for p in Path('check').iterdir() if p.is_file() and p.suffix in {'.json','.csv','.png'})
files+=sorted(Path('关键帧').glob('*.png'))
files+=sorted(Path('声部').glob('*.wav'))
def sha(p):
    with open(p,'rb') as h:return hashlib.file_digest(h,'sha256').hexdigest()
manifest=Path('check/工程清单.sha256')
manifest.write_text(''.join(f'{sha(p)}  {p}\n' for p in files))
files.append(manifest)
tar=Path('檐下听雨_16秒_可迁移工程.zip')
temp=tar.with_suffix('.zip.tmp')
with zipfile.ZipFile(temp,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=4,allowZip64=True) as z:
    for p in files:
        print('pack',p,flush=True)
        z.write(p,str(Path(stem)/p),compress_type=zipfile.ZIP_STORED if p.suffix in {'.png','.mp4','.m4a'} else zipfile.ZIP_DEFLATED)
with tempfile.TemporaryDirectory(prefix='工程解压核验_',dir=root/'check') as folder:
    with zipfile.ZipFile(temp,'r') as z:z.extractall(folder)
    project=Path(folder)/stem
    for line in (project/manifest).read_text().splitlines():
        h,p=line.split('  ',1)
        assert sha(project/p)==h,p
    subprocess.run(['blender','--factory-startup','-b',stem+'.blend','--python-exit-code','1','-P','source/gates.py'],cwd=project,check=True)
os.replace(temp,tar)
print('portable project verified',len(files),tar.stat().st_size,sha(tar),flush=True)
