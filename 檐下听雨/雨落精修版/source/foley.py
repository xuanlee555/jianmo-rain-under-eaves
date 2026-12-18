"""Recorded on the action clock, 48 kHz stereo. All sources and impulse responses are made locally."""
from timeline import *
from basin import branch,case,data
from pathlib import Path
import numpy as np,soundfile as sf,sys,json,os
from scipy.signal import sosfilt,butter,fftconvolve,resample_poly
from scipy.ndimage import gaussian_filter1d as blur
from functools import lru_cache
sr=48000
short=bool(os.getenv('INTRO',''))
seconds=7.25 if short else duration
N=round(sr*seconds)
t=np.arange(N)/sr
timebase=np.arange(0,duration+.100,.004)
NAMES=['檐下空气与枝叶','远庭屋瓦','斜雨与汇水','挂水与铜盏','单滴与石钵回声','穿链与杯壁','水股入钵','碎泡与回落','近沿漫滴','石庭空间']
tracks={}
def open_track(i):
    global out,rng,u
    key=f'{i:02d}_'+NAMES[i-1]
    if key not in tracks:tracks[key]=np.zeros((N,2),'d')
    out=tracks[key];rng=np.random.default_rng(1172+i*661);u=rng.uniform
def filt(y,lo,hi,n=2):
    return sosfilt(butter(n,[lo,hi],fs=sr,btype='bandpass',output='sos'),y,axis=0)
def noise(n,lo,hi):
    z=filt(rng.normal(size=n),lo,hi)
    return z/max(z.std(),1.e-9)
def mono_layer(lo,hi,coh):
    center=noise(N,lo,hi)[:,None]
    return center*np.sqrt(coh)+np.column_stack([noise(N,lo,hi),noise(N,lo,hi)])*np.sqrt(1-coh)
def addwave(sig,when,amount,pan=.0):
    # Short interaural delay. Early reflections have a separate direction and arrival time.
    i=int(round(when*sr))
    if i>=N or i+len(sig)<=0:return
    p=max(-1,min(1,pan))
    for k,side in ((0,-1),(1,1)):
        offset=i-int(round(p*side*.000133*sr))
        a=max(offset,0);b=min(N,offset+len(sig))
        if a<b:out[a:b,k]+=sig[a-offset:b-offset]*(amount*math.sqrt(.5+side*.358*p))
def wash(lo,hi,coh,lvl,bal=0):
    stereo=mono_layer(lo,hi,coh)
    out[:]+=stereo*lvl[:,None]*[math.sqrt(1-.52*bal),math.sqrt(1+.52*bal)]
def flicker(hz=4):
    x=np.arange(-1,seconds+1,1/hz)
    return np.interp(t,x,rng.standard_normal(len(x)))
def control(y):return np.interp(t,timebase,y)
def curve(fun):return control([fun(x) for x in timebase])
def bell(x,c,w):return np.exp(-np.square((x-c)/w))
clock=np.arange(round(.82*sr))/sr
@lru_cache(64)
def air_sample(lo,hi):
    g=np.random.default_rng(lo+hi*3)
    y=filt(g.normal(size=sr*3),lo,hi)
    return y/y.std()
def soft_air(when,amount,lo,hi,attack,decay,pan,grain=0):
    if when>=seconds:return
    a=clock[:min(len(clock),round(sr*decay*6))]
    n=len(a);pool=air_sample(lo,hi)
    i=rng.integers(0,len(pool)-n)
    env=np.exp(-a/decay)*(1-np.exp(-a/attack))**1.22
    if grain:env*=.9+.23*np.sin(2*pi*grain*a+1.09)+.11*np.cos(2*pi*grain*.39*a)
    addwave(pool[i:i+n]*env,when,amount,pan)
def droplet(when,amplitude,freq,decay,glide,pan,attack=.00039,bend=.0043,tail=0.):
    if when>=seconds:return
    x=clock[:min(len(clock),int(sr*decay*6.91))]
    phase=twopi*freq*((1+glide)*x-glide*bend*(1-np.exp(-x/bend)))+u(-.38,.38)
    env=(1-np.exp(-x/attack))*np.exp(-x/decay)
    src=np.sin(phase)
    if tail:
        src+=tail*np.sin(1.839*phase+.7)*np.exp(-x/(decay*.81))+.34*tail*np.sin(2.521*phase)
    addwave(src*env,when,amplitude,pan)
def ricochet(when,amp,pan,f0,n):
    for j in range(n):
        f=min(7490,max(315,f0*2**u(-.58,1.35)))
        droplet(when+u(0,.008),amp*u(.31,1.0),f,u(.0014,.0042),u(-.025,.29),pan+u(-.056,.056),u(.00018,.00056),.0026)
        when+=u(.0011,.0049)
        amp*=u(.79,1.04)
