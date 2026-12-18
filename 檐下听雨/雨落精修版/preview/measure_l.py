import os,json,sys,numpy as np
from pathlib import Path
root=Path(__file__).resolve().parent.parent
os.chdir(root);sys.path.insert(0,str(root/'source'))
from meshes import rim
src=Path('source/section_audit.py').read_text()
exec(src[src.index('def score('):src.index('rows=[]')])
tag=sys.argv[1]
rows=[]
for f in range(385,505):
    path=Path('cache')/tag/f'fluid{f:03}.npz'
    if not path.exists():continue
    v=np.load(path)['v']
    rows.append([f,(f-1)/24,*score(v)])
exec(src[src.index('D=np.asarray(rows)'):])
