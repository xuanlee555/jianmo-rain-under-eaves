"""Drive the capillary wave simulation and outlet head with measured particle impacts."""
from basin import *
from timeline import rain_hits
from scipy.ndimage import gaussian_filter1d as blur
from scipy.spatial import Delaunay
import subprocess,sys
def sample_sum(t,q,events):
    return np.histogram(events,bins=np.r_[t-.5/fps,t[-1]+.5/fps],weights=q)[0]
def run(N=457,M=1120,res=1.28,alt=0):
    sep,sub,pace,gain,*bore=np.loadtxt(branch/'settings.txt')
    hits=np.loadtxt(branch/'impact.csv',delimiter=',',skiprows=1)
    hits=hits[np.hypot(hits[:,1]+63,hits[:,2])<242.65]
    hits=hits[np.argsort(hits[:,0])]
    sec=np.arange(frames)/24
    r=sep**3
    ext=np.hypot(hits[:,1],hits[:,2])
    h0=hits[:,0].copy()
    # A rear outlet below the camera field limits high water. The visible lip is not clamped.
    a=angles(M)
    C=crest(a)
    area=pi*243.11**2
    for it in range(3):
        incoming=sample_sum(sec,np.full(len(hits),r),hits[:,0])
        for d in drops:
            if not d['k']:incoming[int(round(d['t']*24))]+=4*pi/3*d['r']**3
        for t,_,_,r0 in rain_hits:
            if t<20.974:incoming[round(t*24)]+=4*pi/3*r0**3
        level=np.zeros(frames);out=np.zeros(frames);relief=np.zeros(frames)
        for i in range(1,frames):
            h=level[i-1]
            # Free broad-crested weir. The covered rear drainage path represents the out-of-shot return.
            out[i]=1.68*np.sqrt(.001)*np.sum(np.maximum(0,h-C)**1.5)*(2*pi*257/M)*1000*pace/fps
            relief[i]=min(1520.,300.*max(0,h-2.64)**1.425)*1000*pace/fps
            level[i]=h+(incoming[i]-out[i]-relief[i])/area
        H=np.interp(h0,sec,level)
        hits[:,0]=h0-H/np.maximum(100.,pace*hits[:,3])
        hits[:,1:3]+=(-H/np.maximum(230.,hits[:,3]))[:,None]*hits[:,4:6] if it==2 else 0
    np.savetxt(branch/('inflow_'+option+'.csv'),np.column_stack([sec,level,incoming/1000,relief/1000,out/1000]),delimiter=',',fmt='%.6f',header='seconds,height_mm,input_ml,return_ml,lip_ml',comments='')
    # Stream pressure field, at the main jet plus detached side flows.
    q=np.clip(hits[:,3]/1990,.19,1.41)
    core=np.exp(-np.power(ext/36.,2))
    center=np.zeros((frames,4))
    def mean(weights):return blur(sample_sum(sec,weights,hits[:,0]),.809)
    denom=mean(core*q)
    for j in (0,1):center[:,j]=mean(core*q*hits[:,j+1])/np.maximum(denom,1)
    center[:,2]=mean(q*core)*r*fps/pace/675000
    center[:,3]=mean(q*(1-core))*r*fps/pace/270000
    rng=np.random.default_rng(3144)
    impacts=[]
    spray=[]
    for d in drops:
        if d['k']:continue
        rad=d['r'];b=d['bounce']
        impacts.append((d['t']-.006,d['x'],d['y'],(145+77*b)*(rad/3.05)**1.32,3.47+rad*.4,2.25))
        impacts.append((d['t']+.068,d['x'],d['y'],-48*(rad/3),3.24,2.41))
        if b>.48:impacts.append((d['t']+.211+.049*b,d['x']+.75,d['y']-.26,37*b,2.3,2.36))
    for t,x,y,s in rain_hits:impacts.append((t,x,y,97*(s/.60)**1.54,2.16+s*.58,2.2))
    events=np.column_stack([hits[:,:3],4.1*r/15.625*q*rng.uniform(.54,1.33,len(q)),np.full(len(q),2.78),np.full(len(q),3.01)])
    # Spray leaves an actual occupied patch, then returns under gravity and launches smaller rings.
    sel=(rng.random(len(hits))<r/1500.)&(hits[:,0]>10.47)
    for t,x,y,vz,dx,dy,idx in hits[sel]:
        w=np.clip((vz-900)/1172,.25,1.07)
        h0=np.interp(t,sec,level)
        radius=math.hypot(x,y)
        ang=math.atan2(y,x)+rng.uniform(-1.78,1.78)
        dist=rng.uniform(3.7,11.64)
        x+=dist*cos(ang);y+=dist*sin(ang)
        speed=rng.uniform(61,239)*w;up=rng.uniform(62,230)*w*(1.23 if rng.random()<.14 else .89)
        dur=2*up/gravity
        vx=speed*cos(ang)+dx*.05;vy=speed*sin(ang)+dy*.054
        rad=rng.uniform(.23,.89)**1.19*(1.27 if rng.random()<.16 else 1.)
        if math.hypot(x+63+dur*vx,y+dur*vy)>241:continue
        spray.append((t,x,y,vx,vy,up,rad,dur,h0))
        impacts.append((t+dur,x+dur*vx,y+dur*vy,16*rad**1.4,1.96,2.32))
    np.vstack([np.array(impacts),events]).astype('f').tofile(str(poolfile)+'_imp.bin')
    np.save(branch/'projectedHits.npy',hits.astype('f'))
    with open(root/'logs'/f'wave_{case}_{option}.log','w') as log:
        subprocess.run([str(root/'cache'/'ripple'),str(poolfile)+'_imp.bin',str(poolfile)+'.bin',str(N)],stdout=log,check=True)
    field=np.memmap(str(poolfile)+'.bin',dtype='f',mode='r',shape=(frames,N,N))
    assert np.isfinite(field).all()
    # A near-uniform disk with an exact closed outer ring. Its last M points are shared with the film.
    y,x=np.mgrid[-242:242:res,-242:242:res]
    inside=x*x+y*y<(242-res*.72)**2
    coords=np.column_stack([np.r_[x[inside],242*np.sin(a)]-63,np.r_[y[inside],-242*np.cos(a)]])
    tri=Delaunay(coords).simplices
    np.savez(branch/'disk.npz',coords=coords.astype('f'),tri=tri.astype('i'))
    spec=[]
    for i in range(30):
        az=rng.uniform(-pi,pi);L=8.9*6.5**(i/29.)
        w=twopi/L
        spec.append((w*cos(az),w*sin(az),rng.uniform(0,twopi),np.sqrt(gravity*w+10870*w**3),.021*(L/8.9)**.93))
    idx=index_grid(236*np.sin(a)-63,-236*np.cos(a),N)
    edge=np.stack([bilinear(d,idx) for d in field])
    wash=blur(blur(edge,.79,axis=0),2.1,axis=1,mode='wrap')
    # Wind and reflected, long waves affect thin sheets most at the lip.
    for i,t in enumerate(sec):
        w=.56*shower(t)+.16*wind(t)
        wash[i]+=w*(.87*np.sin(10.1*a+6*t+np.sin(4*a))+.47*np.cos(22*a-9.64*t)+.29*np.sin(37*a+14.63*t))
    head=level[:,None]-C[None,:]+1.18*wash
    head=blur(head,1.09,axis=0)
    np.savez(poolfile,level=level.astype('f'),center=center.astype('f'),head=head.astype('f'),wash=wash.astype('f'),spec=np.asarray(spec,'f'),spray=np.array(spray,'f'),M=M,N=N,coords=coords.astype('f'),tri=tri.astype('i'))
    print('PASS waves',case,option,len(coords),len(tri),len(spray),'peaks',np.round([field.min(),field.max()],3))
    for i in range(288,504,12):
        print('%6.2f   %5.2f mm   %4.0f mL/s   %5.1f mm wet   %5.2f rms   %5.2f %5.2f   peak pressure centroid %5.2f,%5.2f '%(
             sec[i],level[i],incoming[i]*24/(pace*1e3),np.mean(head[i]>0)*2*pi*256,np.std(field[i]),field[i].min(),field[i].max(),*center[i,:2]))
if __name__=='__main__':run(*([int(sys.argv[1]),int(sys.argv[2]),float(sys.argv[3])] if len(sys.argv)>1 else []))
