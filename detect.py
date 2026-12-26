import numpy as np
from scipy.ndimage import uniform_filter
def mad(x,axis=0):
    return 1.4826*np.median(abs(x-np.median(x,axis=axis,keepdims=True)),axis=axis)
def correct(a):
    ref=np.median(a,axis=0)
    y,x=np.indices(ref.shape)-8
    sky=np.maximum(abs(x),abs(y))>2
    basis=np.stack([np.ones_like(ref),*np.gradient(ref)],axis=-1).reshape(-1,3)
    d=(a-ref).reshape(len(a),-1)
    sel=sky.ravel()
    b=basis[sel]
    z=d[:,sel]
    coef=z@np.linalg.pinv(b).T
    for _ in range(2):
        r=z-coef@b.T
        scale=4*np.maximum(.01,mad(r,1))[:,None]
        coef+=np.clip(r,-scale,scale)@np.linalg.pinv(b).T
    return (d-coef@basis.T).reshape(a.shape)
def bins(t,f):
    g=np.floor(t*4).astype(int)
    ix=np.flatnonzero(np.diff(g))+1
    return (g[np.r_[0,ix]]+.5)/4,np.array([np.median(b,axis=0) for b in np.split(f,ix)])
def scan(t,f,offset=0):
    noise=np.maximum(.01,mad(f))
    adj=np.diff(f,axis=0)[np.diff(t)==.25]
    if len(adj):noise=np.maximum(noise,mad(adj)/np.sqrt(2))
    attempts=0
    rows=[]
    for i,p in enumerate(t):
        d=t-p
        pre=f[(d>=-3)&(d<=-.75)]
        if len(pre)<3:continue
        attempts+=9
        base=np.median(pre,axis=0)
        a=f[i]-base
        near=abs(d)<=.5
        for j in np.flatnonzero((a>=6*noise)&(f[i]==f[near].max(0))):
            z=f[:,j]-base[j]
            early=z[(d>=1)&(d<=2)]
            late=z[(d>=2)&(d<=10)]
            conditions=[
                ('isolated',not np.any((abs(d)==.25)&(z>3*noise[j]))),
                ('slow_or_gap',not np.any((d>=-1)&(d<0)&(z<=.4*a[j]))),
                ('coverage',len(early)<2 or len(late)<2),
                ('short',len(early)>0 and np.median(early)<.15*a[j]),
                ('no_fade',len(late)>0 and (np.median(late)>.5*a[j] or min(late)>.3*a[j]))]
            rows.append(dict(t=float(p),dx=int(j%3-1+offset),dy=int(j//3-1),sn=float(a[j]/noise[j]),flux=float(a[j]),error=float(noise[j]),reason=next((k for k,v in conditions if v),'pass')))
    keep=[]
    for r in sorted(rows,key=lambda r:-r['sn']):
        if r['reason']=='pass':
            if any(abs(r['t']-s['t'])<=1 for s in keep):r['reason']='merged'
            else:keep.append(r)
    return dict(trials=attempts,events=rows)
def score(t,a,controls=True):
    diff=correct(a)
    ap=uniform_filter(diff,size=(1,3,3))*9
    f=np.hstack([ap[:,7:10,7+x:10+x].reshape(len(t),9) for x in (0,5)])
    u,b=bins(t,f)
    if len(u)<24 or np.ptp(t)<8:raise ValueError('coverage')
    result={'positive':scan(u,b[:,:9])}
    if controls:
        result.update(negative=scan(u,-b[:,:9]),displaced=scan(u,b[:,9:],5),reverse=scan(-u[::-1],b[::-1,:9]))
    return result,diff,u,b
def passed(r):
    return [e for e in r['positive']['events'] if e['reason']=='pass']
def inject(t,a,seed,xy):
    rng=np.random.default_rng(seed)
    y,x=np.indices(a.shape[1:])-8
    for i in range(32):
        px,py=xy+rng.uniform(-1.25,1.25,2)
        t0=rng.uniform(t.min(),t.max())
        sigma=rng.uniform(.65,1.05)
        mag=rng.uniform(14,21)
        rise,fade=rng.uniform(.1,.95),rng.uniform(1,4)
        kind='fast'
        if i>=24:
            kind,rise,fade=('slow',6,14) if i%2==0 else ('flare',.04,.04)
        dt=t-t0
        lc=np.where(dt<0,np.maximum(0,1+dt/rise),np.exp(-np.maximum(dt,0)/fade))
        psf=np.exp(-((x-px)**2+(y-py)**2)/(2*sigma**2))
        truth=dict(kind=kind,x=px,y=py,t=t0,mag=mag,width=sigma,rise=rise,fade=fade,gap=float(min(abs(dt))))
        yield truth,a+(10**(.4*(20.44-mag))*lc[:,None,None]*psf/psf.sum()).astype('f')
def validation(t,a,seed,xy,real):
    for truth,pixels in inject(t,a,seed,xy):
        found=passed(score(t,pixels,False)[0])
        def match(e):
            return abs(e['t']-truth['t'])<=.75 and np.hypot(e['dx']-truth['x'],e['dy']-truth['y'])<=1.5
        truth.update(prior=any(map(match,real)),hit=any(map(match,found)) and not any(map(match,real)))
        yield truth
