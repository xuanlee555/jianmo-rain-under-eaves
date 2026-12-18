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
tracks={};sfx=os.getenv('MIX','A')
def open_track(i):
    global out,rng,u,voice
    key=f'{i:02d}_'+NAMES[i-1]
    if key not in tracks:tracks[key]=np.zeros((N,2),'d')
    out=tracks[key];rng=np.random.default_rng(1172+i*661);u=rng.uniform
    voice=i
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
        tau=decay*(1-.56*loading)*(.56 if sfx in ('J','K','L','M','N','P','Q','R','S','T') else 1.)
        droplet(when+.00034*j,amp*amount,f,tau,.0011,pan,.0019+.00014*j,.0046)
        if j<3:droplet(when+.00041*j+.002,amp*amount*.34,f*1.012,tau*.83,-.001,pan-.075,.00167,.0048)

def clear_note(when,amplitude,hz,p,r,d):
    first=d['index']<len(opening)
    j=d['index']
    if first:
        hz=[714.,1326.,889.,603.,1206.][j]
        delay=[.0085,.0046,.0072,.0123,.0049][j]
        glide=[.678,.34,.52,.57,.33][j]
        decay=[.0137,.0087,.0101,.0152,.0085][j]
        amplitude*=[.887,.74,.91,.943,.76][j]
    else:
        delay=u(.0045,.0105);glide=u(.172,.55);decay=u(.0067,.0116)
    a=amplitude
    b=d['bounce']
    # Each acoustic event follows an observed stage: surface cut, cavity, pinch, crown, and return.
    soft_air(when-.00059,a*.096,1690,8450,.00116,.0041,p)
    soft_air(when+.00008,a*.146,385,3290,.0028,.0091,p)
    soft_air(when+.0054,a*.089,810,5690,.0068,.0185,p,127)
    if sfx=='C':
        droplet(when+delay,a*.82,hz,decay,glide,p,.00169,.0094,.053)
        droplet(when+.0028,a*.24,hz*.515,.011,.207,p-.044,.0022,.0064)
        droplet(when+delay*.76,a*.31,hz*1.77,.0063,glide*.48,p,.0014,.0057,.069)
        droplet(when+delay+.0125,a*.166,hz*1.34,.0093,.34,p-.033,.0011,.0071)
        ricochet(when+.0095,a*.133,p,2638,4)
    elif sfx=='D':
        droplet(when+delay*.65,a*.76,hz*1.44,decay*.82,glide*.69,p,.00114,.0058,.104)
        droplet(when+delay+.0047,a*.446,hz*.928,decay*.72,glide*.43,p-.018,.00117,.0073)
        droplet(when+delay*.46,a*.27,hz*.766,.0088,glide*.37,p,.0011,.0053)
        ricochet(when+.0128,a*.198,p,2182,9)
        ricochet(when+.037,a*.113,p+.061,1871,4)
        soft_air(when+.031,a*.028,1532,9600,.011,.033,p,215)
    else:
        droplet(when+delay*.91,a*.67,hz*1.23,decay*.72,glide*.67,p,.00083,.0061,.077)
        droplet(when+delay+.0087,a*.332,hz*.818,decay*.84,glide*.75,p-.018,.0023,.0108)
        droplet(when+delay*.48,a*.31,hz*.51,.0093,.135,p,.0023,.0044)
        ricochet(when+.0073,a*.188,p,2602,6)
        ricochet(when+.039,a*.16,p+.059,1871,4)
        soft_air(when+.016,a*.063,822,8169,.005,.026,p,171)
        soft_air(when+.022,a*.041,324,2262,.012,.031,p,99)
    # A hollow bowl resonance and a decaying train of non-identical air inclusions.
    droplet(when+.0083,a*.216,u(181,253),.028,.061,p-.025,.0061,.0162)
    droplet(when+.0117,a*.188,u(321,409),.0203,.134,p,.0037,.0096)
    for f,mag,dec in [(173,.062,.091),(318,.054,.071),(446,.052,.060),(699,.031,.054)]:
        droplet(when+.0135,a*mag,f*u(.981,1.019),dec,.017,p*.56,.013,.0141)
    if first:
        for ix in range(3+int(4*b)):
            w=when+u(.026,.155)
            ricochet(w,u(.032,.071)*a,p+u(-.071,.064),u(1120,4500),2)
        soft_air(when+.025,a*.037,869,6821,.0125,.036,p+.043,149)
        if b>.48:
            speed=81.3+b*29.9
            rebound=when+.071+(speed+np.sqrt(speed*speed+2*gravity*5.08))/gravity
            soft_air(rebound,a*.019,986,6335,.0011,.0081,p)
            droplet(rebound+.002,a*.051*u(.49,1.05),u(1150,3150),u(.0029,.0048),.19,p,.00053,.0032)
            ricochet(rebound+.004,.046*a,p,2230,4)

