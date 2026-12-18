"""Garden seen along the rain chains. Coordinates here in mm, same as the hero asset.
Uses the existing two chains, bowls, airlight backdrop and replacement physical paving.
"""
for o in list(group.objects):
    if o.name.split('.')[0] not in ('雨幕｜天际','远盏','远链','庭钵','水光'):
        bpy.data.objects.remove(o,do_unlink=True)
env_rng=random.Random(27133)
rand=env_rng.uniform
def key_socket(c,seq):curve(c,seq)
def haze_material(name,color,fog,wetness=.18,metal=.075,warm=False):
    m,b=mat(name);inp(b,Base_Color=(*color,1),Metallic=metal,Roughness=.51,Coat_Weight=wetness,Coat_Roughness=.169)
    fogval=[(0,fog*.82),(1.92,fog*.82),(3.89,fog*.96),(5.48,fog*.91),(6.33,fog*1.12),(7.88,fog*1.28),(9.29,fog*1.49),(11,fog*1.39)]
    skycol=(.793,.95,1.065,1) if not warm else (.94,.933,.89,1)
    inp(b,Emission_Color=skycol);key_socket(b.inputs['Emission Strength'],fogval)
    key_socket(b.inputs['Coat Weight'],[(0,.61*wetness),(3.8,wetness),(6.2,1.07*wetness),(9.2,1.83*wetness)])
    m.cycles.emission_sampling='NONE'
    return m
def cuboids(name,specs,m,bevel=0):
    vs=[];tg=[]
    unit=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]],float)
    quads=np.array([(3,2,1,0),(4,5,6,7),(1,5,4,0),(2,6,5,1),(3,7,6,2),(0,4,7,3)])
    tri=np.vstack((quads[:,[0,1,2]],quads[:,[2,3,0]]))
    for x,y,z,w,d,h,*q in specs:
        V=unit*np.array([w,d,h])*.5
        if q:
            a=q[0]
            V=V@np.array([[cos(a),sin(a),0],[-sin(a),cos(a),0],[0,0,1]])
        vs.extend(V+[x,y,z]);tg.extend(tri+len(vs)-8)
    o=mesh(name,np.array(vs),np.array(tg),m,False)
    if bevel>0:
        mo=o.modifiers.new('磨钝边角','BEVEL');mo.width=bevel*.01;mo.segments=2;mo.limit_method='ANGLE'
    return o
def lathe(name,X,Y,z,profile,m,n=72,petals=0):
    a=np.arange(n)[None,:]*twopi/n
    r=np.array(profile)[:,0,None]*(1+.03*np.cos(a*petals) if petals else 1.)
    h=np.array(profile)[:,1,None]+np.sin(2*a)*.06
    V=np.stack([X+r*np.sin(a),Y-r*np.cos(a),z+h],2).reshape(-1,3)
    return mesh(name,V,grid(len(profile),n),m)
def op(kind,one=None,two=None,x=-300,y=0):
    nd=node('Math',x,y);nd.operation=kind
    for j,x0 in enumerate([one,two]):
        if isinstance(x0,(float,int)):nd.inputs[j].default_value=x0
        elif x0 is not None: nt.links.new(x0,nd.inputs[j])
    return nd
