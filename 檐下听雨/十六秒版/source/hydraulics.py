"""Sub-grid flow for wetting the chain. Main stream uses flow.cpp; both clocks run at the same rate."""
import numpy as np
from math import sin,cos,pi,sqrt
def ramp(x,a,b):
    u=np.clip((x-a)/(b-a),0,1)
    return u*u*(3-2*u)
fps=24;sub=9
clock=np.arange(16*fps*sub)/(fps*sub)
dt=.0018
# The first trickle wets the metal long before the collector runs over.
roof=(.54*ramp(clock,4.58,5.35)+5.14*ramp(clock,5.10,6.71)+6.84*ramp(clock,6.10,8.27)+6.75*ramp(clock,7.63,9.39))
roof*=1+.182*np.sin(10.81*clock)+.121*np.sin(16.31*clock+1.3)+.062*np.cos(24.1*clock)
flux=np.zeros((3,len(clock)))
stored=np.zeros_like(flux)
q_in=roof.copy()
for i,tau in enumerate([.047,.063,.065]):
    k=2-i
    for j in range(1,len(clock)):
        held=stored[k,j-1]+q_in[j]*dt
        q=max(0,held-[.015,.025,.048][i])/tau
        flux[k,j]=q;stored[k,j]=held-q*dt
    delay=[.347,.361,0][i]
    q_in=np.interp(clock-delay,clock,flux[k])
def film(t,k):return np.interp(t,clock,flux[k])
raw=np.genfromtxt('cache/ledger.csv',delimiter=',',names=True)
time=raw['seconds']
volume=3.85**3/1000
def runoff(field):
    sampled=np.diff(raw[field],prepend=0)*volume/(dt*sub)
    ker=np.array([1.,2.,3.,4.,3.,2.,1.])/16
    return np.convolve(np.pad(sampled,(3,3),mode='edge'),ker,mode='valid')
discharge=[runoff(field) for field in ['low_out','mid_out','upper_out']]
impact=runoff('basin_n')
def outlet(t,k):return np.interp(t,time,discharge[k],left=0.)
def deposition(t):return np.interp(t,time,impact,left=0.)
if __name__=='__main__':
    x=np.arange(384)/24
    audit=raw['total_in']-raw['moving_n']-raw['basin_n']-raw['bound_n']-raw['upper_stored']-raw['mid_stored']-raw['low_stored']
    assert np.all(audit==0),audit.max()
    print('chamber balances')
    for k in ['upper','mid','low']:
        assert np.all(raw[k+'_in']-raw[k+'_out']==raw[k+'_stored'])
        print(k,'max wet volume',round(np.max(raw[k+'_stored']*volume),3),'ml')
    r=np.column_stack([1+np.arange(384),x,np.interp(x,clock,roof),*[film(x,k) for k in [2,1,0]],np.interp(x,time,raw['inlet_ml_s'],left=0),*[outlet(x,k) for k in [2,1,0]],deposition(x)])
    np.savetxt('check/discharge.csv',r,fmt='%.3f',delimiter=',',header='frame,seconds,film_source,film_upper,film_mid,film_lower,main_source,main_upper,main_mid,main_lower,basin',comments='')
    print(r[119::6].round(2))
