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