def brass(when,amp,pan,k=0,loading=0):
    # Inharmonic short pairs. Water damps both decay and the upper modes of the copper wall.
    for j,(hz,amount,decay) in enumerate([(718,.28,.067),(1372,.49,.061),(2217,.33,.038),(3171,.22,.029),(4121,.099,.017),(5590,.058,.012)]):
        f=hz*(1-.037*k-.053*loading+u(-.004,.004))
        tau=decay*(1-.56*loading)*.59
        droplet(when+.00034*j,amp*amount,f,tau,.0011,pan,.0019+.00014*j,.0046)
        if j<3:droplet(when+.00041*j+.002,amp*amount*.34,f*1.012,tau*.83,-.001,pan-.075,.00167,.0048)

def later_drop(when,amplitude,hz,p):
    tau=u(.0047,.0098);rise=u(.089,.358);delay=u(.0039,.0098)
    a=amplitude*(.84-.28*smooth(when,8.21,11.2))
    # A glancing wet contact, with a short surface hiss spread in time and a brighter splash.
    soft_air(when-.00076,a*.071,1622,10133,.00046,.0044,p)
    soft_air(when+.00042,a*.148,527,5760,.00156,.0073,p-.023)
    soft_air(when+.0036,a*.106,437,3070,.0036,.0167,p+.013,218)
    soft_air(when+.0098,a*.048,1437,8120,.0057,.0248,p+.034,122)
    droplet(when+delay,a*.79,hz,tau,rise,p,u(.00096,.00231),.00619,.021)
    droplet(when+delay*u(.21,.87),a*.489,hz*u(.38,.914),tau*u(.68,1.47),u(.033,.23),p-.017,.00166,.0056)
    droplet(when+delay+u(.0031,.0171),a*u(.21,.51),hz*u(1.27,2.13),tau*.68,u(.074,.174),p+.04,.00049,.0033)
    ricochet(when+.005,a*.222,p,u(1526,2740),rng.integers(3,9))
    # Air in the stone vessel has a short, slightly detuned hollow resonance.
    droplet(when+.002,a*.245,u(188,256),.0163,.024,p-.027,.00238,.0082)
    droplet(when+.0057,a*.168,u(297,390),.025,.049,p+.021,.0034,.0135)
    for f,mag,dec in [(166,.067,.076),(288,.055,.082),(431,.043,.057),(731,.022,.053)]:
        droplet(when+.0097,a*mag,f*u(.948,1.043),dec,.017,p*.64,.011,.0106)

