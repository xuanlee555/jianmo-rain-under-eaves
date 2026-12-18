"""48k stereo Foley synthesized from falling-water contact times. All seeds are local."""
import numpy as np
from scipy.signal import butter,sosfilt,fftconvolve
from scipy.ndimage import gaussian_filter1d
from scipy.io import wavfile
from hydraulics import film,outlet,deposition
from water import weather,packets,drops,drip,crashes,ripples,smooth,imp
from pathlib import Path
import soundfile as sf
root=Path(__file__).resolve().parent.parent
sr=48000;N=16*sr
T=np.arange(N)/sr-5.5
clock=T+5.5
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
 t=np.arange(-6,12,1/hz)
 return np.interp(T,t,G.normal(size=len(t)))
def stereo(lo,hi,mid=.53):
 base=band(N,lo,hi)[:,None]
 return base*mid+np.stack([band(N,lo,hi),band(N,lo,hi)],1)*np.sqrt(1-mid*mid)
stems={}
def stem(label):
    canvas=np.zeros((N,2))
    stems[label]=canvas
    return canvas
out=stem('01_风与檐下空气')
def add(x,t0,pan,amount):
 i=int((t0+5.5)*sr)
 for ch,k in enumerate([-1,1]):
    idx=i-int(k*pan*.00023*sr)
    a=max(idx,0);b=min(idx+len(x),N)
    if b>a:out[a:b,ch]+=x[a-idx:b-idx]*amount*np.sqrt(.5+.48*pan*k)
def bloom(t,at,width):return np.exp(-((t-at)/width)**2)
def panfield(x,p):
    return x*np.sqrt(np.stack([1-.86*p,1+.86*p],axis=-1))
# A diffuse air bed and individual rustles follow the gusts, independent of the water.
air=.0016+.00052*moving_noise(1.6)
wind=.22*bloom(clock,1.52,.53)+.18*bloom(clock,3.4,.67)+bloom(clock,5.87,.39)+.65*bloom(clock,8.82,.51)
wind+=.34*bloom(clock,11.83,.49)+.54*bloom(clock,13.24,.44)+.32*bloom(clock,13.78,.38)+.41*bloom(clock,14.52,.53)+.23*bloom(clock,15.62,.5)
canopy=np.interp(clock,np.arange(0,16.02,.01),[weather(t-5.5) for t in np.arange(0,16.02,.01)])
pan=-.7+.38*soft(clock,1.15,1.97)+.97*soft(clock,5.41,6.21)-.94*soft(clock,8.14,9.34)+.47*soft(clock,11.31,12.5)-.6*soft(clock,12.89,13.75)+.39*soft(clock,14.,14.89)
airpulse=np.clip(1+.16*moving_noise(8)+.075*moving_noise(26),.51,1.48)
for lo,hi,gain,mid in [(56,137,.0125,.96),(116,362,.0131,.87),(329,877,.0093,.625),(871,2137,.0061,.45),(2360,5580,.0047,.33),(4950,10130,.0023,.12)]:
    out+=panfield(stereo(lo,hi,mid)*((air*.66+gain*wind)*airpulse)[:,None],pan)
# Quiet stone courtyard. Low bed remains through the brief lull after the track stops.
prior=np.load(root/'cache/start.npz')
upper=np.clip(outlet(clock,2)/2010,0,1.09)
middle=np.clip(outlet(clock,1)/1630,0,1.1)
last=np.clip(outlet(clock,0)/1340,0,1.06)
flow=.51*upper+.32*middle+.17*last
wet=(.41*film(clock,2)+.37*film(clock,1)+.22*film(clock,0))/18.25
storm=.19*soft(clock,3.61,5.44)+.45*soft(clock,5.55,8.53)+.36*soft(clock,8.31,11.10)+.43*canopy
roof=.067*wet+.96*flow**.73
lull=1-.208*bloom(clock,5.227,.45)
sprinkle=soft(clock,1.64,3.83)*lull
bins=np.linspace(-5.5,10.5,1601)
count=np.histogram(imp[:,0],bins)[0].astype('d')
local=np.interp(T,bins[:-1]+.005,gaussian_filter1d(count,5.4))
arrival=np.minimum(1.19,(local/83)**.81)
out=stem('02_远庭瓦雨')
swell=np.maximum(.36,1+moving_noise(4.7)*.075+moving_noise(17)*.062)
for lo,hi,gain,coherence in [(74,270,.24,.74),(216,764,.54,.41),(676,2410,.64,.31),(2380,4820,.47,.27),(4740,10600,.26,.17),(9720,15500,.086,.11)]:
    out+=stereo(lo,hi,coherence)*((.00069+.00845*sprinkle+.0167*storm+.0035*soft(T,4.2,5.73))*swell*gain)[:,None]*np.array([1.13,.87])
