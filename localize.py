from calibration import *
from astropy.coordinates import SkyCoord
def localize():
    ra,dec=122.098684,-69.775151
    t,a,xy,m=read(ra,dec,33)
    d=correct(a)
    ref=np.median(d[(t>2216)&(t<2218)],axis=0)
    delta=d-ref
    y,x=np.mgrid[-8:9,-8:9]
    inside=(abs(x-3)<=2)&(abs(y+3.5)<=1.5)
    p,u=cut(ra,dec,33,21)
    with fits.open(p) as h:
        w=WCS(h[2].header)
        base=np.rint(w.all_world2pix([[ra,dec]],0)[0])
        def pos(lo,hi):
            z=np.median(delta[(t>=lo)&(t<hi)],axis=0)
            wt=inside*z.clip(0)
            cen=np.array([np.sum(ax*wt)/wt.sum() for ax in (x,y)])
            rd=w.all_pix2world([cen+base],0)[0]
            dist=SkyCoord(*rd,unit='deg').separation(SkyCoord(ra,dec,unit='deg')).arcsec
            return dict(x=cen[0],y=cen[1],ra=rd[0],dec=rd[1],separation=float(dist),flux=float(z[inside].sum()))
        source=pos(2218.7,2219.6)
        print(source)
        offsets=[pos(lo,lo+.25) for lo in np.arange(2218.5,2220.6,.25)]
        print([(round(r['x'],2),round(r['y'],2),round(r['flux'])) for r in offsets])
        flux=delta[:,inside].sum(axis=1)
        print('median ref',np.median(a[:,inside].sum(axis=1)),'peak',max(flux),'T',20.44-2.5*np.log10(source['flux']))
        source.update(epoch=2219.125,quarterdays=offsets,stamp_xy=base.tolist(),stamp=P(p).name)
        atomic('vet/8901961_position.json',json.dumps(source,indent=1))
        atomic('vet/8901961_photometry.csv','btjd,electrons_per_s\n'+''.join(f'{u:.7f},{v:.4f}\n' for u,v in zip(t,flux)))
if __name__=='__main__':localize()