def water_close(d,pan):
    j=d['index'];t0=d['t'];strength=d['bounce']
    # Distinct, measured fall events. Tone, closure time and the secondary air-pocket train vary independently.
    main=[
      (.427,653,.0179,.758,.0092,.00354,.0142,.0217,.96),
      (.243,1449,.0087,.273,.0044,.00145,.0058,.0128,.43),
      (.337,1048,.0119,.518,.0065,.0024,.0081,.0192,.61),
      (.411,556,.0168,.621,.0103,.0033,.0118,.0262,1.17),
      (.252,1481,.0083,.40,.0056,.00163,.0062,.0111,.47)]
    a,hz,tau,g,delay,attack,bend,d2,shell=main[j]
    kind=['P','P','Q','R','P'][j]
    a*=[.864,.937,.914,.87,.91][j]
    hz*=[.977,.942,.903,.963,.97][j]
    g*=[.948,.83,1.077,.88,.89][j]
    d2*=[.92,1.07,.784,1.54,.91][j]
    if kind=='Q':
        g*=.83;hz*=1.13;d2*=1.48
    if kind=='R':
        g*=1.092;d2*=.78;attack*=1.16
    w=1.06 if kind=='P' else (.877 if kind=='Q' else .702)
    # Air displaced by the approaching liquid and a soft contact before the louder closure.
    soft_air(t0-.0013,a*.057,1190,7401,.00115,.00341,pan)
    soft_air(t0+.0006,a*.074,672,3617,.0031,.00923,pan-.041,249)
    soft_air(t0+.0029,a*.083,1511,7612,.00274,.0103,pan+.031,226)
    soft_air(t0+.0047,a*.051,592,2826,.00386,.0157,pan-.017,153)
    # Damped expanding-bubble mode, paired with a slightly later smaller entrainment.
    droplet(t0+delay,a*w,hz,tau,g,pan,attack,bend,.044)
    droplet(t0+delay*.76,a*.274,hz*[1.96,1.44,1.81,2.005,1.72][j],.0064,g*.592,pan-.023,.00134,.0069,.035)
    droplet(t0+d2,a*(.196 if kind=='P' else .332),hz*[1.42,.861,1.02,1.54,.927][j],tau*.62,g*.54,pan+.021,.00172,bend*.67)
    # Tighter sprays are brighter, the large drops shed a more sustained body.
    if kind in ('Q','R'):
        droplet(t0+delay+.0063,a*.212,hz*.701,.0129,.276,pan,.00272,.0067)
        soft_air(t0+.010,a*.078,767,4822,.0048,.0238,pan-.063,173)
    if kind=='R':
        for i in range(19):
            when=t0+u(.0042,.069)
            droplet(when,a*u(.041,.149),2**u(9.53,12.27),u(.0022,.0069),u(.073,.26),pan+u(-.067,.07),.00086,.00504)
    soft_air(t0+.016,a*.051,1400,6468,.009,.032,pan+.049,86)
    ricochet(t0+.006,a*.098,pan+.038,u(1867,3068),5)
    ricochet(t0+.026,a*.076,pan-.044,u(1102,2573),4)
    for i in range(6+int(14*strength)):
        tm=t0+u(.027,.137)
        droplet(tm,a*u(.012,.042),2**u(9.99,12.33),u(.0014,.0039),u(.034,.18),pan+u(-.052,.048),.00061,.00287)
    # Wet granite and the short cavity just above the waterline.
    droplet(t0+.0054,a*.158*shell,u(173,235),.0193,.102,pan-.023,.0053,.0188)
    droplet(t0+.0068,a*.164,u(327,406),.0232,.074,pan,.00431,.0145)
    for f,mag,dec in [(169,.059,.105),(302,.052,.082),(475,.043,.077),(721,.021,.061)]:
        droplet(t0+.009,a*mag*fscale(shell),f*u(.976,1.056),dec,.028,pan*.7,.012,.0137)
    if strength>.48:
        v=81.3+strength*29.9
        rebound=t0+.071+(v+np.sqrt(v*v+2*gravity*5.08))/gravity
        soft_air(rebound,a*.021,1257,6563,.0013,.0085,pan)
        droplet(rebound+.0017,a*.068*u(.62,1.12),u(1426,2852),u(.0026,.0058),.26,pan,.00084,.0042)
        ricochet(rebound+.002,.037*a,pan,2620,3)
def fscale(s):return .451+.55*s

def copper_and_drips():
    open_track(4)
    for d in drops:
        first=d['index']<len(opening)
        k=d['k'];t0=d['release'];r=d['r']/3.1
        pan=.24+.0031*d['x0']
        if t0>=seconds:continue
        if t0<6.52 and not first:continue
        amp=(.022 if first else .017)*r
        if first:amp*=.31+.21*math.sin(d['index']*2.71)**2
        amp*=.74 if first else .48
        if first:amp*=[1.72,1.04,.86,1.91,.91][d['index']]
        soft_air(t0-.006,amp*.33,710,5320,.0026,.010,pan)
        droplet(t0+.001,amp*.49,1822/r,.0059,.11,pan,.00144)
        brass(t0+.0027,amp*(.68 if first else .75),pan,k,.16+.57*smooth(t0,8.75,12.5))
        if k:
            # These are contacts against the wet internal wall of the receiving cup.
            amount=.087*r**1.31*(1-.44*smooth(t0,10.17,11.65))
            t1=d['t']
            soft_air(t1,amount*.54,540,4850,.00084,.0074,pan)
            soft_air(t1+.002,amount*.23,245,1820,.0019,.018,pan)
            brass(t1+.001,amount*.25,pan,k-1,.31+.46*smooth(t1,9.0,12.1))
            droplet(t1+.004,amount*.816,u(939,2210),.0056,.116,pan,.0006,.0047)
            soft_air(t1+.0034,amount*.27,976,7136,.0032,.0087,pan)
            ricochet(t1+.006,amount*.58,pan,u(1200,2600),4)
    open_track(5)
    # The four close drips have distinct volumes, cavity closure and air capture.
    for d in drops:
        if d['k'] or d['t']>=seconds:continue
        when=d['t'];p=.23+.00335*d['x'];r=d['r']/3.2
        if d['index']<len(opening):
            water_close(d,p)
        else:
            amp=.196*r**1.34*(1-.35*smooth(when,9.4,12.8))
            later_drop(when,amp,u(731,1362)/r,p)