def stone_shader(name,tone):
    m,b=mat(name)
    inp(b,Base_Color=(.035,.047,.053,1),Roughness=.31,Metallic=.16,Coat_Weight=.53,Coat_Roughness=.101,Emission_Color=(.017,.021,.023,1),Emission_Strength=1.)
    m.cycles.emission_sampling='NONE'
    geo=node('NewGeometry',-2180,430)
    broad=noise(geo,0,.82,-1850,400,4.6)
    basecols=[(.25,(.022,.026,.03)),(.50,(.061,.066,.07)),(.70,(.101,.091,.08)),(.86,(.17,.185,.193))]
    if tone<1:basecols=[(x,tuple(a*tone for a in c)) for x,c in basecols]
    pal=ramp(broad,0,basecols,-1410,500);ln(pal,0,b,'Base Color')
    detail=noise(geo,0,14.,-1870,100,4)
    bump=node('Bump',-655,165);ln(detail,0,bump,'Height');inp(bump,Strength=.34,Distance=.012)
    key_socket(b.inputs['Roughness'],[(0,.285),(2.98,.289),(5.86,.223),(8.41,.143),(11,.138)])
    key_socket(b.inputs['Coat Weight'],[(0,.18),(2.85,.26),(4.3,.46),(5.51,.49),(7,.69),(9.2,.88),(11,.95)])
    key_socket(b.inputs['Coat Roughness'],[(0,.115),(3.02,.102),(5.82,.066),(8.1,.072),(10.3,.059)])
    ns=node('TexNoise',-1810,-220);ns.noise_dimensions='4D';ln(geo,0,ns,0)
    inp(ns,Scale=2.96,Detail=3.3,Roughness=.57)
    curve(ns.inputs['W'],[(0,0),(2,.022),(4,.49),(5.55,.96),(6.7,2.38),(9.07,6.9),(11,10.9)])
    # Expanding circular waves around many independent rain contacts; the print breaks up the lantern.
    vo=node('TexVoronoi',-1850,-750);vo.voronoi_dimensions='2D';vo.feature='F1';inp(vo,Scale=.61);ln(geo,0,vo,0)
    phase=op('MULTIPLY',vo.outputs[1],15.,-1510,-670)
    wave=op('MULTIPLY',vo.outputs[0],37.,-1510,-466)
    total=op('ADD',wave.outputs[0],phase.outputs[0],-1300,-590)
    clock=op('SUBTRACT',total.outputs[0],0.,-1100,-627)
    curve(clock.inputs[1],[(0,0),(2,.3),(4.4,21.),(5.71,31.),(8.91,80.),(11,124.)])
    ring=op('SINE',clock.outputs[0],None,-890,-630)
    edge=op('MULTIPLY',vo.outputs[0],-1.91,-1450,-909)
    env=op('ADD',edge.outputs[0],1.,-1142,-899);env.use_clamp=True
    height=op('MULTIPLY',env.outputs[0],ring.outputs[0],-704,-812)
    h=op('ADD',ns.outputs[0],height.outputs[0],-506,-501)
    waterbump=node('Bump',-214,-110);inp(waterbump,Strength=.33,Distance=.0128)
    curve(waterbump.inputs['Strength'],[(0,.025),(1.56,.028),(3.88,.17),(5.16,.145),(6.12,.25),(7.7,.38),(9.68,.74),(11,.68)])
    ln(h,0,waterbump,'Height');ln(bump,0,waterbump,'Normal');ln(waterbump,0,b,'Normal');ln(waterbump,0,b,'Coat Normal')
    return m
collection('05   雨庭石板与回廊')
gZ=-244.
paving=stone_shader('积水的青石板',1.)
slate=stone_shader('旧檐阶｜雨痕',.71)
cracks=haze_material('石板缝',(.005,.007,.006),.017,.04)
cuboids('青石地基',[(0,6390,gZ-64,10800,13000,68)],cracks)
slabs=[]
for j in range(24):
    pos=-2790+rand(-260,100)
    while pos<2740:
        dx=rand(465,905)
        center=pos+dx/2
        slabs.append((center,392+j*520,gZ-26+rand(-1.05,1.05),dx-6,516,52,rand(-.002,.002)))
        pos+=dx
cuboids('石板路｜疏密错缝',slabs,paving,2.8)
for j in range(4):
    steps=[]
    for i in range(11):
        steps.extend([(-503-220*j,822+i*786,gZ+43*j+15,220,777,51)])
    cuboids('廊阶｜石檐',steps,slate,5.)
wood=haze_material('深漆回廊',(.045,.029,.019),.108,.25,.045,True)
post=haze_material('石栏柱',(.058,.055,.05),.105,.17)
coping=haze_material('青瓦',(.032,.039,.042),.124,.31)
wall=haze_material('雾中粉墙',(.24,.29,.317),.146,.02)
cuboids('左廊｜沿石',[(-868,5070,-34,96,8710,47)],post,5)
piles=[];rails=[]
for i in range(11):
    Y=1110+801*i
    piles.extend([(-838,Y,104,76,79,305),(-838,Y,236,92,96,31),(-838,Y,263,76,79,24)])
    for j in range(8):rails.append((-828,Y+(j+.5)*100,99,27,34,161))
