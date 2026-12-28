"""Estimate differential shift and width changes away from the source for review."""
from calibration import *
from scipy.ndimage import laplace
def assess(p):
    m=json.loads(p.read_text())
    sector=int(p.parent.parent.name)
    key=f'{sector}_{p.parent.name}_{p.stem}'
    if not P('vet/'+key+'_dense.json').exists():return
    t,a,xy,meta=read(m['ra'],m['dec'],sector,p.parent.name)
    y,x=np.mgrid[-8:9,-8:9]
    mask=(np.maximum(abs(y),abs(x))>=4)&(np.maximum(abs(y),abs(x))<=7)
    ref=np.median(a,axis=0)
    design=np.stack([np.ones_like(ref),*np.gradient(ref),laplace(ref)],axis=-1)[mask].astype(float)
    beta=(a-ref)[:,mask]@np.linalg.pinv(design).T
    u,b=bins(t,beta)
    for j,e in enumerate(m['events']):
        dt=u-e['t']
        pre=(dt>=-3)&(dt<=-.75)
        if not pre.any() or not (dt==0).any():continue
        delta=b[dt==0][0]-np.median(b[pre],axis=0)
        out=dict(source=str(p),columns=['sky','gradient_y','gradient_x','laplacian'],peak_minus_pre=delta.tolist(),scatter=mad(b).tolist(),bins=u.tolist(),fit=b.tolist())
        print(key,j,'change',delta,'scatter',mad(b))
        atomic(f'vet/{key}_{j}_pointing.json',json.dumps(out))
if __name__=='__main__':
    for p in P(sys.argv[1]).glob('[0-9]*.json'):assess(p)
