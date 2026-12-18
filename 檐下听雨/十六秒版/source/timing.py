"""Measure progressive water buildup. The impulse ledger is discrete particle accounting in model units."""
import csv,numpy as np,json
from pathlib import Path
from hydraulics import clock,film,outlet,deposition
from water import drops,drip,imp,ripples
root=Path(__file__).resolve().parent.parent
L=np.genfromtxt(root/'cache/ledger.csv',delimiter=',',names=True)
D=np.genfromtxt(root/'check/flow.csv',delimiter=',',names=True)
mass=L['total_in']-L['moving_n']-L['basin_n']-L['bound_n']
for name in ('upper','mid','low'):
    assert np.array_equal(L[name+'_stored'],L[name+'_in']-L[name+'_out'])
    mass-=L[name+'_stored']
assert np.max(abs(mass))==0
info={'particle_balance_max_error':int(max(abs(mass))),'particle_total_in':int(L['total_in'][-1]),'solver_dt':.0018,'substeps':9,'fps':24}
for i,name in enumerate(['upper','mid','lower']):
    k=2-i
    lag=[.231,.231,.04][i]
    wet=film(clock-lag,k)
    a=D[name+'_min_bin'];b=D[name]
    info[name]={('film_across_gap' if k else 'film_at_last_link'):round(float(clock[np.flatnonzero(wet>.2)[0]]),3),'first_3d_particle':float(D['second'][b>0][0]),'all_6mm_slices_wet_first':float(D['second'][np.flatnonzero(a>0)[0]]),'all_6mm_slices_wet_sustained':float(D['second'][np.flatnonzero(a<=0)[-1]+1])}
level=deposition(clock);tail=np.median(level[-216:])
info['basin_median_last_second']=round(float(tail),2)
for q in [.15,.5,.75,.90]:
    idx=np.flatnonzero(level<q*tail)
    if idx[-1]+1<len(clock):
        info[f'basin_sustained_above_{round(q*100)}pct']=round(float(clock[idx[-1]+1]),3)
info['first_drop_contact_s']=float(drops[0][0]+5.5+drip(0,0,drops[0][0])[3])
info['avg_density_stable_window']=float(np.mean(D['lower'][D['second']>11.4]))
print(json.dumps(info,indent=2))
(root/'check'/'汇水实测.json').write_text(json.dumps(info,indent=2)+'\n')
