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
# Paired offline pixel experiment at three real sampling patterns.
# Identical artificial cube and injection truths within each pair.
import pandas as pd
from detect import inject,validation
trials=[]
for path in ['33/1-1','35/1-1','36/1-1']:
    frame=pd.read_csv('ledger/'+path+'/frames.csv')
    v=frame.t[frame.q==0].values
    rng=np.random.default_rng(681)
    sky=200+80*np.exp(-((x-1)**2+(y-1)**2)/2)
    cube=sky+rng.normal(size=(len(v),17,17))
    dt=v-2293.8 if path.startswith('36') else v-v[len(v)//2]
    curve=np.exp(-np.maximum(dt,0)/2)*(dt>=0)
    for label,data in [('quiet',cube),('gradient',cube+curve[:,None,None]*10*(1-(x*x+y*y)/128))]:
        original=passed(score(v,data)[0])
        for i,((truth,px),result) in enumerate(zip(inject(v,data,147,[.2,.1]),validation(v,data,147,[.2,.1],original))):
            hits=passed(score(v,px,False)[0])
            def match(q):
                return abs(q['t']-truth['t'])<=.75 and (q['dx']-truth['x'])**2+(q['dy']-truth['y'])**2<=2.25
            assert result['prior']==any(map(match,original))
            assert result['hit']==(any(map(match,hits)) and not result['prior'])
            trials.append(dict(path=path,case=label,i=i,original=len(original),**result))
df=pd.DataFrame(trials)
df.to_csv('validation-audit/synthetic.csv',index=False,float_format='%.10g')
print(df.groupby(['path','case','kind']).agg({'original':'first','prior':'sum','hit':'sum'}))
fast=df[df.kind=='fast'].pivot(index=['path','i'],columns='case',values='hit')
print(pd.crosstab(fast.quiet,fast.gradient))
assert len(df)==192 and (fast.quiet.sum(),fast.gradient.sum())==(22,12)
assert df.prior.sum()==3 and (df[df.case=='gradient'].original==1).all()