def water_note(when,amplitude,hz,p,r,d):
    j=d['index'];near=j<len(opening)
    body=d['bounce']
    if near:
        hz=[735,1559,1019,611,1274][j]
        delay=[.0094,.0057,.0079,.0118,.0063][j]
        glide=[.75,.32,.463,.65,.41][j]
        decay=[.0142,.0074,.0127,.0139,.009][j]
        amplitude*=[.925,.716,.883,.97,.78][j]
    else:
        delay=u(.0043,.0117);glide=u(.211,.61);decay=u(.00731,.01195)
    a=amplitude;style=sfx
    if style=='H':style=['F','G','G','F','G'][j] if near else ('G' if j%2 else 'F')
    # Let the sheet strike first and the quiet air pocket close behind it.
    soft_air(when-.00051,a*.077,2607,10210,.00083,.0033,p)
    soft_air(when+.00097,a*.112,1565,6926,.00166,.0057,p-.021)
    soft_air(when+.0027,a*.097,745,3920,.0045,.01192,p+.008,113)
    soft_air(when+.0093,a*.044,521,2420,.008,.026,p+.041,214)
    if style=='F':
        droplet(when+delay,a*1.01,hz*.842,decay*1.32,glide*1.23,p,.00318,.0141,.061)
        droplet(when+delay*.58,a*.246,hz*1.697,.0051,glide*.71,p-.048,.00187,.0049)
        droplet(when+delay+.0121,a*.176,hz*1.456,.0123,.376,p+.021,.00204,.0096)
        ricochet(when+.015,a*.109,p,2567,6)
    else:
        droplet(when+delay*.84,a*.79,hz*1.161,decay*1.14,glide*.873,p,.00178,.0077,.073)
        droplet(when+delay+.0171,a*.59,hz*.891,decay*.857,glide*1.08,p-.025,.0023,.0083)
        droplet(when+delay+.026,a*.175,hz*1.46,.0067,.327,p+.031,.0017,.0078)
        ricochet(when+.006,a*.163,p,2750,8)
        ricochet(when+.0367,a*.118,p+.037,1724,4)
    # The brief shell ring is suppressed when the drop lands away from the beat of the cavity.
    droplet(when+.0037,a*.23,hz*.54,.0095,.036,p-.025,.00243,.0071)
    droplet(when+.0024,a*.142,u(163,229),.024,.014,p+.011,.0043,.0133)
    for f,mag,dec in [(185,.067,.098),(277,.061,.082),(415,.033,.094),(789,.018,.08)]:
        droplet(when+.0131,a*mag,f*u(.977,1.041),dec,.021,p*.62,.015,.0134)
    if near:
        soft_air(when+.024,.036*a,1705,7198,.020,.046,p,92)
        for ix in range(5+int(3*body)):
            w=when+u(.03,.148)
            ricochet(w,u(.017,.063)*a,p+u(-.083,.061),u(1687,4600),3)
        if body>.48:
            speed=81.3+body*29.9
            rebound=when+.071+(speed+np.sqrt(speed*speed+2*gravity*5.08))/gravity
            soft_air(rebound,a*.016,1020,8271,.0011,.0071,p)
            droplet(rebound+.001,a*.053*u(.47,1.05),u(1690,3150),u(.0021,.0049),.28,p,.00065,.0031)
            ricochet(rebound+.002,.031*a,p,2605,4)

