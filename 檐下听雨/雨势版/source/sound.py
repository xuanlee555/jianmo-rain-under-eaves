"""48k stereo Foley synthesized from falling-water contact times. All seeds are local."""
import numpy as np
from scipy.signal import butter,sosfilt,fftconvolve
from scipy.ndimage import gaussian_filter1d
from scipy.io import wavfile
from water import drops,drip,crashes,ripples,smooth,imp
from pathlib import Path
import soundfile as sf
root=Path(__file__).resolve().parent.parent
sr=48000;N=8*sr
T=np.arange(N)/sr-3.5
G=np.random.default_rng(127)
u=G.uniform
def filt(x,lo,hi,order=2):
 return sosfilt(butter(order,[lo,hi],btype='bandpass',fs=sr,output='sos'),x,axis=0)
def band(n,lo,hi):
 x=filt(G.normal(size=n),lo,hi)
 return x/max(1.e-7,x.std())
def soft(t,start,end):
 q=np.clip((t-start)/(end-start),0,1)
 return q*q*(3-2*q)
def moving_noise(hz):
 t=np.arange(-5,6,1/hz)
 return np.interp(T,t,G.normal(size=len(t)))
def stereo(lo,hi,mid=.53):
 base=band(N,lo,hi)[:,None]
 return base*mid+np.stack([band(N,lo,hi),band(N,lo,hi)],1)*np.sqrt(1-mid*mid)
out=np.zeros((N,2))
def add(x,t0,pan,amount):
 i=int((t0+3.5)*sr)
 for ch,k in enumerate([-1,1]):
    idx=i-int(k*pan*.00023*sr)
    a=max(idx,0);b=min(idx+len(x),N)
    if b>a:out[a:b,ch]+=x[a-idx:b-idx]*amount*np.sqrt(.5+.48*pan*k)
# Diffuse air and low distant runoff. Sparse impulses begin over an already live wet ambience.
storm=soft(T,.68,2.92)
roof=soft(T,.97,2.48)
bins=np.linspace(-3.5,4.5,801)
count=np.histogram(imp[:,0],bins)[0].astype('d')
local=np.interp(T,bins[:-1]+.005,gaussian_filter1d(count,5.4))
arrival=np.minimum(1.26,(local/49)**.68)
swell=np.maximum(.36,1+moving_noise(4.7)*.075+moving_noise(17)*.062)
for lo,hi,gain,coherence in [(74,270,.20,.74),(216,764,.54,.41),(676,2410,.69,.31),(2380,4820,.51,.27),(4740,10600,.27,.17),(9720,15500,.094,.11)]:
    out+=stereo(lo,hi,coherence)*((.0027+.0096*soft(T,-2.04,-.68)+.014*storm+.005*soft(T,3.03,4.20))*swell*gain)[:,None]
# Close wet mid-band body follows the particle flux and the more gradual upstream flow.
for lo,hi,gain in [(102,348,.36),(325,880,.69),(762,1630,.83),(1370,3210,.63),(3100,6310,.37),(5780,12720,.18)]:
    eddy=np.clip(1+.16*moving_noise(32)+.095*moving_noise(11)+.093*moving_noise(94),.30,1.7)
    envelope=(.0006+.0015*soft(T,-2,-.74)+.012*roof+.022*arrival)*gain*eddy
    out+=stereo(lo,hi,.81)*envelope[:,None]*np.array([.81,1.12])
# Short impacts and random ensembles of bubbles. Bubble attack precedes the upward pitch glide.
tm=np.arange(round(.148*sr))/sr
def bubble(t0,amp,freq,pan,decay,glide):
    t=tm[:int(sr*decay*6)]
    angle=2*np.pi*freq*(t*(1+glide)-glide*.005*(1-np.exp(-t/.005)))
    add(np.sin(angle+u(-.6,.6))*np.exp(-t/decay)*(1-np.exp(-t/.00043)),t0,pan,amp)
def tick(t0,amp,pan,sz,cu=0):
    # surface break, a subdued inharmonic ring of the struck cup, and a damped splash
    t=tm[:int(.045*sr)]
    crunch=band(len(t),u(700,2000),u(5140,10800))*.67+band(len(t),210,1740)*.63
    add(crunch*np.exp(-t/.0039)*(1-np.exp(-t/.00018)),t0,pan,.49*amp)
    add(band(len(t),390,3210)*np.exp(-t/.012)*soft(t,0,.002),t0+.002,pan,.23*amp)
    if cu:
        for i,(hz,gain) in enumerate([(1081,.38),(1842,.24),(2980,.138),(4143,.074)]):
            t=tm[:int(.13*sr)]
            ring=hz*(1+.085*cu+u(-.006,.006))
            add(np.sin(2*np.pi*ring*t)*np.exp(-t/(.024/(1+.24*i)))*soft(t,0,.00039),t0+.0009,pan,amp*gain*.67)
    else:
        bubble(t0+.003,amp*1.08,1000/sz*u(.78,1.24),pan,.0065*sz,u(.09,.26))
        bubble(t0+u(.007,.014),amp*.52,1930/sz*u(.71,1.33),pan,.0045*sz,.33)
    for i in range(4):
        bubble(t0+u(.001,.029),amp*u(.09,.25),u(1510,3710)/sz,pan+u(-.054,.054),u(.0018,.005),u(.018,.21))
