"""The one shared action / foley clock, in projected time. Gravity retains the original high-speed take."""
from pathlib import Path
import numpy as np,os,math,random,sys
from math import sin,cos,sqrt,pi
from meshes import ramp,smooth,rot,twopi
root=Path(__file__).resolve().parent.parent
os.chdir(root)
fps=24
frames=504
duration=frames/fps
pace=.3888
gravity=9810*pace**2
option=os.getenv('CUT','A')
# Time, drain azimuth, radius, accumulation time, initial speed, lateral impulse and rebound.
# Supplying contact time makes the audio clock and numerical splash solver use the same event.
openings={
'A':[(.709,-.942,3.29,.404,27.,4.24,1.),(2.666,.695,2.46,.643,22.,-8.65,.39),(3.753,-.471,2.88,.432,38.,3.11,.58),(6.131,1.126,3.48,.753,23.,-6.24,.84)],
'B':[(.667,-1.038,3.38,.391,29.,2.28,1.),(2.166,.581,2.13,.739,31.,-6.1,.31),(3.042,-.71,2.75,.386,24.,6.24,.62),(4.873,.882,3.24,.571,23.,-5.31,.9),(6.321,-.614,2.58,.412,29.,2.37,.42)]}
opening=openings[option]
def pending(t,k,a,r,grow,v0,kick,bounce,index):
    z0=157+140*k-4.35-1.69*r
    z1=.51*r if k==0 else 157+140*(k-1)+29
    y0=-20.89*cos(a);x0=20.89*sin(a)
    fall=(sqrt(v0*v0+2*gravity*(z0-z1))-v0)/gravity
    dy=-.075*y0/fall+(2.17*sin(index*3.75))
    return dict(t=t,k=k,angle=a,r=r,grow=grow,v=v0,vx=kick,vy=dy,bounce=bounce,index=index,
          x0=x0,y0=y0,z0=z0,release=t-fall,x=x0+kick*fall,y=y0+dy*fall,z=z1)
drops=[pending(t,0,a,r,grow,v,kick,re,j) for j,(t,a,r,grow,v,kick,re) in enumerate(opening)]
for k,sequence in enumerate([
  [7.083,7.752,8.158,8.814,9.229,9.64,9.891,10.299,10.606,10.792,11.089,11.356,11.547,11.92,12.157,12.272,12.513,12.826,12.997],
  [7.551,8.353,9.062,9.506,9.873,10.146,10.598,10.868,11.061,11.216,11.529,11.752,11.966],
  [7.302,8.042,8.453,8.912,9.311,9.66,9.953,10.169,10.424,10.638,10.883,11.018]]):
    for j,t in enumerate(sequence):
        a=[-1.02,.37,.91,-.59,1.32,-.36][(j+2*k)%6]+rot[k]
        r=2.53+.653*sin(3.76*j-1.33*k)+.253*cos(1.34*j+1.25*k)
        drops.append(pending(t,k,a,r,.269+.07*sin(6*j+1.53*k),25+7.4*sin(j),-6*sin(a)+3.48*cos(1.51*j),.47+.31*cos(4.61*j),len(drops)))
def swell(t):
    return (.087*math.exp(-((t-16.87)/.54)**2)-.089*math.exp(-((t-17.58)/.35)**2)
        +.115*math.exp(-((t-18.21)/.46)**2)-.071*math.exp(-((t-18.92)/.4)**2)
        +.067*math.exp(-((t-19.60)/.41)**2)-.065*math.exp(-((t-20.14)/.32)**2)
        +.083*math.exp(-((t-20.84)/.36)**2))
