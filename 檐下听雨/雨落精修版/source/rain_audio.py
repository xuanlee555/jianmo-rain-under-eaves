"""Time-varying rain beds, metallic drainage, impacts and near-lip returns.
Executed inside foley.py so each stem uses a distinct random stream.
"""
ledger=np.genfromtxt(branch/'ledger.csv',names=True,delimiter=',')
sep,sub,pace,gain,*bores=np.loadtxt(branch/'settings.txt')
hits=np.load(branch/'projectedHits.npy')
def on_clock(tab,rate=24,offset=0,sigma=.0):
    z=blur(tab,sigma*rate,mode='nearest') if sigma else tab
    return np.interp(timebase,np.arange(len(z))/rate+offset,z,left=0)
def flux(field):
    a=np.diff(ledger[field],prepend=0)
    return np.clip(on_clock(a*sep**3*fps/(pace*1000000),24,9,.078),0,1.7)
mainQ=np.stack([flux(q+'_core') for q in ('upper','mid','low')])
spillQ=np.stack([flux(q+'_spill') for q in ('upper','mid','low')])
intake=np.clip(on_clock(ledger['inlet_ml_s']/1220,24,9,.105),0,1.43)
roof_level=np.array([shower(x,.88) for x in timebase])
leaf_level=np.array([wind(x) for x in timebase])
jet=mainQ[2]
filmQ=sum(film(timebase,k) for k in range(3))/40.
radii=np.hypot(hits[:,1],hits[:,2])
def hist(a,events):
    edges=np.r_[timebase-.002,timebase[-1]+.002]
    q=np.histogram(events,bins=edges,weights=a)[0]
    return q*sep**3*250/(pace*1000000)
qhit=hist(np.ones(len(hits)),hits[:,0]);qpower=hist(np.clip(hits[:,3]/1970,.22,1.46)**1.5,hits[:,0])
current=blur(qhit,17)
power=blur(qpower,9)
flank=blur(hist(ramp(radii,24,47),hits[:,0]),11)
rootStream=np.clip(blur(power,32),0,1.39)
far_rain=control(roof_level)
def courtyard():
    open_track(2)
    # Distant slate and wet leaves. Localised contacts remain audible inside the denser cloud.
    bed=far_rain**.676*np.clip(1+.09*flicker(3.8)+.038*flicker(9),.62,1.36)
    for lo,hi,coef,coh in [(142,420,.43,.68),(374,991,.71,.48),(936,2438,.91,.34),(2317,5033,.69,.27),(4880,9930,.37,.20),(9450,14840,.125,.13)]:
        wash(lo,hi,coh,.0125*coef*bed,-.25)
    # The window starts with the first actually visible rear drops.
    for j in range(9950):
        tm=u(6.64,21.08)
        strength=shower(tm,.95)
        if rng.random()>min(.98,strength*1.08):continue
        p=u(-.88,.87)
        amp=u(.00135,.020)*u(.25,1)**1.7
        if j%3:
            soft_air(tm,amp,1924,9162,.00035,u(.0015,.0042),p)
            if j%7==1:soft_air(tm+.001,amp*.5,783,4030,.001,.006,p)
        else:
            soft_air(tm,amp*.65,763,5187,.00042,u(.0024,.0059),p)
            if j%5==0:droplet(tm+.0017,amp*.64,u(1259,4740),u(.0011,.0032),.036,p)
    for j in range(970):
        tm=u(6.78,21.03);p=[-.72,-.47,.68,.41][j%4]+u(-.11,.09)
        strength=shower(tm,1)
        if rng.random()>strength**.81:continue
        amp=u(.0045,.0255)
        f0=u(772,2460)
        soft_air(tm,amp*.71,939,4507,.00098,.0079,p)
        droplet(tm+.002,amp*.58,f0,.00372,.042,p,.00064)
        if j%3==0:droplet(tm+.001,amp*.31,f0*1.716,.00511,.021,p-.073)
    # Occasional larger water drops under the back eaves.
    for j in range(77):
        tm=u(7.07,21.06)
        if u(0,1)>shower(tm,1)**.64:continue
        p=u(-.78,-.19) if j%3 else u(.28,.75)
        amp=u(.009,.029)
        ricochet(tm,amp*.94,p,2193,3)
        soft_air(tm+.001,amp*.76,1100,7140,.00053,.0037,p)