cuboids('廊桥｜栏柱',piles,post,4.2)
cuboids('廊桥｜栏杆',rails+[(-836,5400,166,48,8710,36),(-836,5400,17,35,8710,35)],wood,3.7)
# A muted cloister on the right; the roof and vertical columns recede into white air.
cols=[]
for i in range(10):
    yrow=5050+940*i
    cols.extend([(810,yrow,348,118,113,718),(792,yrow,43,168,166,118)])
cuboids('东廊｜立柱',cols,wood,5.2)
cuboids('东廊｜廊下',[(1309,9445,-104,1160,9960,293),(1382,9445,302,163,9780,732)],wall,4)
cuboids('东廊｜梁架',[(789,9445,641,426,10200,125),(615,9445,713,106,10220,96)],coping,3.8)
battens=[];roof=[]
for i in range(108):
    yrow=4416+i*93.0
    roof.append([(501,yrow,720),(627,yrow,738),(882,yrow,788),(1221,yrow,946),(1481,yrow,1112)])
    battens.append((1024,yrow,333,45,28,618))
tube('东廊｜瓦沟',roof,47,coping,False,2)
cuboids('东廊｜透窗木格',battens,wood,2)
# Repeat the reflected highlights above using low luminous paper behind the wood.
window=emission('廊内反光',(.31,.189,.094))
cuboids('东廊｜斜阳透窗',[(1087,10650,274,24,3300,320)],window)
collection('06   灯笼与石庭')
pedestal=haze_material('湿石｜石灯座',(.051,.055,.049),.079,.24)
frame=haze_material('铜灯骨架',(.052,.031,.011),.056,.22,.48,True)
paper,b=mat('庭灯｜透纸','Emission');inp(b,Color=(1.3,.569,.168,1))
paper.cycles.emission_sampling='NONE'
curve(b.inputs['Strength'],[(0,.85),(3,.86),(5,.915),(5.91,.81),(6.39,.93),(7.11,.92),(8.1,.98),(8.92,.865),(9.27,.956),(11,.936)])
geo=node('NewGeometry',-993,270);fiber=noise(geo,0,4.1,-761,218,4)
papergrad=ramp(fiber,0,[(.18,(.59,.216,.052)),(.48,(1.27,.585,.19)),(.78,(1.93,.98,.32))],-380,309);ln(papergrad,0,b,'Color')
def lantern(lx,ly,floor,scale,lit,capmat):
    def column(name,poly,m,petals=0,n=60):
        return lathe(name,lx,ly,floor,[(a*scale,h*scale) for a,h in poly],m,n,petals)
    column('台座｜石灯',[(.1,1),(126,1),(130,16),(121,33),(95,44),(90,63),(59,75),(51,120),(58,188),(67,194),(69,206),(94,216),(103,226),(134,237),(138,259),(126,275),(97,279),(1,279)],pedestal,6)
    column('灯窗｜暖纱',[(1,275),(96,275),(96,456),(1,456)],lit,n=8)
    column('灯顶｜曲檐',[(1,449),(177,447),(203,458),(210,472),(198,475),(157,482),(142,495),(123,510),(78,543),(38,587),(32,600),(41,607),(39,617),(22,621),(20,630),(31,650),(24,668),(7,686),(1,698)],capmat,8)
    rods=[]
    for i in range(8):
        a=i*twopi/8
        rods.append((lx+scale*96*sin(a),ly-scale*96*cos(a),floor+363*scale,12*scale,12*scale,182*scale))
    cuboids('灯格｜竖棂',rods,frame)
    column('灯窗｜上沿',[(81,419),(105,419),(105,431),(81,431)],frame,n=8)
    column('灯窗｜下沿',[(84,286),(104,286),(104,301),(84,301)],frame,n=8)
lantern(31,6300,gZ,.817,paper,coping)
dim_light=emission('远灯微光',(.371,.292,.192))
lantern(-920,9990,gZ,.638,dim_light,wall)
# Original lotus silhouettes continue at their actual depths, with shaded stone bases.
farrock=haze_material('雾庭｜钵',(.026,.031,.029),.026,.32,.08)
farrock2=haze_material('雾庭｜钵远',(.041,.039,.032),.093,.24)
farpool=haze_material('雾庭｜流水面',(.067,.092,.117),.118,.53,.42)
for o in s.objects:
    if o.name.startswith('庭钵'):
        o.data.materials[0]=farrock if o.name=='庭钵' else farrock2
    if o.name.startswith('水光'):o.data.materials[0]=farpool
