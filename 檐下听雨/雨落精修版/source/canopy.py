"""Spatial gusts and bending in the original branching network. All local lengths in BU."""
from pathlib import Path
import sys,math,random,json,struct,time,os
import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation
root=Path(__file__).resolve().parent.parent;os.chdir(root)
cam=np.load('cache/camera.npy')
trees=[((-1422,7270,-229),757,.455,1263),((-1220,9280,-211),726,.12,224),((2070,10620,-205),880,-.824,941)]
def binding(index):
    # Replay only the seeds of the authored skeleton to recover connections,
    # including where individual petioles attach. Positions come from the scene.
    pivot,height,direction,seed=trees[index]
    rng=random.Random(seed);r=rng.uniform
    stems=[];leaf=[];ref=[]
    def branch(pt,w,az,ln,n,parent=-1,station=0):
        tag=len(ref);ref.append(-1)
        line=[];a=az;l=ln/8;P=np.array(pt,dtype=float)
        for j in range(9):
            line.append((*P,w*(1-.61*j/8)))
            if j>=3 and j%2 and n<=2 and rng.random()<.74:
                for k in range(rng.randint(2,6)):
                    A=r(-math.pi,math.pi);L=r(27,79);base=P+[r(-18,18),r(-8,8),r(-10,8)]
                    leaf.append((tag,j,*base));r(-.3,.3);r(-.35,.35);r(.12,.27)
            if j in (4,7) and n>0 and rng.random()<.61:branch(P,w*r(.21,.42),a+r(-1.05,1.29),ln*r(.33,.62),n-1,tag,j)
            a+=r(-.132,.125)
            P+=np.array([math.sin(a),r(-.32,.32),math.cos(a)])*l
        line.append((*P,w*.375));ref[tag]=len(stems)
        stems.append((line,parent,station,5-n))
        if n>0:
            for side in [-1,1]:branch(P,w*r(.42,.65),a+side*r(.27,.83),ln*r(.46,.73),n-1,tag,9)
    branch(pivot,height*.133,direction,height,5)
    rest=np.load('cache/rest%d.npz'%index)
    b=rest['points'];v=rest['branch'].astype(float);L=rest['leaves'].astype(float).reshape(-1,4,3)
    assert np.max(abs(b-np.array([i[0] for i in stems])*.01))<1e-5
    assert np.max(abs(L[:,0,:]-np.array(leaf)[:,2:]*.01))<1e-5
    parent=np.array([-1 if a<0 else ref[a] for _,a,_,_ in stems],int)
    station=np.array([j for _,_,j,_ in stems]);depth=np.array([d for _,_,_,d in stems])
    li=np.array([ref[x[0]] for x in leaf]);lj=np.array([x[1] for x in leaf])
    N=len(b);unwrap=v[12*N:].reshape(N,10,6,3)
    d,cap=cKDTree(v[12*N:]).query(v[:12*N])
    assert d.max()<1e-6 and np.max(abs(unwrap.mean(2)-b[:,:,:3]))<1.2e-5
    return b,parent,station,depth,li,lj,unwrap,cap,L
def norm(x):return np.linalg.norm(x,axis=-1)
def unit(x):return x/np.maximum(1e-9,norm(x)[...,None])
def rotate(matrix,v):return np.einsum('...ij,...j->...i',matrix,v)
def project(p,mat):
    a=p@mat[:3,:3].T+mat[:3,3]
    w=p@mat[3,:3]+mat[3,3]
    return (a[...,:2]/w[...,None])*[540,-720]+[540,720]
def ease(q):
    x=np.clip(q,0,1);return x*x*(3-2*x)
def pulse(t,a,up,release):
    return np.exp(-((t-a)/np.where(t<a,up,release))**2)
def field(t,X,arrival,phase):
    # Front crosses camera right to left. Travel time, flanking flow, crown height
    # and local shelter modulate a small set of finite, nonperiodic gusts.
    x,y,z=X.T; tau=t-arrival-5.0
    pressure=(.084*pulse(tau,1.51,.32,.48)+.118*pulse(tau,3.36,.49,.35)
             +.051*pulse(tau,4.31,.22,.55)+.14*pulse(tau,5.12,.37,.32)
             +.90*pulse(tau,5.67,.32,.52)+.31*pulse(tau,6.29,.17,.3)
             +.223*pulse(tau,7.04,.27,.4)+.18*pulse(tau,7.96,.35,.26)
             +.59*pulse(tau,8.57,.37,.47)+.25*pulse(tau,9.12,.19,.37)
             +.296*pulse(tau,10.01,.25,.32)+.145*pulse(tau,10.84,.42,.47))
    pressure+=(.062*pulse(tau,-3.94,.34,.44)+.103*pulse(tau,-2.14,.68,.57)
              +.075*pulse(tau,-1.15,.24,.53)+.091*pulse(tau,.36,.52,.68))
    pressure+=ease((t-16.0)/.40)*(
             .347*pulse(tau,11.64,.33,.47)+.134*pulse(tau,12.32,.26,.30)
             +.46*pulse(tau,13.08,.37,.48)+.235*pulse(tau,13.58,.21,.36)
             +.305*pulse(tau,14.35,.27,.57)+.227*pulse(tau,15.41,.56,.31)+.149*pulse(tau,15.924,.29,.31))
    persistent=ease((tau-4.85)/3.2)
    s=.117*np.sin(6.33*tau+.35*x-.38*z)+.073*np.sin(3.83*tau+.78*z+phase)+.085*np.cos(10.51*tau-.42*y+.5*phase)
    level=pressure*(1+s)+(.026+.122*persistent)*(1+.63*np.sin(2.8*tau+phase))
    return level,persistent
