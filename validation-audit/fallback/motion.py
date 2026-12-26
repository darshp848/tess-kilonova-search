"""Six synthetic frames on actual sparse timestamps with real stamp structure."""
from pathlib import Path
import json,itertools
import numpy as np
import pandas as pd
from scipy.ndimage import gaussian_filter,maximum_filter
OUT=Path(__file__).parent
rng=np.random.default_rng(60801)
Y,X=np.indices((17,17))
def psf(pos):
    return np.exp(-((X-pos[0])**2+(Y-pos[1])**2)/(2*.8**2))

def detect(t,cube):
    a=cube-np.median(cube,axis=0)
    a=gaussian_filter(a,(0,.8,.8))
    a-=np.median(a,axis=(1,2),keepdims=True)
    sigma=1.4826*np.median(abs(a),axis=(1,2))
    z=a/sigma[:,None,None]
    peaks=(z==maximum_filter(z,size=(1,3,3)))&(z>=3.5)
    peaks[:,[0,-1],:]=False
    peaks[:,:,[0,-1]]=False
    frame,y,x=np.where(peaks)
    pos=np.column_stack([x,y])
    best=(0,0)
    fit=None
    for i,j in itertools.combinations(range(len(pos)),2):
        dt=t[frame[j]]-t[frame[i]]
        if dt<3: continue
        v=(pos[j]-pos[i])/dt
        if not .28<=np.linalg.norm(v)<=1.6: continue
        xy=pos[i]-t[frame[i]]*v
        dist=np.linalg.norm(pos-(xy+t[frame,None]*v),axis=1)
        selected=[k[np.argmin(dist[k])] for f in np.unique(frame[dist<=1.15])
                  for k in [np.flatnonzero((frame==f)&(dist<=1.15))]]
        if len(selected)<4: continue
        m=np.array(selected)
        design=np.column_stack([np.ones(len(m)),t[frame[m]]])
        intercept,slope=np.linalg.lstsq(design,pos[m],rcond=None)[0]
        if np.linalg.norm(slope)*np.ptp(t[frame[m]])<3: continue
        score=(len(m),z[frame[m],y[m],x[m]].sum())
        if score>best:
            best=score
            fit=(intercept,slope)
    return fit,best

rows=[]
for path in sorted(Path('ledger').glob('*/*/[0-9]*.json')):
    s=path.parent.parent.name
    data=json.loads(path.read_text())
    stamps=np.array(data['evidence'][0]['stamps'])
    assert stamps.shape==(4,17,17)
    frames=pd.read_csv(path.parent/'frames.csv')
    times=frames.t[frames.q==0].to_numpy()
    good=np.where((times[5:]-times[:-5])<.5)[0]
    broken=np.where(np.diff(times)>.5)[0]
    assert len(good) and len(broken)
    split='dev' if s=='33' else 'test'
    for kind,n in [('noise',5),('stationary',5),('cosmic',5),('dipole',5),
                   ('moving',18),('gap',9),('slow',3),('fast',3)]:
        for j in range(n):
            start=(int(broken[np.argmax(np.diff(times)[broken])])-2 if kind=='gap'
                   else int(rng.choice(good)))
            assert 0<=start<=len(times)-6
            t=(times[start:start+6]-times[start+2])*24
            # Pre/peak/late templates are NOT individual frames. Reuse as
            # nuisance morphology with random, temporally correlated weights.
            template=stamps-stamps.mean(0)
            scale=1.4826*np.median(abs(template-np.median(template)))
            coeff=rng.normal(size=(7,4))
            cube=(coeff[1:]+coeff[:-1])@template.reshape(4,-1)
            cube=cube.reshape(6,17,17)/np.sqrt(8)+rng.normal(0,2*scale,(6,17,17))
            pos=rng.uniform(6,10,2)
            angle=rng.uniform(0,2*np.pi)
            speed={'slow':.12,'fast':2.5}.get(kind,rng.uniform(.45,1.3))
            v=speed*np.array([np.cos(angle),np.sin(angle)])
            amp=[4,8,16][j%3]*scale*2
            truth=kind in ['moving','gap','slow','fast']
            prior=detect(t,cube)[0] if truth else None
            prior_match=(prior is not None and np.linalg.norm(prior[0]-pos)<=1
                         and np.linalg.norm(prior[1]-v)<=.25)
            for k,dt in enumerate(t):
                if truth: cube[k]+=amp*psf(pos+v*dt)
                if kind=='stationary': cube[k]+=amp*rng.uniform(0,2)*psf(pos)
                if kind=='cosmic':
                    for _ in range(3): cube[k, rng.integers(1,16),rng.integers(1,16)]+=4*amp
                if kind=='dipole':
                    cube[k]+=amp*rng.normal()*(psf(pos)-psf(pos+np.array([1,0])))
            result,score=detect(t,cube)
            origin,slope=result if result is not None else (np.full(2,np.nan),)*2
            err=np.linalg.norm(origin-pos)
            verr=np.linalg.norm(slope-v)
            hit=truth and err<=1 and verr<=.25
            rows.append(dict(id=path.stem,sector=s,split=split,kind=kind,j=j,
                             start=times[start],span=np.ptp(t),scale=scale,peak_sigma=amp/(2*scale),
                             speed=speed if truth else None,x=pos[0],y=pos[1],angle=angle,
                             visible=sum(np.all((pos+v*dt>=1)&(pos+v*dt<=15)) for dt in t) if truth else None,
                             prior_match=prior_match,points=score[0],alert=result is not None,hit=hit,
                             position_error=err if truth else None,velocity_error=verr if truth else None))
df=pd.DataFrame(rows)
df['geometric_match']=df.hit
df['hit']=df.hit & (df.visible>=4) & ~df.prior_match
df.to_csv(OUT/'motion.csv',index=False,float_format='%.10g')
print(df.groupby(['split','kind']).agg({'alert':['sum','size'],'hit':'sum'}))
print(df.query('split=="test" and kind=="moving"').groupby('peak_sigma').hit.agg(['sum','size']))
print(df.query('split=="test" and kind=="gap"').visible.describe())
