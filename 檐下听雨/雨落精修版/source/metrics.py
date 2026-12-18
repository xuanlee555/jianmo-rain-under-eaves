"""Measure stages from the particle ledger and the actual incident / overflow clocks."""
from pathlib import Path
import numpy as np,json,sys,os
from scipy.ndimage import gaussian_filter1d
from timeline import *
from basin import branch,data
from canopy import cam,project,norm
def earliest(mask,run=1):
    runs=np.convolve(mask.astype('i'),np.ones(run,dtype='i'),'valid')
    where=np.flatnonzero(runs>=run)
    return int(where[0]) if len(where) else None
def beat(clock,idx):
    if idx is None or idx>=len(clock):return None
    return {'time':round(float(clock[idx]),4),'frame':int(round(float(clock[idx])*24))+1}
def sustained(clock,values,fraction):
    last=np.median(values[-24:])
    under=np.flatnonzero(values<last*fraction)
    return beat(clock,int(under[-1]+1)) if len(under) else beat(clock,0)
def water_timing():
    sep,sub,pace,gain,*bores=np.loadtxt(branch/'settings.txt')
    L=np.genfromtxt(branch/'ledger.csv',names=True,delimiter=',')
    assert len(L)==288 and L['frame'][-1]==504
    err=L['input_n']-L['landed_n']-L['escaped_n']-L['active_n']
    assert np.max(abs(err))==0
    imp=np.load(branch/'projectedHits.npy')
    t=L['second']
    Q=gaussian_filter1d(np.diff(L['landed_n'],prepend=0)*sep**3/1000*fps/pace,4,mode='reflect')
    book=dict(pace=pace,mm_step=sep,substeps=int(sub),step_seconds=pace/(sub*24),
              throat_diameters_mm=np.round(np.array(bores[::-1])*2,4).tolist(),source_points=int(L['input_n'][-1]),
              count_balance_error=int(abs(err).max()),boundary_exits=int(L['escaped_n'][-1]),terminal_crossings=int(L['landed_n'][-1]),
              hits_in_stone=len(imp),in_flight_at_cut=int(L['active_n'][-1]),
              first_contacts=[dict(time=d['t'],frame=int(round(d['t']*fps))+1,r_mm=d['r'],release=round(d['release'],4),x=round(d['x'],3),y=round(d['y'],3)) for d in drops[:4]],
              earliest_distant_streak=round(min(tt-732/speed for tt,x,y,speed,*_ in rain),4),first_pool_rain=rain_hits[0][0],
              full_shower=15.34,reference_flux_ml_s=round(float(np.median(Q[-24:])),3),
              stage_by_last_second={str(f):sustained(t,Q,f) for f in [.50,.55,.60,.65,.70,.75,.8]},
              basin_peak_mm=round(float(data()['level'].max()),3),final_basin_mm=round(float(data()['level'][-1]),3))
    report=[]
    for k,name in enumerate(('upper','mid','low')):
        z=L[name+'_n']*sep**3/1000
        exterior=L[name+'_outer']*sep**3/1000
        core=gaussian_filter1d(np.diff(L[name+'_core'],prepend=0)*sep**3/1000*fps/pace,2.77)
        side=gaussian_filter1d(np.diff(L[name+'_spill'],prepend=0)*sep**3/1000*fps/pace,2.77)
        clock=np.arange(0,21,1/240.)
        q=film(clock,2-k)
        book[name]=dict(early_film=beat(clock,earliest(q>.24)),core_20=beat(t,earliest(core>20,5)),
          core_250=beat(t,earliest(core>250,6)),core_500=beat(t,earliest(core>500,12)),
          wall_10ml=beat(t,earliest(exterior>10,4)),wall_15ml=beat(t,earliest(exterior>15,5)),
          wet_wall_over_10ml_sec=round(float(np.sum(exterior>10)/24),3),median_side_3s=round(float(np.median(side[-72:])),2),
          mad_core_percent=round(float(np.std(core[-96:])/np.mean(core[-96:])*100),2),max_fill_ml=round(float(z.max()),2))
        report.extend([core,side,z,exterior])
    W=np.genfromtxt(branch/'film.csv',names=True,delimiter=',')
    D=np.load(branch/'film.npz')
    for field in ['crest_mm','lip_mm','front_mm']:
        arr=W[field]
        book[field]=dict(first=beat(W['time'],earliest(arr>3,3)),min_last3=round(float(arr[-72:].min()),2),
           max_last3=round(float(arr[-72:].max()),2),median_last3=round(float(np.median(arr[-72:])),2))
    book['stone_drops']=len(D['drops'])
    title='frame,seconds,terminal_flux_ml_s,'+','.join(l+'_'+r for l in ('upper','mid','low') for r in ('center_ml_s','side_ml_s','inside_ml','outside_ml'))
    np.savetxt(branch/'flow_curves.csv',np.column_stack([L['frame'],t,Q,*report]),fmt='%.5f',header=title,comments='',delimiter=',')
    Path(branch/'timing.json').write_text(json.dumps(book,indent=2,ensure_ascii=False)+'\n')
    print(json.dumps(book,indent=1,ensure_ascii=False))
def wind_review():
    report=[]
    for i in range(3):
        pose=np.load(f'cache/wind/poses{i}.npz')
        rest=np.load(f'cache/rest{i}.npz')
        P=cam[-1,0]@cam[0,1+i]
        q=pose['joints'];b=rest['points'][:,:,:3]
        v=rest['leaves'].reshape(-1,4,3)[:,2]
        initial=project(v,P)
        ok=(initial[:,0]>0)&(initial[:,0]<1080)&(initial[:,1]>0)&(initial[:,1]<640)
        positions=pose['tips'][:,ok]
        rootid=int(np.argmax(np.linalg.norm(np.diff(b,axis=1),axis=2).sum(1)))
        d=np.max(norm(q[:,rootid,0]-q[0,rootid,0]))*100
        assert d<.002 and len(q)==504
        res=dict(tree=i,total_branches=int(len(b)),total_leaves=len(v),visible_anchor_count=int(ok.sum()),trunk_root_mm=float(d))
        if ok.any():
            offset=np.asarray([project(x,P) for x in positions])-initial[ok]
            seq=offset[224:];tail=offset[384:]
            speed=np.percentile(norm(np.diff(tail,axis=0)),90,axis=1)
            res.update(visible_median_span_px=round(float(np.median(norm(np.ptp(seq,axis=0)))),2),
                  last_five_s_median_px=round(float(np.median(norm(np.ptp(tail,axis=0)))),2),
                  last_five_s_speed_px=np.percentile(speed,[0,25,50,90,100]).round(4).tolist())
            assert speed.min()>0
        report.append(res)
    print(report)
    Path('check/树梢运动.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
if __name__=='__main__':water_timing();wind_review()
