"""Cross-check an off-center deficit independently of the host position."""
from calibration import *
from vet import query,probes
def offset(p):
    m=json.loads(p.read_text())
    s=int(p.parent.parent.name)
    f,url=cut(m['ra'],m['dec'],s,21)
    with fits.open(f) as h:
        w=WCS(h[2].header)
        base=np.rint(w.all_world2pix([[m['ra'],m['dec']]],0)[0])
    t,a,xy,meta=read(m['ra'],m['dec'],s)
    y,x=np.mgrid[-8:9,-8:9]
    out=[]
    for e in m['events']:
        dt=t-e['t']
        pre=(dt>=-3)&(dt<=-.75)
        near=abs(dt)<.125
        drop=np.median(a[pre],axis=0)-np.median(a[near],axis=0)
        drop-=np.median(drop)
        r,c=np.unravel_index(np.argmax(drop),drop.shape)
        mask=(abs(x-c+8)<=2)&(abs(y-r+8)<=2)
        weights=drop.clip(0)*mask
        centroid=np.array([(v*weights).sum()/weights.sum() for v in (x,y)])
        ra,dec=w.all_pix2world([base+centroid],0)[0]
        flux=a[:,mask].sum(1)-np.median(a,axis=(1,2))*mask.sum()
        u,b=bins(t,flux)
        piece=dict(offset=centroid.tolist(),ra=ra,dec=dec,pre=float(np.median(flux[pre])),near=float(np.median(flux[near])),bins=u.tolist(),flux=b.tolist(),checks={})
        print(p,centroid,ra,dec,piece['pre'],piece['near'],flush=True)
        out.append(piece)
        for name,api in probes(ra,dec,e['t']):
            if name not in ['VSX','Gaia','ASASSN']:continue
            api=api.replace('-c.rs=75','-c.rs=25')
            try:v=query(name,api)
            except Exception as exc:v=dict(unavailable=str(exc)[:180])
            piece['checks'][name]=dict(url=api,**v)
            atomic(f'vet/{s}_{p.parent.name}_{p.stem}_offset.json',json.dumps(out,indent=1))
if __name__=='__main__':
    for p in sys.argv[1:]:offset(P(p))
