from pathlib import Path
import sys,os,shutil
case=sys.argv[1]
src=Path('cache')/case;dst=Path('cache')/(case+'_look')
dst.mkdir(exist_ok=True)
for name in ['settings.txt','run.txt']:shutil.copy2(src/name,dst/name)
for name in ['impact.csv','ledger.csv','metal.csv']:
    val=(src/name).read_bytes();(dst/name).write_bytes(val[:val.rfind(b'\n')+1])
for pat in ['points*.bin','fluid*.npz']:
    for a in src.glob(pat):
        if int(a.stem[-3:])>int(sys.argv[2]):continue
        p=dst/a.name
        if not p.exists():os.link(a,p)
print(case,len(list(dst.glob('fluid*.npz'))))