out=stem('03_近处水柱')
# Low structure of the turbulent core. There is a small pressure pulse after 9 s.
surge=.26*bloom(clock,11.81,.231)+.40*bloom(clock,12.64,.362)+.46*bloom(clock,13.75,.274)+.38*bloom(clock,14.77,.39)+.14*bloom(clock,15.69,.259)
for lo,hi,gain in [(81,212,.41),(214,430,.52),(392,871,.70),(769,1611,.73),(1440,3310,.59),(3100,6310,.33),(5780,12720,.16)]:
    eddy=np.clip(1+.16*moving_noise(32)+.095*moving_noise(11)+.093*moving_noise(94),.30,1.7)
    envelope=(.0008*sprinkle+.0109*roof+.0237*arrival+.008*surge)*gain*eddy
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
            add(np.sin(2*np.pi*ring*t)*np.exp(-t/(.024/(1+.24*i)))*soft(t,0,.00039),t0+.0009,pan,amp*gain*.623)
    else:
        bubble(t0+.003,amp*1.08,1000/sz*u(.78,1.24),pan,.0065*sz,u(.09,.26))
        bubble(t0+u(.007,.014),amp*.52,1930/sz*u(.71,1.33),pan,.0045*sz,.33)
    for i in range(4):
        bubble(t0+u(.001,.029),amp*u(.09,.25),u(1510,3710)/sz,pan+u(-.054,.054),u(.0018,.005),u(.018,.21))
out=stem('04_铜盏和单滴')
for k,starts in enumerate(drops):
    for j,start in enumerate(starts):
        x,y,r,stop=drip(k,j,start)
        t=start+stop
        if k:t-=.058
        if t>10.5:continue
        tick(t,(.252 if start==-5.255 else .184)*(r/3)**.71*(.55 if k else 1.)*(1-.67*smooth(t,2.12,3.98)),.32+x/360,r/3,k)
for t,x,y,amount in ripples:
    if amount<2 and -3.84<t<10.5:
        tick(t,u(.022,.076)*amount,np.clip(.33+x/226,-.88,.91),u(.53,.98))
# Individual distant drops strike slate, stone, and leaves across the stereo field.
out=stems["02_远庭瓦雨"]
grain=band(N,1500,10100)
for j in range(6570):
    t0=u(-4.04,10.52)
    if u(0,1)>.172*smooth(t0,-3.92,-1.55)+.141*smooth(t0,-1.66,.08)+.612*smooth(t0,.06,2.97):continue
    tt=tm[:900];idx=G.integers(0,N-len(tt));p=u(-.94,.94)
    amp=u(.008,.046)*u(.2,1.)**2
    add(grain[idx:idx+len(tt)]*np.exp(-tt/u(.0011,.0058))*soft(tt,0,.00031),t0,p,amp)
    if j%4==0:bubble(t0+.001,amp*1.22,u(990,4650),p,u(.001,.005),.084)
# Individual ticks on damp tile and soft irregular impacts in the leaves.
for i in range(707):
    t0=u(-4.0,10.51)
    p=u(-.94,-.16) if i%3 else u(.43,.95)
    if u(0,1)>(.42*smooth(t0,-3.91,-1.83)+.14*smooth(t0,-1.28,.26)+.38*smooth(t0,.32,2.56)):continue
    amp=u(.008,.055)*(1-.54*smooth(t0,.36,2.51))
    hz=u(1640,3650)
    decay=u(.0021,.0072)
    bubble(t0,.91*amp,hz,p,decay,.073)
    bubble(t0+.0013,.54*amp,hz*u(.45,.83),p,decay*1.3,.022)
# A brief change in the wind is felt in the left canopy before the roof pours.
out=stems['01_风与檐下空气']
for i in range(885):
    t0=u(-4.62,10.61)
    lf=bloom(t0,.364,.47)+.42*bloom(t0,-3.95,.388)+.72*bloom(t0,3.38,.49)
    lf+=.46*bloom(t0,6.33,.49)+.61*bloom(t0,7.83,.44)+.45*bloom(t0,9.04,.53)+.27*bloom(t0,10.13,.51)
    if lf<.03:continue
    x=tm[:2600]
    texture=band(len(x),1431,8410)
    add(texture*np.exp(-x/u(.009,.017))*soft(x,0,.007),t0,u(-.88,.15),u(.002,.013)*lf)
