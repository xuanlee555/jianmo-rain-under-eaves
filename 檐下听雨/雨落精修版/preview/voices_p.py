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
    if sfx=='Q':
        g*=.83;hz*=1.13;d2*=1.48
    if sfx=='R':
        g*=1.092;d2*=.78;attack*=1.16
    w=1.06 if sfx=='P' else (.877 if sfx=='Q' else .702)
    # Air displaced by the approaching liquid and a soft contact before the louder closure.
    soft_air(t0-.0013,a*.057,1190,7401,.00115,.00341,pan)
    soft_air(t0+.0006,a*.074,672,3617,.0031,.00923,pan-.041,249)
    soft_air(t0+.0029,a*.083,1511,7612,.00274,.0103,pan+.031,226)
    soft_air(t0+.0047,a*.051,592,2826,.00386,.0157,pan-.017,153)
    # Damped expanding-bubble mode, paired with a slightly later smaller entrainment.
    droplet(t0+delay,a*w,hz,tau,g,pan,attack,bend,.044)
    droplet(t0+delay*.76,a*.274,hz*[1.96,1.44,1.81,2.005,1.72][j],.0064,g*.592,pan-.023,.00134,.0069,.035)
    droplet(t0+d2,a*(.196 if sfx=='P' else .332),hz*[1.42,.861,1.02,1.54,.927][j],tau*.62,g*.54,pan+.021,.00172,bend*.67)
    # Tighter sprays are brighter, the large drops shed a more sustained body.
    if sfx in ('Q','R'):
        droplet(t0+delay+.0063,a*.212,hz*.701,.0129,.276,pan,.00272,.0067)
        soft_air(t0+.010,a*.078,767,4822,.0048,.0238,pan-.063,173)
    if sfx=='R':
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
