"""Compare joints against their original rest pose in the held-shot projection."""
from pathlib import Path
import json,sys,numpy as np
from canopy import cam,project,norm
P=cam[-1,0]@cam[0,1]
pose=np.load('cache/wind/poses0.npz')
rest=np.load('cache/rest0.npz')
q=pose['joints']
b=rest['points'][:,:,:3];v=rest['leaves'].reshape(-1,4,3)[:,2]
def crossing(p):
    proj=project(p,P)
    return np.interp(180,proj[:,0],proj[:,1])
fixed=crossing(b[210]); xs=np.array([crossing(p[210])-fixed for p in q[123:]])
anchors=project(v,P)
ok=(anchors[:,0]>10)&(anchors[:,0]<653)&(anchors[:,1]>0)&(anchors[:,1]<472)
s=pose['tips'][:,ok]
delta=np.array([project(x,P) for x in s])-anchors[ok]
diff=np.percentile(norm(np.diff(delta,axis=0)),90,axis=1)
report=dict(branch_x180_span_held_px=float(np.ptp(xs)),branch_x180_span_11to16_px=float(np.ptp(xs[-120:])),tail_leaves_median_span_px=float(np.median(norm(np.ptp(delta[264:],axis=0)))),tail_speed_percentile_px_frame=np.round(np.percentile(diff[264:],[10,50,90,100]),4).tolist(),wind_join_264_px=float(diff[263]),leaf_joint_frames=len(q),root_max_displacement_mm=float(np.max(norm(q[:,0,0]-q[0,0,0]))*100))
assert report['root_max_displacement_mm']==0 and report['branch_x180_span_held_px']<.12
assert np.min(diff[264:])>0 and len(q)==384
print(json.dumps(report,ensure_ascii=False,indent=2));Path('check/延时风动.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