def moving_rain():
    open_track(3)
    # Short wind-driven passes cross the whole garden. The source positions stay fixed.
    rain_local=curve(lambda x:shower(x,.037))
    swell0=np.clip(1+.24*control(leaf_level)+.08*flicker(3.4)+.045*flicker(13.1),.54,1.42)
    pulse=control(np.sqrt(intake))*.74+rain_local**.58*.26
    for lo,hi,g,coh,bal in [(150,399,.32,.76,-.23),(363,845,.68,.48,.11),(737,1711,.72,.36,-.12),(1570,3820,.61,.32,.083),(3650,8154,.28,.24,-.089),(7255,13943,.135,.21,.141)]:
        wash(lo,hi,coh,.0107*g*swell0*pulse,bal)
    # Discrete roof accumulation. The path to the chain includes its own delay.
    for j in range(3742):
        tm=u(7.42,21.08)
        n=min(len(timebase)-1,int(tm*250))
        if u(0,1)>.24*roof_level[n]+.61*intake[n]**.63:continue
        amp=u(.0028,.021)
        p=u(-.15,.46)
        soft_air(tm,amp*.84,813,5107,.00055,u(.0015,.0081),p)
        if j%4==2:ricochet(tm+.001,amp,p,u(1370,3610),3)
    for tt,x,y,r in rain_hits:
        if tt>=duration:continue
        pan=np.clip((x+84)/277.,-.92,.87)
        amp=(.038+.026*u(.5,1))*(r/.58)**1.41
        soft_air(tt,amp*.53,1199,9296,.00045,.0036,pan)
        droplet(tt+u(.0015,.0053),amp*u(.52,1.09),u(1640,3218)/(.55+r),u(.0023,.0056),u(.098,.42),pan,.00047)
        if r>.38:ricochet(tt+.002,amp*.43,pan,u(1492,3398),3)
def chain():
    open_track(6)
    # Three copper resonances, three evolving amounts of retained water and through-flow.
    for j,label in enumerate(('upper','mid','low')):
        thru=mainQ[j]
        wet=np.clip(on_clock(ledger[label+'_n']*sep**3/324000,24,9,.069),0,1)
        strip=control(np.clip((thru+.49*spillQ[j])**.61,0,1.3))
        film0=control(film(timebase,2-j)/16)
        hair=control(np.clip(spillQ[j]*3.3,0,1))
        v=(.0067*strip+.0045*film0+.0041*hair)*np.clip(1+.093*flicker(9.5)+.073*flicker(22)+.04*flicker(53),.45,1.5)
        for lo,hi,g,coh in [(194,491,.42,.76),(441,1002,.56,.61),(838,2376,.58,.53),(2120,5170,.48,.44),(4567,11615,.17,.27)]:
            wash(lo,hi,coh,v*g,.27+j*.035)
        for i in range(1234):
            tm=u(8.63,21.08)
            ix=min(len(timebase)-1,int(tm*250))
            active=thru[ix]**.63+.39*film(timebase[ix],2-j)/15.21+.86*spillQ[j][ix]
            if rng.random()>.59*active:continue
            p=u(.152,.49)
            amp=u(.0046,.0341)
            soft_air(tm,amp,1016,6171,.00072,u(.0021,.0079),p)
            ricochet(tm+.0016,amp*.95,p,u(810,2810),rng.integers(2,5))
            if i%4==1:
                brass(tm+.00071,amp*(.464-.27*wet[ix]),p,2-j,wet[ix])
        # Entrained water drags along the seams, then falls away in little groups.
        for ix in range(3,len(timebase)-4,4):
            q=spillQ[j][ix]
            if q<.016 or rng.random()>.69*np.sqrt(q):continue
            tm=timebase[ix]+u(-.004,.009)
            p=.28+u(-.161,.121)
            amp=min(.064,.042*np.sqrt(q/.218))*u(.48,1.056)
            ricochet(tm,amp,p,u(930,2540),rng.integers(2,8))
            soft_air(tm+.001,amp*.38,572,3103,.0018,.011,p)
