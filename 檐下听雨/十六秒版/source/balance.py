import numpy as np
from PIL import Image, ImageDraw
from pathlib import Path
import csv
d=np.genfromtxt('cache/ledger.csv',delimiter=',',names=True)
img=Image.new('RGB',(8*188,3*547),(34,45,52))
draw=ImageDraw.Draw(img)
hits=np.loadtxt('cache/impact.csv',delimiter=',')
chosen=list(range(42,158,6))+[177,199,225,252]
rows=[]
for i,line in enumerate(d):
    f=i+1
    a=np.fromfile('cache/flow%03d.bin'%f,'f').reshape(-1,6)
    x,y,z=a[:,:3].T
    bins=[];r=np.hypot(x,y)
    for hi,lo in [(433,370),(294,229),(151,1)]:
        m=(z<hi)&(z>lo)&(r<68)
        hist,_=np.histogram(z[m],bins=round((hi-lo)/6),range=(lo,hi))
        bins.extend([m.sum(),hist.min()])
    t=line['seconds']
    q=((abs(hits[:,0]+5.5-t)<.07).sum())*3.85**3/1000/((min(t+.07,15.95833)-max(t-.07,5.5))*.3888)
    row=[i+133,round(t,3),round(line['inlet_ml_s']),*bins,round(q)]
    rows.append(row)
    if f not in chosen:continue
    j=chosen.index(f);x0=94+188*(j%8); y0=540+(j//8)*547
    for base in [157,297,437]:
        for side in [-1,1]:
            draw.line([(x0+side*np.sqrt(20.6**2+72*h-.68*h*h),y0-base-h) for h in np.arange(72)],width=2,fill='#936c4e')
    m=(abs(x)<92)
    for k in np.argsort(-y):
        if not m[k]:continue
        v=int(np.clip(132-y[k]*1.5,48,214))
        draw.circle((x0+x[k],y0-z[k]),1.9,(v,v+9,v+19))
    draw.text((x0-89,y0-531),f'{t:.2f}s',fill='white')
    draw.text((x0-89,y0-19),f'{int(q)}',fill='white')
    print(*row)
img.save('preview/runoff.png')
with open('check/flow.csv','w') as h:
    w=csv.writer(h);w.writerow(['frame','second','inlet_ml_s','upper','upper_min_bin','mid','mid_min_bin','lower','lower_min_bin','contact_ml_s']);w.writerows(rows)
