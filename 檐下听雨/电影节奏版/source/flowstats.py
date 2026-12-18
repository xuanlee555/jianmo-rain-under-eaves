import numpy as np
data=[]
for f in range(1,133):
    a=np.fromfile('cache/flow%03d.bin'%f,'f').reshape(-1,6)
    cols=[]
    for top,low in [(432,378),(292,238),(143,2)]:
        q=a[(a[:,2]<top)&(a[:,2]>low)&(np.hypot(a[:,0],a[:,1])<73),2]
        hist,_=np.histogram(q,bins=round((top-low)/6),range=(low,top))
        cols.extend([len(q),hist.min()])
    data.append([f+132,(f+131)/24,*cols])
np.savetxt('check/水股截面.csv',data,fmt=['%i','%.4f']+['%i']*6,delimiter=',',header='frame,seconds,upper,min_bin_particles,middle,min_bin_particles,lower,min_bin_particles',comments='')
