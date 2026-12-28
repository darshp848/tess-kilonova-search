"""Diagnostic only: local point-source contrast versus a plane plus reference structure."""
from calibration import read,correct,mad,np,json,P,atomic
import sys
def compact(p):
    m=json.loads(p.read_text())
    s=int(p.parent.parent.name)
    stem=f'{s}_{p.parent.name}_{p.stem}'
    if not P(f'vet/{stem}_dense.json').exists():return
    if all(P(f'vet/{stem}_{j}_compact.json').exists() for j in range(len(m['events']))):return
    t,a,xy,meta=read(m['ra'],m['dec'],s,p.parent.name)
    ref=np.median(a,axis=0)
    diff=correct(a)
    y,x=np.mgrid[-8:9,-8:9]
    gy,gx=np.gradient(ref)
    for j,e in enumerate(m['events']):
        dt=t-e['t']
        near=abs(dt)<.125
        pre=(dt>=-3)&(dt<=-.75)
        if not near.any() or not pre.any():continue
        im=np.median(diff[near],axis=0)-np.median(diff[pre],axis=0)
        u=x-e['dx'];v=y-e['dy']
        patch=(abs(u)<=4)&(abs(v)<=4)
        z=im[patch]
        plane=np.stack([np.ones_like(x),u,v,ref,gy,gx],axis=-1)[patch]
        beta=np.linalg.lstsq(plane,z,rcond=1e-8)[0]
        resid=z-plane@beta
        fits=[]
        for width in (.65,.85,1.05):
            g=np.exp(-.5*(u*u+v*v)/width**2)
            g=g[patch]/g.sum()
            h=g-plane@np.linalg.lstsq(plane,g,rcond=1e-8)[0]
            flux=float(resid@h/(h@h))
            fraction=float(1-((resid-flux*h)**2).sum()/max((resid**2).sum(),1e-15))
            fits.append(dict(width=width,flux=round(flux,3),fraction=round(fraction,4)))
        atomic(f'vet/{stem}_{j}_compact.json',json.dumps(dict(btjd=e['t'],n_peak=int(near.sum()),n_pre=int(pre.sum()),dense_sha=meta['sha256'],offset=[e['dx'],e['dy']],fits=fits),indent=1))
if __name__=='__main__':
    for arg in sys.argv[1:]:
        for p in sorted(P(arg).glob('[0-9]*.json')):compact(p)