def wind(t):
    return sum(amp*math.exp(-((t-when)/(up if t<when else release))**2) for when,amp,up,release in [
     (1.06,.062,.34,.44),(2.86,.103,.68,.57),(3.85,.075,.24,.53),(5.36,.091,.52,.68),
     (6.51,.084,.32,.48),(8.36,.118,.49,.35),(9.31,.051,.22,.55),(10.12,.14,.37,.32),
     (10.67,.90,.32,.52),(11.29,.31,.17,.30),(12.04,.223,.27,.40),(12.96,.18,.35,.26),
     (13.57,.59,.37,.47),(14.12,.25,.19,.37),(15.01,.296,.25,.32),(15.84,.145,.42,.47),
     (16.64,.347,.33,.47),(17.32,.134,.26,.30),(18.08,.46,.37,.48),(18.58,.235,.21,.36),
     (19.35,.305,.27,.57),(20.41,.227,.56,.31),(20.924,.149,.29,.31)])
def shower(t,d=0):
    a=t+.79*d
    density=.046*smooth(a,7.33,8.64)+.103*smooth(a,8.81,10.02)+.244*smooth(a,10.31,11.91)+.285*smooth(a,11.48,13.82)+.206*smooth(a,13.36,15.34)
    return density*(1+.9*swell(t)+.044*sin(4.7*t+.3*d)-.10*math.exp(-((t-10.18)/.43)**2))
rg=random.Random(7536)
rain=[]
# At the eave, the first gust is visible at the rear before drops reach the bowl.
# Entries are measured at the z=0 plane, and carry their own terminal speed.
for count,d,rx,ry,v0,v1,lo,hi,L0,L1 in [
  (6580,0,(-515,260),(-479,580),1310,2090,.225,.514,3.1,10.8),
  (6690,.53,(-636,336),(552,1650),1250,2060,.304,.651,5.8,14.9),
  (4660,1.,(-844,420),(1660,3120),1210,2170,.44,.821,7.6,18.4)]:
    for i in range(count):
        T=rg.uniform(6.0,21.73)
        if rg.random()>shower(T,d):continue
        x=rg.uniform(*rx);y=rg.uniform(*ry)
        speed=rg.uniform(v0,v1)
        slant=.046+.031*smooth(T,8,12.4)+.079*wind(T-.24)+.016*sin(2.13*T)+rg.uniform(-.016,.023)
        if abs(y)<59 and abs(x+slant*261)<65:continue
        r=rg.uniform(lo,hi)
        length=rg.uniform(L0,L1)
        rain.append((T,x,y,speed,slant,r,length,d))
rain.sort()
# Each rain streak hitting the pool contributes a matching wave. Outside streaks travel on.
rain_hits=[(t,x,y,r) for t,x,y,v,a,r,L,d in rain if math.hypot(x+63,y)<241.8]
# Rain that has just slipped past the edge of the roof. Small and intentionally irregular.
local_hits=[(7.52,-146.,32.,.53),(7.945,-102.,-117.,.36),(8.488,-227.,12.,.68),
            (8.675,-149.,-65.,.57),(9.608,-206.,39.,.77)]
rain_hits.extend(local_hits)
rain_hits.sort()
def film(t,k):
    # Wetting wave over the chain in six hanging plus seven piercing links.
    lag=[1.13,.59,0.][k]
    age=t-lag
    q=1.3*ramp(age,8.63,9.40)+5.2*ramp(age,9.22,10.32)+9.3*ramp(age,10.04,11.35)
    q*=1+.195*np.sin(12.21*age)+.13*np.sin(17.67*age+1.32)+.087*np.cos(26.31*age)
    return q*(1-ramp(age,11.13,11.86))
if __name__=='__main__':
    import json
    (root/'check'/'节拍.json').write_text(json.dumps(dict(fps=fps,frames=frames,opening=opening,drops=drops,first_airborne=min(t-700/v for t,x,y,v,*_ in rain),first_pool_shower=rain_hits[0][0]),indent=2,ensure_ascii=False))
    print('CUT',option,'drips',[(d['release'],d['t']) for d in drops[:len(opening)]],'rain',len(rain),'pool',len(rain_hits))
