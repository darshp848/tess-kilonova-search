"""Locate the strongest difference peak independently of the catalog match."""
from calibration import read,correct,json,np,atomic,P
from dense_geometry import geometry
from astropy.coordinates import SkyCoord

def check():
    key='36_4-1_8901961'
    m=json.loads(P('ledger/36/4-1/8901961.json').read_text())
    t,a,xy,meta=read(m['ra'],m['dec'],36)
    assert meta['sha256']==json.loads(P('vet/'+key+'_dense.json').read_text())['sha256']
    w=geometry(key)
    base=np.rint(w.all_world2pix([[m['ra'],m['dec']]],0)[0])
    d=correct(a)
    delta=d-np.median(d[(t>2284.5)&(t<2286.5)],axis=0)
    y,x=np.mgrid[-8:9,-8:9]
    z=np.median(delta[(t>=2287.5)&(t<2288.5)],axis=0)
    i=np.unravel_index(z.argmax(),z.shape)
    inside=(abs(x-x[i])<=2)&(abs(y-y[i])<=2)
    prior=json.loads(P('vet/8901961_position.json').read_text())
    vsx=json.loads(P('vet/8901961_VSX.json').read_text())['preview'][-1].split('\t')
    assert '14jd' in vsx[1]
    stars=[(m['ra'],m['dec']),(prior['ra'],prior['dec']),tuple(map(float,vsx[-2:]))]
    def pos(lo,hi):
        mask=(t>=lo)&(t<hi)
        if not mask.any():return None
        img=np.median(delta[mask],axis=0)
        wt=inside*img.clip(0)
        cen=np.array([np.sum(ax*wt)/wt.sum() for ax in (x,y)])
        rd=w.all_pix2world([cen+base],0)[0]
        sep=[float(SkyCoord(*rd,unit='deg').separation(SkyCoord(*s,unit='deg')).arcsec) for s in stars]
        return dict(btjd=lo,n=int(mask.sum()),x=cen[0],y=cen[1],ra=rd[0],dec=rd[1],host_arcsec=sep[0],s33_arcsec=sep[1],vsx_arcsec=sep[2],flux=float(img[inside].sum()))
    result=pos(2287.5,2288.5)
    print(result)
    result.update(sha=meta['sha256'],maximum=[int(x[i]),int(y[i])],bins=[pos(u,u+.25) for u in np.arange(2287,2290,.25)])
    print([(round(p['x'],2),round(p['y'],2),round(p['flux'])) for p in result['bins'] if p])
    atomic('vet/'+key+'_position.json',json.dumps(result,indent=1))
if __name__=='__main__':check()