for k,starts in enumerate(drops):
    for j,start in enumerate(starts):
        x,y,r,stop=drip(k,j,start)
        t=start+stop
        if k:t-=.058
        if t>4.5:continue
        tick(t,(.295 if start==-3.22 else .25)*(r/3)**.71*(.66 if k else 1.)*(1-.57*smooth(t,1.58,2.7)),.32+x/360,r/3,k)
for t,x,y,amount in ripples:
    if amount<2 and -1.8<t<4.5:
        tick(t,u(.022,.076)*amount,np.clip(.33+x/226,-.88,.91),u(.53,.98))
# Individual distant drops strike slate, stone, and leaves across the stereo field.
grain=band(8*sr,1500,10100)
for j in range(3030):
    t0=u(-1.91,4.51)
    if u(0,1)>.22*smooth(t0,-1.91,-.74)+.74*smooth(t0,.78,3.9):continue
    tt=tm[:900];idx=G.integers(0,N-len(tt));p=u(-.94,.94)
    amp=u(.008,.046)*u(.2,1.)**2
    add(grain[idx:idx+len(tt)]*np.exp(-tt/u(.0011,.0058))*soft(tt,0,.00031),t0,p,amp)
    if j%4==0:bubble(t0+.001,amp*1.22,u(990,4650),p,u(.001,.005),.084)
# Intermittent streams and bubble trains at the measured impact patch
for j in range(8020):
    t0=u(.96,4.54)
    if G.random()>.25*smooth(t0,1.1,2.33)+.62*arrival[min(N-1,int((t0+3.50)*sr))]:continue
    f0=np.exp(u(np.log(335),np.log(4320)))
    a0=u(.010,.075)*(.65+.35*np.exp(-((f0-1470)/1130)**2))
    p=u(.055,.58)
    bubble(t0,a0,f0,p,u(.0019,.0067),u(-.035,.19))
for T0,x,y,q in crashes:
    if T0<4.5 and q>.035:tick(T0+u(-.023,.023),u(.041,.123)*q,.28+x/600,u(.8,1.44))
    for i in range(int(1+q*5)):
        bubble(T0+u(0,.063),u(.027,.124)*q,u(271,1200),.31+x/710,u(.002,.008),u(-.08,.17))
# Point sources in the falling plume. Stagger low gurgles against the higher metal-wall ticks.
for j in range(225):
    t0=u(1.43,4.59)
    if u(0,1)>.24+.72*smooth(t0,1.62,3.18):continue
    f0=u(349,1320)
    a0=u(.049,.161)
    p=u(.18,.47)
    for n in range(G.integers(2,7)):
        bubble(t0,a0,f0,p,u(.0026,.0073),u(.03,.29))
        t0+=u(.002,.012)
        a0*=u(.66,.96)
        f0*=u(.83,1.41)
# First cavity and the one rebound drop land at 0.96 and 1.21 seconds.
bubble(-2.54+.013,.094,497,.21,.015,.18)
bubble(-2.54+.027,.059,1108,.23,.009,.37)
bubble(-2.54+.249,.045,1432,.24,.006,.14)
# Early reflections under the eaves followed by a short diffuse outdoor tail
for ch in (0,1):
    tt=np.arange(round(.54*sr))/sr
    ir=band(len(tt),196,7460)*np.exp(-tt/.088)*soft(tt,.013,.024)
    ir=ir/np.sqrt((ir*ir).sum())*.217
    for dt,w in [(.009,.104),(.014,-.079),(.028,.063),(.041,-.048),(.06,.038)]:
        ir[round((dt+u(-.001,.001))*sr)]+=w
    out[:,ch]+=fftconvolve(out[:,ch]*.61+out[:,1-ch]*.39,ir)[:N]
out=filt(out,81,15500)
out*=soft(T,-3.5,-3.47)[:,None]*soft(T,4.50,4.423)[:,None]
out=np.tanh(out*1.85)*.856
print('rms',np.round(20*np.log10(np.sqrt((out.reshape(16,-1,2)**2).mean(axis=(1,2)))),2))
print('peak',20*np.log10(np.max(np.abs(out))),'correlation',np.corrcoef(out.T)[0,1])
sf.write(root/'檐下听雨.wav',out,sr,subtype='PCM_24')