def damped(target,hz,ratio,lag_frames=0):
    # Vectorized exact damped oscillators using zero-order hold at 120Hz.
    dt=1/120; d=2*math.pi*hz; k=d*np.sqrt(1-ratio*ratio)
    e=np.exp(-d*ratio*dt); a=e*np.cos(k*dt); b=e*np.sin(k*dt)/k
    p0=a+d*ratio*b;p1=b;v0=-d*d*b;v1=a-d*ratio*b
    x=np.zeros_like(hz);v=x.copy();out=[]
    for j,goal in enumerate(target):
        u=x-goal;x,v=goal+p0*u+p1*v,v0*u+v1*v
        if j>=120 and not ((j-120)%5):out.append(x.copy())
    return np.array(out)
def dynamics(i,b,dep,li,lj,L):
    rng=np.random.default_rng(3112+i*131)
    n=len(b);P=b[:,:,:3];end=P[:,-1];R=b[:,0,3];length=norm(end-P[:,0]);a=unit(end-P[:,0])
    mid=P[:,6];mx,my,mz=mid.T
    ph=rng.uniform(-math.pi,math.pi,n)
    ar=-.020*(mx+6.5)+.0081*(my-75)-.005*(mz-9)+rng.normal(0,.043,n)
    times=(np.arange(120+5*503+1)-120)/120.
    wind,wet=field(times[:,None],mid,ar,ph)
    # Wide wood is much stiffer, then flexibility increases quickly towards twigs.
    free=1/(1+(R/.079)**2.05)
    flex=(.0058+.166*free)*np.clip((length/2.5)**.24,.62,1.3)*rng.uniform(.78,1.19,n)
    flex[dep==0]=0.
    flex*=np.clip((mz+1.4)/8.4,.42,1)
    divergence=.23*np.sin(.44*mz-.21*mx)+.125*np.cos(my*.8)
    F=unit(np.stack([-np.ones(n),.32+divergence,-.17+.21*np.sin(ph)],1))
    axis=np.cross(a,F)
    gravity=np.cross(a,[0,0,-1.])
    hz=(.73+1.72*free)*rng.uniform(.67,1.29,n)
    damping=rng.uniform(.52,.85,n)
    bend=damped(wind*flex,hz,damping)
    droop=damped((.20*wet+.084*wind)*flex,hz*.72,damping)
    roll=damped(wind*flex*(.21*np.sin(ph)+.136*np.cos(.3*mx)),hz*1.38,damping*.84)
    omega=axis[None,:,:]*bend[:,:,None]+droop[:,:,None]*gravity[None,:,:]+roll[:,:,None]*a[None,:,:]
    # Lightweight leaf-specific axes. Leaf masses follow the carrying branch with a
    # local lag and a fast, damped twist. Rain-loaded tips lean further down.
    local=L[:,0]-P[li,lj];Fleaf=unit(L[:,2]-L[:,0]);span=unit(L[:,1]-L[:,3])
    nl=len(L)
    normal=unit(np.cross(Fleaf,span))
    pressure=(.28+.72*abs(np.sum(normal*F[li],1)))
    rate=rng.uniform(2.47,4.69,nl); damp=rng.uniform(.48,.78,nl)
    jitter=rng.uniform(-.054,.061,nl);angle=rng.uniform(-math.pi,math.pi,nl)
    cluster=ph[li]+.5*lj+angle*.37
    delay=-.020*(L[:,0,0]+6.5)+.0081*(L[:,0,1]-75)-.005*(L[:,0,2]-9)+jitter
    tx=times[:,None]-delay
    angle0=F[li]
    w,wet=field(times[:,None],L[:,0],delay,cluster)
    lift=.132*np.sin(10.3*tx+cluster)+.092*np.sin(15.13*tx+angle)
    wh=damped(w*(.19+pressure*.24+lift),rate,damp)
    wave=damped(w*(.54*np.sin(cluster)+.41*np.sin(tx*14.33+angle)+.15*np.cos(20.6*tx+angle)),rate*1.09,damp)
    rain=damped(wet*rng.uniform(.016,.18,nl),rate*.46,damp)
    wleaf=wh[:,:,None]*np.cross(Fleaf,angle0)+rain[:,:,None]*np.cross(Fleaf,[0.,0.,-1.])+wave[:,:,None]*Fleaf
    return omega,wleaf
