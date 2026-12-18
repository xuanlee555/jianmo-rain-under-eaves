import numpy as np,sys,json
from canopy import cam,project,norm
from pathlib import Path
def stats(name):
 report={}
 for i in range(3):
    origin=cam[0,1+i]
    rest=np.load(f'cache/rest{i}.npz')
    b=rest['points'][:,:,:3];v=rest['leaves'].reshape(-1,4,3)[:,2]
    ar=np.load(f'cache/{name}/poses{i}.npz')
    f=ar['frames'];q=ar['joints'];tips=ar['tips']
    old=[];new=[];st=[];lo=[];ln=[];ls=[]
    for k,fr in enumerate(f-1):
        c=cam[fr,0];m=c@origin
        old.append(project(b,c@cam[fr,i+1]));new.append(project(q[k],m));st.append(project(b,m))
        lo.append(project(v,c@cam[fr,i+1]));ln.append(project(tips[k],m));ls.append(project(v,m))
    u=np.array(new)-st;u0=np.array(old)-st
    d=np.array(ln)-ls;d0=np.array(lo)-ls
    seen=project(v,cam[123,0]@origin);vis=(seen[:,0]>10)&(seen[:,0]<653)&(seen[:,1]>0)&(seen[:,1]<472)
    if not np.count_nonzero(vis):continue
    report[i]={}
    for a,z in [(5,7),(8,11)]:
        key=f'{a}-{z}';tm=((f-1)>=a*24)&((f-1)<z*24)
        area={}
        for label,r,m in [('old',d0,u0),('new',d,u)]:
            wave=r[tm][:,vis];amp=np.percentile(norm(wave.max(0)-wave.min(0)),[10,50,90,99,100]);vel=np.percentile(norm(np.diff(wave,axis=0)),[50,90,99,100])
            region={'leaf_range_px':amp.tolist(),'leaf_step_px':vel.tolist()}
            if not i:
                x=np.array(st)[tm,210,4];w=m[tm,210,4]
                region['fork_xy']=x[0].tolist();region['fork_range_px']=np.ptp(w,axis=0).tolist()
                region['scaffold_tip_range_px']=np.ptp(m[tm,210,-1],axis=0).tolist()
            area[label]=region
        report[i][key]=area
        print(name,i,key,'leaf tips',np.round(area['new']['leaf_range_px'],2),'max step',np.round(area['new']['leaf_step_px'],2),'main branch swing',np.round(area['new'].get('scaffold_tip_range_px',[0]),2))
    if not i:print('fork',report[0]['5-7']['old']['fork_xy'],report[0]['5-7']['old']['fork_range_px'],'new',report[0]['5-7']['new']['fork_range_px'])
 Path('check/'+name+'_motion.json').write_text(json.dumps(report,indent=2))
for x in sys.argv[1:]:stats(x)