def natural_note(when,amplitude,hz,p,r,d):
    j=d['index'];near=j<len(opening);k=d['bounce'];sty=sfx
    if near:
        hz=[867.,1311.,1023.,693.,1236.][j]
        tau=[.0125,.0071,.0095,.0146,.0081][j]
        rise=[.326,.182,.257,.295,.231][j]
        delay=[.0083,.0056,.0068,.0098,.0059][j]
        amplitude*=[1.02,.91,.94,.93,.83][j]
    else:
        tau=u(.0047,.0098);rise=u(.066,.274);delay=u(.0025,.0098)
        amplitude*=.84-.28*smooth(when,8.21,11.2)
    a=amplitude
    # A glancing wet contact, with a short surface hiss spread in time and a brighter splash.
    soft_air(when-.00076,a*.071,1622,10133,.00046,.0044,p)
    soft_air(when+.00042,a*.148,527,5760,.00156,.0073,p-.023)
    soft_air(when+.0036,a*.106,437,3070,.0036,.0167,p+.013,218)
    soft_air(when+.0098,a*.048,1437,8120,.0057,.0248,p+.034,122)
    if not near:
        droplet(when+delay,a*.79,hz,tau,rise,p,u(.00058,.00224),.00564,.021)
        droplet(when+delay*u(.21,.87),a*.57,hz*u(.38,.914),tau*u(.68,1.47),u(.033,.23),p-.017,.00111,.0041)
        droplet(when+delay+u(.0031,.0171),a*u(.21,.51),hz*u(1.27,2.13),tau*.68,u(.074,.174),p+.04,.00041,.0033)
        ricochet(when+.005,a*.222,p,u(1526,2740),rng.integers(3,9))
    else:
        if sty in ('M','N'):
            weight=.79 if sty=='M' else .67
            f1=hz*([1.03,.84,1.28,1.06,1.12][j])
            duration1=tau*([1.14,1.03,.81,1.31,.91][j])
            swing=rise*([1.93,1.08,1.26,1.74,1.2][j])
            h=delay*[.94,.89,.53,1.07,.81][j]
            droplet(when+h,a*weight,f1*.84,duration1,swing,p,.00205,.0106,.042)
            droplet(when+h*.59,a*.262,f1*.61,tau*.94,.093,p+.031,.00198,.0058)
            droplet(when+h+(.0123 if j%2==0 else .0069),a*(.31 if sty=='M' else .477),f1*1.242,tau*.917,.25,p-.028,.00182,.0074)
            droplet(when+h+.0263,a*(.135 if sty=='M' else .259),f1*.962,tau*.68,.294,p+.027,.00155,.0066)
            if sty=='N':
                soft_air(when+.005,a*.18,613,4612,.0042,.019,p,78)
                soft_air(when+.011,a*.11,1739,7087,.0071,.028,p,197)
                ricochet(when+.007,a*.264,p,u(1678,3987),11)
                ricochet(when+.042,a*.225,p,u(1099,2341),6)
        elif sty=='J':
            droplet(when+delay,a*.83,hz,tau,rise,p,.00213,.0086,.062)
            droplet(when+delay*.64,a*.46,hz*.584,tau*1.086,.156,p-.026,.002,.0078)
            droplet(when+delay+.009,a*.272,hz*1.774,tau*.64,.211,p+.036,.0011,.0041)
        elif sty=='K':
            droplet(when+delay*.89,a*.672,hz*1.144,tau*.92,rise*.97,p,.00112,.0054,.087)
            droplet(when+delay*1.41,a*.52,hz*.892,tau*.735,rise*1.34,p+.029,.00186,.0084)
            droplet(when+delay*.64,a*.41,hz*.508,tau*1.19,.156,p-.032,.00154,.0066)
            droplet(when+delay+.0099,a*.198,hz*1.573,tau*.52,.141,p+.036,.00072,.00361)
        else:
            droplet(when+delay,a*.804,hz*.865,tau*1.263,rise*1.69,p,.00291,.0118,.056)
            droplet(when+delay*.54,a*.286,hz*.594,tau*.84,.121,p-.022,.0015,.0059)
            droplet(when+delay+.0075,a*.288,hz*1.58,tau*.697,.257,p+.041,.00122,.0058)
            droplet(when+delay+.0172,a*.197,hz*.79,tau*.72,.327,p-.036,.00173,.00761)
        ricochet(when+.0012,a*.143,p,3045,7)
        ricochet(when+.023,a*.149,p-.013,1744,5)
        soft_air(when+.012,a*.059,677,6034,.008,.034,p,159)
        soft_air(when+.024,a*.035,1648,8580,.007,.038,p+.066,99)
        for i in range(int(26*k)+4):
            tm=when+u(.023,.157)
            f=2**u(9.5,12.57)
            droplet(tm,a*u(.013,.082)*(1-.58*(tm-when)/.158),f,u(.00097,.0033),u(.03,.19),p+u(-.098,.082),.00033,.00294)
        if k>.48:
            v=81.3+k*29.9
            rebound=when+.071+(v+np.sqrt(v*v+2*gravity*5.08))/gravity
            soft_air(rebound,a*.019,840,6130,.00092,.0081,p)
            droplet(rebound+.0018,a*.066*u(.31,1.12),u(992,2670),u(.0035,.0067),.13,p,.00062,.0032)
            ricochet(rebound+.003,a*.027,p,2599,3)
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
    kind=sfx
    if sfx=='S':
        kind=['P','Q','R','Q','P'][j]
        a*=[.861,1.01,.947,.867,.95][j]
        hz*=[.976,1.11,.902,.952,.96][j]
        g*=[.958,.831,.924,1.036,.92][j]
        d2*=[.92,.61,1.29,.71,1.12][j]
    if sfx=='T':
        kind=['R','P','Q','R','P'][j]
        a*=[.911,.898,.985,.837,.81][j]
        hz*=[1.17,.976,.87,.96,1.13][j]
        g*=[.884,.791,1.11,.839,.85][j]
        d2*=[1.59,1.21,.76,1.67,1.07][j]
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
        if first and sfx not in ('A','B'):amp*=.31+.21*math.sin(d['index']*2.71)**2
        if sfx in ('J','K','L','M','N','P','Q','R','S','T'):amp*=.65 if first else .52
        if first and sfx in ('S','T'):amp*=[1.72,1.04,.86,1.91,.91][d['index']]
        soft_air(t0-.006,amp*.33,710,5320,.0026,.010,pan)
        droplet(t0+.001,amp*.49,1822/r,.0059,.11,pan,.00144)
        brass(t0+.0027,amp*(.68 if first else .75),pan,k,.16+.57*smooth(t0,8.75,12.5))
        if k:
            # These are contacts against the wet internal wall of the receiving cup.
            amount=.087*r**1.31*(1-.44*smooth(t0,10.17,11.65))
            t1=d['t']
            soft_air(t1,amount*.54,540,4850,.00084,.0074,pan)
            soft_air(t1+.002,amount*.23,245,1820,.0019,.018,pan)
            brass(t1+.001,amount*(.29 if sfx in ('J','K','L','M','N','P','Q','R','S','T') else .94),pan,k-1,.31+.46*smooth(t1,9.0,12.1))
            if sfx in ('J','K','L','M','N','P','Q','R','S','T'):
                droplet(t1+.004,amount*.816,u(939,2210),.0056,.116,pan,.0006,.0047)
                soft_air(t1+.0034,amount*.27,976,7136,.0032,.0087,pan)
            ricochet(t1+.006,amount*.58,pan,u(1200,2600),4)
    open_track(5)
    # The four close drips have distinct volumes, cavity closure and air capture.
    colors=[(.413,692,.46,.0128,.0071,.0082),(.261,1422,.28,.0083,.0042,.0057),
        (.31,968,.61,.0102,.0065,.0074),(.382,566,.34,.0141,.0087,.0096),(.244,1217,.3,.009,.0058,.0071)]
    for d in drops:
        if d['k'] or d['t']>=seconds:continue
        first=d['index']<len(opening)
        when=d['t'];p=.23+.00335*d['x'];r=d['r']/3.2
        if first:amp,hz,g,tau,delay,glide=colors[d['index']]
        else:
            amp=.196*r**1.34*(1-.35*smooth(when,9.4,12.8));hz=u(731,1362)/r
            g=u(.13,.45);tau=u(.0064,.011);delay=u(.0039,.007);glide=u(.0034,.0086)
        if first and sfx in ('P','Q','R','S','T'):
            water_close(d,p);continue
        if sfx not in ('A','B'):
            if sfx in ('J','K','L','M','N','P','Q','R','S','T'):natural_note(when,amp,hz,p,r,d)
            elif sfx in ('F','G','H'):water_note(when,amp,hz,p,r,d)
            else:clear_note(when,amp,hz,p,r,d)
            continue
        # A little air expelled on contact precedes the sound of a trapped bubble.
        soft_air(when-.0013,.174*amp,887,7650,.00058,.0044,p)
        soft_air(when+.00031,.18*amp,265,1406,.0013,.0097,p)
        soft_air(when+.002,.084*amp,680,3800,.0023,.0167,p,190)
        if sfx=='B':hz*=1.17;g*=1.16;tau*=1.22;delay*=1.14
        droplet(when+delay,amp,hz,tau,g,p,.00094,glide,.124)
        droplet(when+delay*.55,amp*.41,hz*1.763,tau*.49,g*.51,p+.02,.00064,.0039,.041)
        droplet(when+delay+.0108,amp*.25,hz*.812,tau*.78,g*.71,p-.041,.00183,.0056)
        # A short, dark water cavity and bowl response. The wet rock decays well before the next drop.
        droplet(when+.0027,amp*.402,u(194,249),.0203,.033,p-.025,.0034,.016)
        droplet(when+.0057,amp*.26,u(332,391),.021,.125,p,.0027,.008)
        for f,mag,dec in [(171,.080,.063),(301,.048,.077),(462,.039,.064),(788,.026,.044)]:
            droplet(when+.0082,amp*mag,f*u(.958,1.046),dec,.009,p*.57,.008,.021)
        ricochet(when+.004,amp*.23,p,2370,6 if first else 4)
        # Damped spray returning to the water after the rim opens up.
        soft_air(when+.020,.061*amp,1260,8640,.009,.026,p+.068,97)
        if first:
            for j in range(3+int(4*d['bounce'])):
                pos=when+u(.033,.151)
                ricochet(pos,u(.019,.064)*amp,p+u(-.071,.064),u(1200,3620),2)
            if d['bounce']>.48:
                speed=81.3+d['bounce']*29.9
                rebound=when+.071+(speed+np.sqrt(speed*speed+2*gravity*5.08))/gravity
                soft_air(rebound,.031*amp,1126,6100,.0006,.006,p)
                droplet(rebound+.002,.124*amp,u(1610,2260),.0056,.23,p,.00054,.0038)
                ricochet(rebound+.004,.049*amp,p,2180,3)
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
    if sfx in ("F","G","H"):tracks["01_檐下空气与枝叶"]*=.77
    if sfx in ('J','K','L','M','N','P','Q','R','S','T'):
        tracks['01_檐下空气与枝叶']*=.733
        wet=[.58,.41,.47,.94,1.16,.51,.63,.78,.82]
        dry=sum(x*wet[int(key[:2])-1] for key,x in tracks.items())
    else:dry=sum(tracks.values())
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
def master(folder,boost=1.56):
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
    if sfx in ('M','N','P','Q','R','S','T'):
        gains=[1.11,.827,.762,.908,1.42,.82,.84,1.04,1.34]
        if sfx in ('P','Q','R'):gains=[1.2,.97,.9,.85,1.34,.93,.989,1.19,1.31]
        if sfx in ('S','T'):gains=[1.06,1.017,.956,.797,1.28,1.063,1.132,1.19,1.34]
        if sfx=='T':gains=[1.12,1.067,.952,.738,1.25,.953,1.15,1.257,1.28]
        for key,x in tracks.items():
            i=int(key[:2])-1
            shape=1
            if i==4:shape=1-.28*ramp(t,6.19,10.62)[:,None]
            x*=gains[i]*shape
    reverb()
    path=Path(sys.argv[1]) if len(sys.argv)>1 else root
    (path/'声部').mkdir(exist_ok=True,parents=True)
    master(path)
if __name__=='__main__':main()