def basin_voices():
    open_track(7)
    # Water entrains air in small pressure packets. Keep the low layer light and free of sub-bass.
    press=control(np.clip(.54*np.sqrt(current)+.46*np.sqrt(rootStream),0,1.36))
    direct=control(np.clip(power,0,1.7))
    fl=control(np.minimum(1.38,np.sqrt(flank*2.32)))
    rub=np.clip(1+.118*flicker(11)+.087*flicker(38)+.046*flicker(98),.39,1.51)
    h=(.0082*press+.0039*direct+.0025*fl)*rub
    for lo,hi,g,co in [(86,198,.37,.94),(163,389,.57,.82),(357,817,.68,.74),(710,1564,.62,.58),(1412,3133,.57,.41),(2927,6596,.28,.36),(5345,12989,.093,.22)]:
        wash(lo,hi,co,h*g,.29)
    # Vary the number of turbulence and cavity events with the measured stream power.
    for j in range(4955):
        tm=u(10.0,21.04)
        ix=min(len(timebase)-1,round(tm*250))
        if rng.random()>.63*power[ix]:continue
        p=u(.094,.467)
        amp=u(.012,.041)*u(.66,1.0)
        soft_air(tm,amp,226,2535,.00123,u(.003,.009),p,228)
        if j%2:
            hz=2**u(8.10,10.96)
            droplet(tm+.002,amp*1.65,hz,u(.0021,.0076),u(.024,.273),p,.00079,.0031)
        if j%4==0:soft_air(tm+.003,amp*.74,1023,6284,.0003,u(.0012,.0046),p)
    # The wet chains scatter small, localised clusters at their measured receiving lips.
    # They go back to the copper track before the central stream resumes.
    open_track(4)
    contacts=np.loadtxt(branch/'metal.csv',delimiter=',',skiprows=1)
    select=(rng.random(len(contacts)) < np.minimum(.127,sep**3*.00042)) & (contacts[:,4]>523)
    for m,k,x,y,vz,side,idx in contacts[select]:
        if k==2:continue
        p=.28+x*.0023
        size=np.clip(vz/1460,.42,1.21)
        amp=u(.0078,.023)*size*(1+.21*side)
        soft_air(m,amp*.93,1097,6975,.00052,.0038,p)
        if idx%5==1:brass(m+.00063,amp*.275,p,k,.74)
        if idx%3==1:ricochet(m+.0012,amp*.72,p,u(1314,4794),3)
    open_track(7)
    # Stagger short bursts of spray along the measured landing area. Microbursts skip the air gaps.
    for idx in range(0,len(timebase),3):
        q=power[idx]
        if q<.008:continue
        amp=min(1.3,q**.71)*u(.019,.053)
        tm=timebase[idx]+u(.0004,.0121)
        p=u(-.05,.56);size=u(.73,1.24)
        for k in range(rng.integers(3,10)):
            f0=2**u(8.2,12.37)
            soft_air(tm,amp*size,659,6781,.00046,u(.00086,.0031),p)
            droplet(tm+u(.00021,.00142),amp*u(.62,1.82),f0,u(.0012,.0041),u(-.071,.147),p,.00052,.0037)
            tm+=u(.0014,.0079)
            amp*=u(.691,1.02)
    open_track(8)
    # Keep close bubble pitch families scattered. Use particle times, with each event heard only once.
    keep=rng.random(len(hits))<np.minimum(.89,(sep**3/567)*np.clip(hits[:,3]/1881,.47,1.33))
    for tm,x,y,vz,dx,dy,idx in hits[keep]:
        pan=np.clip(.261+.00173*x,-.68,.77)
        amp=u(.009,.043)*np.clip(vz/2186,.38,1.24)
        amp*=1+.69*smooth(math.hypot(x,y),17,43)
        freq=2**u(8.55,12.13)
        droplet(tm+u(.00013,.0108),amp,freq,u(.00186,.00619),u(-.067,.299),pan,.0004,.0039)
        if idx%5<=1:
            ricochet(tm+.003,amp*.92,pan,freq*u(.87,1.69),rng.integers(2,6))
        if idx%4==2:
            soft_air(tm+.0007,amp*.81,513,5089,.00113,u(.0027,.0065),pan,156)
            soft_air(tm+.0022,amp*.54,1443,9585,.00057,u(.0014,.0042),pan)
        if idx%13==2:soft_air(tm,amp*.73,1397,8010,.00057,u(.00174,.00617),pan)
    # Grouped low bubbles form a soft burble instead of a looped splash.
    for j in range(574):
        tm=u(10.5,21.06)
        ix=min(len(timebase)-1,int(250*tm))
        if rng.random()>.68*current[ix]+.66*flank[ix]:continue
        amp=u(.018,.070)
        f=2**u(7.94,10.64)
        pan=u(.093,.487)
        for k in range(rng.integers(2,6)):
            droplet(tm,amp,f,u(.00313,.0096),u(.032,.197),pan,.00074,.0045)
            tm+=u(.0039,.0128);f=np.clip(f*u(.752,1.58),206,2165);amp*=u(.57,.94)
    for start,x,y,vx,vy,up,r,life,level in data()['spray']:
        if r<.43:continue
        tm=start+life
        p=np.clip(.248+.0017*(x+life*vx),-.69,.76)
        amt=.031*r*u(.49,1.09)
        ricochet(tm,amt,p,u(1080,3411),3)
        soft_air(tm,amt*.61,1500,8210,.00031,.004,p)