out=stem('05_入钵细响')
# Intermittent streams and bubble trains at the measured impact patch
for j in range(20720):
    t0=u(.96,10.55)
    ii=min(N-1,int((t0+5.50)*sr))
    if G.random()>.162*last[ii]+.75*arrival[ii]:continue
    f0=np.exp(u(np.log(335),np.log(4320)))
    a0=u(.010,.075)*(.65+.35*np.exp(-((f0-1470)/1130)**2))
    p=u(.055,.58)
    bubble(t0,a0,f0,p,u(.0019,.0067),u(-.035,.19))
for T0,x,y,q in crashes:
    if T0<10.5 and q>.035:tick(T0+u(-.023,.023),u(.041,.123)*q,.28+x/600,u(.8,1.44))
    for i in range(int(.42+q*5.3)):
        bubble(T0+u(0,.063),u(.027,.124)*q,u(271,1200),.31+x/710,u(.002,.008),u(-.08,.17))
# Point sources in the falling plume. Stagger low gurgles against the higher metal-wall ticks.
for j in range(667):
    t0=u(1.43,10.59)
    if u(0,1)>.67*arrival[min(N-1,int((t0+5.5)*sr))]:continue
    f0=u(349,1320)
    a0=u(.049,.161)
    p=u(.18,.47)
    for n in range(G.integers(2,7)):
        bubble(t0,a0,f0,p,u(.0026,.0073),u(.03,.29))
        t0+=u(.002,.012)
        a0*=u(.66,.96)
        f0*=u(.83,1.41)
# The opening drop and its brief recoil. The second audible impulse is a much smaller splash.
out=stems['04_铜盏和单滴']

bubble(-4.70+.009,.119,493,.21,.017,.222)
bubble(-4.70+.002,.124,317,.21,.009,.055)
bubble(-4.70+.019,.041,1540,.12,.012,.273)
bubble(-4.70+.026,.026,831,.25,.007,.069)
add(band(1820,365,3970)*np.exp(-tm[:1820]/.009)*soft(tm[:1820],0,.00056),-4.7,.21,.053)
bubble(-4.70+.029,.047,1067,.22,.011,.32)
bubble(-4.70+.246,.016,1084,.22,.004,.18)
# Subdued ceramic resonance as the inlet wakes, and a pair of scattering splashes.
# Quiet chain-link details before the cup bore carries a jet.
for k in (2,1,0):
    for j in range(181):
        t0=u(-.16,10.54)
        i=min(N-1,int((t0+5.5)*sr))
        a=.013*soft(t0,.024+.49*(2-k),1.37+.44*(2-k))+.016*flow[i]
        if a>.001:
            bubble(t0,a*u(.34,1.12),u(1115,3942),.25+.15*k,u(.0019,.0064),u(.031,.13))
for start,amt in [(1.388,.014),(1.82,.019),(2.106,.021),(2.55,.022),(2.906,.024),(3.35,.028),(3.86,.034),(4.32,.043),(4.66,.039),(5.34,.055),(6.68,.054),(7.59,.036),(8.52,.044),(9.85,.041)] :
    for j in range(7):
        bubble(start+j*u(.004,.022),amt*u(.3,1),u(270,1660),u(.24,.6),u(.004,.013),u(.01,.139))
# The short falling slugs hit the basin with delays from the ballistic solver.
for t0,duration,weight in packets:
    for k in range(3):
        bubble(t0-5.5+.383+u(-.005,.026),(.034+duration*.27)*weight,u(776,1572),u(.17,.38),u(.003,.007),u(.07,.17))
# Stereo impulse response under an open stone eave, asymmetric early image and short diffuse tail.
# The left channel retains the high eaves wash. A wider low-frequency strike
# sits right of centre when the outboard spill actually hits the stone basin.
sides=imp[np.abs(imp[:,1])>37]
swept=np.histogram(sides[:,0],bins)[0].astype(float)
out=stems['05_入钵细响']
pulse=np.clip(np.interp(T,bins[:-1],gaussian_filter1d(swept,3.0))/15,0,1)
pulse=(pulse*.36+.56*surge+.24*arrival)*soft(clock,9.82,11.52)
out+=(stereo(96,363,.86)*.032+stereo(335,813,.8)*.017+stereo(1903,3769,.58)*.009)*pulse[:,None]*np.array([.82,1.08])
for i in range(143):
    t0=G.normal([6.18,7.76,8.99,10.06][i%4],.292)
    bubble(t0,u(.024,.106),u(213,870),u(.045,.61),u(.004,.013),.105)
