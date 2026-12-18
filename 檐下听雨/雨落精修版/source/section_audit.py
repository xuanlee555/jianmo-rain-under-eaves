"""Read evaluated geometry from the actual .blend. Same millimetre bins for old and new meshes."""
import numpy as np,bpy,os,sys,csv,json
from pathlib import Path
root=Path(__file__).resolve().parent.parent;os.chdir(root)
sys.path.insert(0,str(root/'source'))
from meshes import rim
s=bpy.context.scene
tag=sys.argv[sys.argv.index('--')+1]
fend=s.frame_end
fstart=fend-119
def score(v):
    x,y,z=v.T;r=np.hypot(x,y);a=np.arctan2(x,-y)
    # 15 lower-jet slices, 6 mm each. Require sampled continuity in x to count a separate limb.
    mask=(z>=27)&(z<117)&(r<54)
    index=((z[mask]-27)/6).astype('i')
    spread=[];mid=[];gaps=[]
    for i in range(15):
        xx=x[mask][index==i]
        if len(xx)<12:continue
        left,right=np.percentile(xx,[5,95])
        spread.append(right-left);mid.append(.5*(left+right))
        h=np.histogram(xx,bins=np.arange(-54,55,1.5))[0]
        keep=h>=max(2,.004*len(xx))
        indices=np.where(keep)[0]
        cuts=np.flatnonzero(np.diff(indices)>=4)
        split=any(h[:indices[j]+1].sum()>.065*len(xx) and h[indices[j+1]:].sum()>.065*len(xx) for j in cuts)
        gaps.append(split)
    # Occupied cells on the front-facing half of the lower two cups. A 2.2 mm threshold
    # discounts damp patina and the permanently bonded beads of the earlier scene.
    covers=[]
    for k in (1,0):
        h=z-(157+140*k)
        use=(h>9)&(h<57)&(r>17)&(r<66)&(abs(a)<np.pi/2)
        e=h[use];theta=a[use]
        delta=r[use]-rim(e,theta,k)
        sheet=(delta>2.2)&(delta<12)
        sector=np.histogram2d(e[sheet],theta[sheet],bins=[np.arange(9,58,4),np.linspace(-np.pi/2,np.pi/2,37)])[0]
        covers.append(np.mean(sector>=2)*100)
    return [len(spread),np.median(spread),np.std(spread),np.mean(mid),np.std(mid),np.mean(gaps)*100,*covers]
rows=[]
for f in range(fstart,fend+1):
    s.frame_set(f);dg=bpy.context.evaluated_depsgraph_get()
    m=bpy.data.objects['Cascade'].evaluated_get(dg).data
    v=np.empty((len(m.vertices),3),'f');m.vertices.foreach_get('co',v.ravel())
    row=[f,(f-1)/24,*score(v*100)]
    rows.append(row)
    if f%12==0:print('CROSS',np.round(row,3),flush=True)
D=np.asarray(rows)
keys='frame,sec,active_slices,median_width_mm,width_sd_across_height_mm,center_mm,center_sd_across_height_mm,separate_limb_pct,mid_copper_wet_pct,lower_copper_wet_pct'
np.savetxt(root/'check'/(tag+'_cross.csv'),D,fmt='%.5f',delimiter=',',header=keys,comments='')
def measure(d):
    report=dict(zip(keys.split(',')[2:],np.nanmean(d[:,2:],axis=0).round(3).tolist()))
    report['center_sd_in_time_mm']=float(np.nanstd(d[:,5]).round(3))
    report['width_sd_in_time_mm']=float(np.nanstd(d[:,3]).round(3))
    report['frames_with_limb']=int(np.count_nonzero(d[:,7]>0))
    return report
out={str(n):measure(D[-n:]) for n in [72,96,120]}
(root/'check'/(tag+'_cross.json')).write_text(json.dumps(out,indent=2)+'\n')
print('METRICS',tag,out,flush=True)