def rim_voices():
    open_track(9)
    d=data()
    # Drive the lip from the depth transported to the actual face. Thin wetting outlasts the head.
    with np.load(branch/'film.npz') as ar:
        flow=ar['depth'].astype('f')/1024
        at=ar['columns'];first=int(ar['start'])
        drops_rim=ar['drops']
    angles=np.arange(d['M'])*2*pi/d['M']-pi
    for a,b,p in [(-.86,-.53,-.54),(-.53,-.13,-.269),(-.13,.226,.27),(.226,.74,.649)]:
        select=(angles>=a)&(angles<b)
        sub=select[at]
        tflux=flow[:,16,sub].sum(1)*.38+flow[:,24,sub].sum(1)*.62
        level=on_clock(tflux/8.39,24,(first-1)/24,.036)
        amount=control(np.clip(level,0,1.4)**.53)
        v=(.0073*amount)*np.clip(.96+.106*flicker(16)+.143*flicker(43),.33,1.5)
        for lo,hi,g,co in [(307,1274,.48,.7),(1261,4425,.63,.54),(4179,9494,.41,.31)]:wash(lo,hi,co,g*v,p)
        for j in range(771):
            tm=u(13.5,21.24)
            i=min(len(timebase)-1,int(tm*250))
            if rng.random()>.33*level[i]**.65:continue
            amp=u(.0068,.034)
            # Running water into shallow channels, followed by the quieter return below the frame.
            soft_air(tm,amp*.66,1340,7390,.00061,.0057,p)
            droplet(tm+.0021,amp*.79,u(890,2572),u(.0031,.0067),u(.08,.31),p,.00058)
            if j%3==1:ricochet(tm+u(.093,.18),amp*.79,p,u(876,2310),3)

    for tm,theta,R,z,vn,sl,vz,r,j in drops_rim:
        p=np.clip(.135+1.04*np.sin(theta),-.81,.86)
        a=u(.0135,.0375)*np.clip(r,.67,1.15)
        soft_air(tm,a*.54,1021,6536,.00093,.0062,p)
        droplet(tm+.0013,a*.64,u(1473,2425),.00326,.137,p,.00083,.0036)
        # A soft second contact on the apron below the visible edge.
        td=(np.sqrt(vz*vz+2*gravity*(137+z))-vz)/gravity
        soft_air(tm+td,a*.72,943,4918,.00073,.0068,p)
        ricochet(tm+td+.0016,a*.76,p,u(1540,3512),4)
