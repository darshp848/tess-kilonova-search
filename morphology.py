from calibration import *
from scipy.stats import spearmanr
def test(p,j=0):
    m=json.loads(p.read_text())
    t,a,xy,meta=read(m['ra'],m['dec'],int(p.parent.parent.name),p.parent.name)
    diff=correct(a)
    ref=np.median(a,axis=0)
    peak=m['events'][j]['t']
    pre=(t>=peak-3)&(t<=peak-.75)
    near=abs(t-peak)<.125
    y,x=np.indices(ref.shape)-8
    z=np.median(diff[near],axis=0)-np.median(diff[pre],axis=0)
    core=(abs(x)<=3)&(abs(y)<=3)
    star=np.unravel_index(np.argmax(np.where(core,ref,-np.inf)),ref.shape)
    # Estimate changes in the nearby bright source shape with its brightest residual pair.
    pos=np.unravel_index(np.argmax(np.where(core,z,-np.inf)),z.shape)
    neg=np.unravel_index(np.argmin(np.where(core,z,np.inf)),z.shape)
    e=m['events'][j]
    aperture=(abs(x-e['dx'])<=1)&(abs(y-e['dy'])<=1)
    flux=diff[:,aperture].sum(axis=1)
    outside=core&~aperture
    # Regress only on other pixels, train away from event.
    a0=diff[:,outside].astype(float)
    train=(abs(t-peak)>4)
    model=np.linalg.lstsq(a0[train],flux[train],rcond=.001)[0]
    resid=flux-a0@model
    def contrast(v):
        u,b=bins(t,v)
        return [float(np.median(v[near])-np.median(v[pre])),float(mad(b))]
    data=dict(id=m['id'],star=[int(v)-8 for v in star[::-1]],star_flux=float(ref[star]),host_flux=float(ref[8,8]),pos=[int(v)-8 for v in pos[::-1]],neg=[int(v)-8 for v in neg[::-1]],positive=float(z[pos]),negative=float(z[neg]),rho=float(spearmanr(diff[train][:,pos[0],pos[1]],diff[train][:,neg[0],neg[1]]).statistic),raw=contrast(flux),resid=contrast(resid),delta=z.tolist())
    print({k:v for k,v in data.items() if k!='delta'})
    prefix='' if p.parent.parent.name=='33' else f'{p.parent.parent.name}_{p.parent.name}_'
    if j:prefix+=str(j)+'_'
    atomic(f"vet/{prefix}{m['id']}_morphology.json",json.dumps(data))
if __name__=='__main__':
    for p in P('ledger/33/2-2').glob('[0-9]*.json'):test(p)
