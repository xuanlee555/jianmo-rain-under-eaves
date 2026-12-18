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