for i,(u,Y,sz) in enumerate([(.389,2480,1.),(.325,5050,.81)]):
    X=at(u,.53,Y)[0]
    lathe('钵座｜雨庭',X,Y,gZ-2,[(3,0),(143*sz,0),(147*sz,13),(139*sz,25),(126*sz,25),(119*sz,36),(1,36)],farrock if not i else farrock2)
# Tree meshes inherit a smoothly varying bend. Leaves and branches use identical anchors.
collection('07   树风')
def joint(name,container,pivot,amount=1.,phase=0.):
    carrier=obj(name,None)
    carrier.location=Vector(pivot)*.01
    for ob in container:
        ob.parent=carrier;ob.location=-carrier.location
    for f in range(1,270,3):
        t=(f-1)/24-phase
        a=amount*(.0041*sin(t*2.43+phase*13)+.0051*sin(t*3.58)+gust(t)*(.042+.013*cos(t*9.72+phase)))
        carrier.rotation_euler=(.29*a,-a,.24*a)
        carrier.keyframe_insert('rotation_euler',frame=f)
    return carrier
tree_bark=haze_material('树皮｜沾雨',(.047,.032,.021),.174,.19)
tree_leaf=haze_material('槭叶｜雨绿',(.068,.105,.049),.161,.19)
tree_far=haze_material('远林｜风',(.078,.103,.089),.265,.13)
shrub=haze_material('庭石｜苔衣',(.078,.089,.061),.118,.09)
def tree_trunk(pivot,height,direction,bark,green,seed,amp):
    rng=random.Random(seed);r=rng.uniform
    paths=[];sheets=[];tri=[]
    def branch(pt,w,az,ln,n):
        line=[];a=az;l=ln/8;P=np.array(pt,dtype=float)
        for j in range(9):
            line.append((*P,w*(1-.61*j/8)))
            if j>=3 and j%2 and n<=2 and rng.random()<.74:
                for k in range(rng.randint(2,6)):
                    A=r(-pi,pi);L=r(27,79);index=len(sheets);base=P+[r(-18,18),r(-8,8),r(-10,8)]
                    V=np.array([cos(A)*.84,r(-.3,.3),sin(A)])*L
                    H=np.array([-sin(A),r(-.35,.35),cos(A)])*L*r(.12,.27)
                    sheets.extend([base,base+V*.4+H,base+V,base+V*.45-H])
                    tri.extend([[index,index+1,index+2],[index,index+2,index+3]])
            if j in (4,7) and n>0 and rng.random()<.61:branch(P,w*r(.21,.42),a+r(-1.05,1.29),ln*r(.33,.62),n-1)
            a+=r(-.132,.125)
            P+=np.array([sin(a),r(-.32,.32),cos(a)])*l
        line.append((*P,w*.375))
        paths.append(line)
        if n>0:
            for side in [-1,1]:branch(P,w*r(.42,.65),a+side*r(.27,.83),ln*r(.46,.73),n-1)
    branch(pivot,height*.133,direction,height,5)
    trunk=tube('覆雨｜槭枝',paths,1,bark,False,1)
    leaves=mesh('积露｜叶片',np.array(sheets),np.array(tri),green,False)
    joint('迎风｜枝枢',[trunk,leaves],pivot,amp,rand(-.04,.29))
tree_trunk((-1422,7270,-229),757,.455,tree_bark,tree_leaf,1263,1.)
tree_trunk((-1220,9280,-211),726,.12,tree_far,tree_far,224,.68)
tree_trunk((2070,10620,-205),880,-.824,tree_far,tree_far,941,.71)
for i in range(4):
    thicket=[];Y=rand(6400,11930)
    for j in range(57):
        side=rand(-1620,-612) if i<2 else rand(357,1730)
        k=rand(52,210);thicket.append((side,Y+rand(-452,451),gZ+rand(-25,44),k,k*rand(.67,1.22),k*rand(.64,1.83),rand(-.46,.46)))
    sprig=mesh('庭石｜苔与灌木',*balls(thicket,8),shrub if i%2==0 else tree_far)
    joint('簌动的灌木',[sprig],(-990 if i<2 else 810,Y,gZ),.36,rand(-.4,.35))