def atmosphere():
    open_track(1)
    w=curve(wind)
    w+=.13*ramp(t,9.51,14.26)
    breath=np.clip(1+.103*flicker(1.7)+.054*flicker(6.3),.66,1.43)
    for lo,hi,strength,wet,coh,pan in [(71,155,.0021,.0081,.91,-.08),(129,368,.00233,.0087,.86,.08),
            (307,865,.00152,.0072,.65,-.15),(786,1990,.00111,.0048,.45,-.04),(1630,3980,.00049,.0036,.23,-.21),(3900,8250,.00024,.0016,.29,.28)]:
        wash(lo,hi,coh,(strength+wet*w)*breath,pan)
    # Several local patches remain in place. The gust itself moves through them.
    for j in range(1750):
        tm=u(0,duration)
        if tm>seconds:continue
        pan=[-.63,-.319,.716,-.81,.24][j%5]
        gust=wind(tm+.185*pan)
        if rng.random()>.09+gust*1.41:continue
        amp=u(.001,.008)*(.14+gust*1.18)
        soft_air(tm,amp,1450,7220,u(.003,.013),u(.009,.038),pan+u(-.078,.075),u(38,87))
        soft_air(tm+u(.002,.016),amp*.72,761,2634,.006,.029,pan)
    # Two still, quiet bands of turbulence filtered by the eaves, only apparent in the opening.
    for pan,hz in [(-.65,465),(.55,716)]:
        wash(hz,hz+357,.23,.00079*(.83+.11*flicker(.88))*(1-ramp(t,6.49,9.81)),pan)
def reverb():
    tracks['01_檐下空气与枝叶']*=.733
    sends=[.58,.38,.47,.97,1.075,.51,.63,.78,.82]
    dry=sum(x*sends[int(key[:2])-1] for key,x in tracks.items())
    open_track(10)
    for channel in (0,1):
        wet=(.698*dry[:,channel]+.302*dry[:,1-channel])
        a=np.arange(round(.941*sr))/sr
        impulse=noise(len(a),149,6930)*np.exp(-a/.121)*ramp(a,.014,.042)
        impulse*=.219/np.sqrt(np.sum(impulse**2))
        low=noise(len(a),127,1190)*np.exp(-a/.165)*ramp(a,.019,.06)
        impulse+=low*(.091/np.sqrt(np.sum(low**2)))
        for moment,gain in [(.0061,.091),(.0118,-.075),(.0193,.112),(.0316,.079),(.0478,-.066),(.0585,.054),(.0835,.043),(.105,-.021)]:
            impulse[round((moment+u(-.0012,.0013))*sr)]+=gain
        out[:,channel]+=fftconvolve(wet,impulse,mode='full')[:N]
def master(folder,boost=1.713):
    folder=Path(folder);folder.mkdir(exist_ok=True,parents=True)
    ramp1=ramp(t,0,.076)[:,None]
    if not short:ramp1*=ramp(t,seconds,seconds-.496)[:,None]**.71
    bus={key:filt(x,62,16440)*ramp1*boost for key,x in tracks.items()}
    mix=sum(bus.values())
    # Linked gain. Only reduce peaks that would clip after resampling.
    peak=np.max(abs(mix),axis=1)
    limit=.763
    gain=np.where(peak>limit,limit/np.maximum(peak,1.e-14),1.)
    from scipy.ndimage import minimum_filter1d
    soft=blur(minimum_filter1d(gain,721),103)
    result={key:np.rint(x*soft[:,None]*8388608).astype('i') for key,x in bus.items()}
    total=sum(result.values())
    assert np.max(np.abs(total))<8388608
    for key,x in result.items():
        if short:continue
        sf.write(folder/'声部'/(key+'.wav'),x*256,sr,'PCM_24')
    mix=total.astype(float)/8388608
    sf.write(folder/'檐下听雨.wav',total*256,sr,'PCM_24')
    rms=lambda x:float(10*np.log10(np.mean(x*x)+1.e-18))
    print('Master RMS, peak, corr',rms(mix),20*np.log10(abs(mix).max()),np.corrcoef(mix.T)[0,1])
    print('GR',20*np.log10(soft.min()),'short',short)
    print('per half second RMS',[round(rms(mix[i:i+24000]),2) for i in range(0,len(mix),24000)])
    print('stem RMS',{k:round(rms(q),2) for k,q in bus.items()})
def main():
    atmosphere();copper_and_drips()
    if not short:
        exec(compile((root/'source'/'rain_audio.py').read_text(),'rain_audio.py','exec'),globals())
        courtyard();moving_rain();chain();basin_voices();rim_voices()
    gains=[1.081,1.017,.937,.755,1.28,.986,1.121,1.18,1.31]
    for key,x in tracks.items():
        i=int(key[:2])-1
        shape=1
        if i==4:shape=1-.25*ramp(t,6.19,10.62)[:,None]
        x*=gains[i]*shape
    reverb()
    path=Path(sys.argv[1]) if len(sys.argv)>1 else root
    (path/'声部').mkdir(exist_ok=True,parents=True)
    master(path)
if __name__=='__main__':main()
