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
        if sty=='J':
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
