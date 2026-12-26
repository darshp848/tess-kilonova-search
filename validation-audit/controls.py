"""Offline counterexamples and paired cadence experiment. No field access."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
import numpy as np
from detect import scan,score,passed,bins
t=np.arange(0,24,.25)
d=t-10
def check(name,expected,omit=(),fade=2,second=False,step=False):
    f=np.zeros((len(t),9))
    f[:,4]=np.exp(-np.maximum(0,d)/fade)*(d>=0)
    if second: f[:,0]=np.roll(f[:,4],3)*.9
    if step: f[:,4]=((d>=0)&(d<2)).astype(float)
    m=~np.isin(d,omit)
    rows=scan(t[m],f[m])['events']
    reasons=[e['reason'] for e in rows]
    print(name,reasons)
    assert expected in reasons
check('baseline','pass')
check('lose immediate neighbors','isolated',[-.25,.25])
check('lose rise','slow_or_gap',[-1,-.75,-.5,-.25])
check('fast decay','short',fade=.65)
check('second source 0.75 d later','merged',second=True)
check('box systematic','pass',step=True)
check('only three post-peak bins from day one onward','pass',
      [x for x in d if x>=1 and x not in [1,2,3]])
# Paired synthetic photometry. Each six-hour bin has 36 independent readings.
# Retain readings 6,18,30 for sparse series. Same underlying signal and noise.
rng=np.random.default_rng(704)
u=np.arange(96)*.25+.125
time=(np.arange(96*36)+.5)/144
def recover(f,p):
    mat=np.zeros((96,9))
    mat[:,4]=f
    return any(e['reason']=='pass' and abs(e['t']-p)<=.75 for e in scan(u,mat)['events'])
for amp,decay in [(1,2),(2,2),(4,2),(8,2),(8,.65)]:
    tab=np.zeros((2,2),int)
    for _ in range(500):
        p=rng.uniform(4,18)
        dt=time-p
        z=rng.normal(size=len(time))+amp*np.where(dt<0,np.maximum(0,1+dt/.6),np.exp(-np.maximum(dt,0)/decay))
        z=z.reshape(96,36)
        tab[int(recover(np.median(z[:,6::12],1),p)),int(recover(np.median(z,1),p))]+=1
    print(amp,decay,tab.tolist())
# Detector-level shared excursion with a spatial quadratic component.
y,x=np.mgrid[-8:9,-8:9]
a=100+np.maximum(0,1-(x*x+y*y)/128)[None,:,:]*np.where(d>=0,10*np.exp(-d/2),0)[:,None,None]
assert passed(score(t,a)[0])
print('smooth background false positive',passed(score(t,a)[0]))
