"""Track the centroid of warm pixels through the pullback. Coordinates in full-size pixels."""
import numpy as np
from PIL import Image
from pathlib import Path
import csv,sys,json,os
root=Path(__file__).resolve().parent.parent;os.chdir(root)
path=sys.argv[1] if len(sys.argv)>1 else 'frames'
n=int(sys.argv[2]) if len(sys.argv)>2 else 264
track=[]
y,x=np.mgrid[0:940,198:711]
for f in range(1,n+1):
    im=np.asarray(Image.open(f'{path}/{f:03d}.png').crop((198,0,711,940))).astype('f')
    val=np.maximum(0,im[:,:,0]-im[:,:,2]-57)
    track.append([f,(f-1)/24,np.sum(x*val)/val.sum(),np.sum(y*val)/val.sum(),val.sum()])
with open('check/灯影轨迹.csv','w') as f:
    w=csv.writer(f);w.writerow(['frame','seconds','x_px','y_px','weighted_sum']);w.writerows(track)
q=np.array(track)[:,2:4]
d=np.linalg.norm(np.diff(q[:124],axis=0),axis=1)
print('lamp centers',q[[0,34,70,84,104,123]].round(2))
print('open displacement',np.linalg.norm(q[0]-q[32]),'dolly pixels',np.linalg.norm(q[123]-q[32]),'max px/frame',np.max(d),'at frame',1+np.argmax(d))
print('outliers',np.flatnonzero(abs(np.diff(d))>2.5)+1)
print('track settled',q[123:].std(0))
