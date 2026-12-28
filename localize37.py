"""Measure the sector 37 outburst near 1153264 with a pre-rise reference."""
from calibration import read,correct,json,np,atomic,P
from dense_geometry import geometry
from astropy.coordinates import SkyCoord
def check():
    key='37_1-2_1153264'
    m=json.loads(P('ledger/37/1-2/1153264.json').read_text())
    t,a,xy,meta=read(m['ra'],m['dec'],37)
    assert meta['sha256']==json.loads(P('vet/'+key+'_dense.json').read_text())['sha256']
    w=geometry(key)
    base=np.rint(w.all_world2pix([[m['ra'],m['dec']]],0)[0])
    d=correct(a)
    delta=d-np.median(d[t<2307.875],axis=0)
    y,x=np.mgrid[-8:9,-8:9]
    z=np.median(delta[(t>=2308.25)&(t<2309)],axis=0)
    i=np.unravel_index(z.argmax(),z.shape)
    vsx=json.loads(P('vet/'+key+'_0.json').read_text())['checks']['VSX']['preview'][-1].split('\t')
    assert '134850' in vsx[1]
    stars=[(m['ra'],m['dec']),tuple(map(float,vsx[-2:]))]
    def pos(lo,hi,r=2):
        inside=(abs(x-x[i])<=r)&(abs(y-y[i])<=r)
        mask=(t>=lo)&(t<hi)
        if not mask.any():return None
        img=np.median(delta[mask],axis=0)
        wt=inside*img.clip(0)
        cen=np.array([np.sum(ax*wt)/wt.sum() for ax in (x,y)])
        rd=w.all_pix2world([cen+base],0)[0]
        sep=[float(SkyCoord(*rd,unit='deg').separation(SkyCoord(*s,unit='deg')).arcsec) for s in stars]
        return dict(btjd=lo,n=int(mask.sum()),x=cen[0],y=cen[1],ra=rd[0],dec=rd[1],host_arcsec=sep[0],vsx_arcsec=sep[1],flux=float(img[inside].sum()))
    result=pos(2308.25,2309)
    print(result)
    result.update(sha=meta['sha256'],maximum=[int(x[i]),int(y[i])],apertures=[pos(2308.25,2309,r) for r in (1,2,3)],bins=[pos(u,u+.25) for u in np.arange(2307.25,t.max(),.25)])
    print([(round(p['btjd'],2),round(p['vsx_arcsec'],2),round(p['flux'])) for p in result['bins'][:18] if p])
    print([p['vsx_arcsec'] for p in result['apertures']])
    atomic('vet/'+key+'_position.json',json.dumps(result,indent=1))
if __name__=='__main__':check()