def pc2(path,count,nt):
    f=open(path,'wb');f.write(struct.pack('<12siiffi',b'POINTCACHE2\0',1,count,1.,1.,nt))
    return f
def build(i,folder,strength,frames):
    tic=time.time()
    b,pa,st,dep,li,lj,shell,cap,L=binding(i)
    fn='cache/dynamics%d.npz'%i
    if not os.path.exists(fn) or len(np.load(fn)["bend"])!=504:
        o,l=dynamics(i,b,dep,li,lj,L)
        np.savez(fn,bend=o.astype('f'),tips=l.astype('f'))
        del o,l
    ar=np.load(fn);omega=ar['bend'];tips=ar['tips']
    P=b[:,:,:3];N=len(P)
    h=np.diff(P,axis=1);lengths=norm(h)
    free=1/(1+(b[:,0,3]/.18)**2)
    u=np.arange(1,10)[None,:]/9
    # The basal third of scaffold branches remains clamped. The rotation
    # accumulates along each flexible distal segment, preserving segment lengths.
    lock=np.clip((b[:,0:1,3]-.20)*.84,0,.44)
    weight=np.clip((u-lock)/(1-lock),0,1)
    weight=weight**1.54
    discs=shell-P[:,:,None,:]
    identity=np.broadcast_to(np.eye(3),(N,3,3))
    g=[np.where(dep==k)[0] for k in range(6)]
    bx=pc2(folder/f'tree{i}.pc2',N*72,len(frames))
    lx=pc2(folder/f'leaf{i}.pc2',len(L)*6,len(frames))
    leaf_arm=L[:,0]-P[li,lj]
    local=L-L[:,:1]
    lateral=unit(L[:,1]-L[:,3])*.0025
    stats=[];branch=[];leaves=[];length_error=[];joints=[]
    for f in frames:
        delta=Rotation.from_rotvec((omega[f-1,:,None,:]*weight[...,None]*strength).reshape(-1,3)).as_matrix().reshape(N,9,3,3)
        Q=P.copy();rot=np.empty((N,10,3,3));rot[:,0]=identity
        for depth,k in enumerate(g):
            if depth:
                Q[k,0]=Q[pa[k],st[k]]
                rot[k,0]=rot[pa[k],st[k]]
            rot[k,1:]=rot[k,:1]@delta[k]
            Q[k,1:]=Q[k,:1]+np.cumsum(rotate(rot[k,1:],h[k]),axis=1)
        U=(Q[:,:,None,:]+np.einsum('nsij,nsvj->nsvi',rot,discs)).reshape(-1,3)
        foil=Rotation.from_rotvec(tips[f-1]*strength).as_matrix()
        br=rot[li,lj]
        ends=Q[li,lj]
        bl=br@foil
        base=ends+rotate(bl,leaf_arm)
        V=base[:,None,:]+np.einsum('nij,nvj->nvi',bl,local)
        normal=rotate(bl,lateral)
        # Slender petioles join the offset leaf bases to their load-bearing joint.
        root_pts=np.stack([ends+normal,ends-normal],1).reshape(-1,3)
        B=np.vstack([U[cap],U]).astype('<f')
        leaf=np.vstack([V.reshape(-1,3),root_pts]).astype('<f')
        bx.write(B.tobytes());lx.write(leaf.tobytes())
        branch.append(Q.astype('f'));leaves.append(V[:,2].astype('f'))
        length_error.append(np.max(abs(norm(np.diff(Q,axis=1))-lengths)))
        nonroot=dep>0
        joints.append(np.max(norm(Q[nonroot,0]-Q[pa[nonroot],st[nonroot]])))
    bx.close();lx.close()
    np.savez(folder/f'poses{i}.npz',joints=np.array(branch),tips=np.array(leaves),frames=frames,depth=dep)
    print(i,N,len(L),'max segment error mm',max(length_error)*100,'max split error mm',max(joints)*100,'seconds',round(time.time()-tic,2),flush=True)
if __name__=='__main__':
    name,amp,option=sys.argv[1:4]
    folder=Path('cache')/name;folder.mkdir(exist_ok=True)
    frames=list(range(1,505)) if option=='all' else list(range(115,505,2))
    for i in range(3):build(i,folder,float(amp),frames)
