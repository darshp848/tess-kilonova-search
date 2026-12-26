"""Synthetic stellar dips on real and block-resampled TESS aperture residuals."""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.ndimage import median_filter
from astropy.timeseries import BoxLeastSquares
OUT=Path(__file__).parent
rng=np.random.default_rng(70881)

def detrend(t,y):
    # Never median-filter across an orbit gap
    return np.concatenate([v-median_filter(v,145,mode="reflect")
                           for v in np.split(y,np.where(np.diff(t)>.05)[0]+1)])

def detect(t,y):
    f=detrend(t,y)
    noise=1.4826*np.median(abs(f-np.median(f)))
    f=np.clip(f,-8*noise,8*noise)
    model=BoxLeastSquares(t,f,dy=noise)
    result=model.power(1/np.linspace(1/10,1/1.4,1900),[2/24,3/24,4/24],
                       objective='snr',oversample=6)
    i=np.argmax(result.power)
    period,epoch,duration,snr=[a[i] for a in (result.period,result.transit_time,
                                                result.duration,result.power)]
    cycle=np.rint((t-epoch)/period)
    inside=abs(t-epoch-cycle*period)<duration/2
    repeat=0
    for c in np.unique(cycle[inside]):
        sample=f[inside&(cycle==c)]
        repeat+=int(len(sample)>=6 and -np.median(sample)*np.sqrt(len(sample))>=3*noise)
    return dict(period=period,epoch=epoch,duration=duration,snr=snr,repeat=repeat,
                alert=bool(snr>=9 and repeat>=3),noise=noise)

def bootstrap(t,base):
    # concatenate contiguous 6-hour blocks, rejecting any with large gaps
    starts=np.flatnonzero(t[35:]-t[:-35]<.26)
    return base[rng.choice(starts,(len(t)+35)//36)[:,None]+np.arange(36)].flatten()[:len(t)]

rows=[]
for file in ('8320903_photometry','8901961_photometry','6679013_sky','6785231_sky'):
    a=pd.read_csv('vet/'+file+'.csv')
    t=a.btjd.to_numpy()
    assert np.all(np.diff(t)>0)
    raw=a.iloc[:,-1].to_numpy()
    base=detrend(t,raw)
    split='dev' if 'photometry' in file else 'test'
    gap=np.argmax(np.diff(t))
    for kind,count in [('original',1),('blocks',24),('single',16),('inverted',16),
                       ('binary',16),('planet',48),('gap',24)]:
        for j in range(count if split=='test' else min(3,count)):
            y=raw.copy() if kind in ['original','planet','gap'] else bootstrap(t,base)
            p=rng.uniform(1.6,9.7)
            epoch=t[0]+rng.uniform(0,p)
            if kind=='gap':
                epoch=rng.uniform(t[gap]+.12,t[gap+1]-.12)
            phase=(t-epoch)/p
            dt=(phase-np.rint(phase))*p
            width=rng.uniform(2,4)/24
            depth=[.002,.005,.01][j%3]
            def dip(dt):
                return np.clip((.5-abs(dt)/width)/.15,0,1)
            delta=depth*dip(dt)
            if kind=='single': delta=.025*dip(t-epoch)
            if kind=='inverted': delta=-.01*dip(dt)
            if kind=='binary': delta=.02*dip(dt)+.008*dip(((phase%1)-.5)*p)
            if kind in ('original','blocks'): delta=np.zeros(len(t))
            r=detect(t,y-1000*delta)
            observed=sum(np.sum((np.rint(phase)==k)&(abs(dt)<width/2))>=6
                         for k in np.unique(np.rint(phase)))
            truth=kind in ('planet','gap')
            err=abs((epoch-r['epoch']+.5*r['period'])%r['period']-.5*r['period'])
            matched=truth and r['alert'] and abs(r['period']/p-1)<.01 and err<width/2
            rows.append(dict(file=file,split=split,kind=kind,j=j,depth=depth if truth else None,
                             input_period=p,input_epoch=epoch,input_width=width,
                             observed=observed if truth else None,hit=matched,**r))
df=pd.DataFrame(rows)
df.to_csv(OUT/'transits.csv',index=False,float_format='%.10g')
print(df.groupby(['split','kind']).agg({'alert':['sum','size'],'hit':'sum','snr':'median'}))
print(df.query('split=="test"').groupby(['kind','depth']).hit.agg(['sum','size']))
print(df.query('split=="test" and observed>=0').groupby(['kind',df.observed>=3]).hit.agg(['sum','size']))