stems['02_远庭瓦雨']*=1-.094*surge[:,None]
stems['03_近处水柱']*=(1-.05*bloom(clock,11.27,.26)+.041*canopy)[:,None]
oldair=prior['01_风与檐下空气']/1.73
r=soft(clock[:len(oldair)],10.05,10.60)[:,None]
stems['01_风与檐下空气'][:len(oldair)]=oldair*(1-r)+r*stems['01_风与檐下空气'][:len(oldair)]
# Resolve the soft close strike and the wider curtain as different layers.
# Brief offsets in the wash follow the canopy gusts, rather than looping a bed.
rain_swells=(.08*bloom(clock,11.96,.41)-.085*bloom(clock,12.51,.27)+.113*bloom(clock,13.33,.47)-.06*bloom(clock,14.08,.38)+.06*bloom(clock,15.46,.43))
stems['02_远庭瓦雨']*=(1+rain_swells)[:,None]
stems['03_近处水柱']*=(1-.109*bloom(clock,12.53,.256)+.073*bloom(clock,13.86,.28)-.114*bloom(clock,14.92,.27))[:,None]
stems['05_入钵细响']*=(1+.076*bloom(clock,12.01,.32)-.145*bloom(clock,12.78,.41)+.055*bloom(clock,14.52,.27)-.16*bloom(clock,15.12,.23))[:,None]
stems['01_风与檐下空气']*=(1+.51*bloom(clock,13.21,.55)+.30*bloom(clock,15.37,.44))[:,None]
out=stems['04_铜盏和单滴']
# Droplets from the lower rolled seams: reuse the 3D onset and fall equations.
for j in range(130):
    k=j%3
    onset=4.34+j*.092+.11*np.sin(j*12.46)
    dist=98 if k else 148
    delay=(np.sqrt(151**2+2*(9810*.3888**2)*dist)-151)/(9810*.3888**2)
    if 5.7<onset+delay<10.41 and j%5 in (1,3):
        tick(onset+delay,u(.045,.108),u(.07,.62),u(.52,1.02),k)
dry=sum(stems.values())
out=stem('06_石阶早反射')
for ch in (0,1):
    tt=np.arange(round(.784*sr))/sr
    ir=band(len(tt),187,6250)*np.exp(-tt/.149)*soft(tt,.021,.044)
    ir=ir/np.sqrt((ir*ir).sum())*.237
    for dt,w in [(.007,.068),(.016,-.065),(.028,.086),(.049,-.059),(.071,.04),(.094,-.026)]:
        ir[round((dt+u(-.0015,.0015))*sr)]+=w
    out[:,ch]+=fftconvolve(dry[:,ch]*.57+dry[:,1-ch]*.43,ir)[:N]
# Match all stems through the same bus. Their sum reconstructs the PCM master.
edge=soft(clock,0,.036)[:,None]*soft(clock,16,15.807)[:,None]
tracks={k:filt(v,61,15800)*edge*1.98 for k,v in stems.items()}
mix=sum(tracks.values())
gain=.872*np.tanh(mix)/(mix+1e-14)
# Retain the original isolated opening and the old wind until the extended take.
bus={k:x*gain for k,x in tracks.items()}
for k in bus:
    prev=prior[k]
    a,b=(10.06,10.59) if k.startswith('01') else (5.22,5.941)
    r=soft(clock[:len(prev)],a,b)[:,None]
    bus[k][:len(prev)]=(1-r)*prev+bus[k][:len(prev)]*r
out=sum(bus.values())

(root/'声部').mkdir(exist_ok=True)
for k,x in bus.items():
    sf.write(root/'声部'/(k+'.wav'),x,sr,subtype='PCM_24')
print('rms',np.round(20*np.log10(np.sqrt((out.reshape(32,-1,2)**2).mean(axis=(1,2)))),2))
print('peak',20*np.log10(np.max(np.abs(out))),'correlation',np.corrcoef(out.T)[0,1])
sf.write(root/'檐下听雨.wav',out,sr,subtype='PCM_24')
