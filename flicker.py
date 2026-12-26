from calibration import *
from astropy.coordinates import SkyCoord
def measure():
    f=json.loads(P('ledger/33/3-1/8320903.json').read_text())
    ra,dec=f['ra'],f['dec']
    t,a,xy,meta=read(ra,dec,33)
    d=correct(a)
    y,x=np.mgrid[-8:9,-8:9]
    mask=(abs(x)<=2)&(y>=-3)&(y<=0)
    flux=d[:,mask].sum(axis=1)
    p,u=cut(ra,dec,33,21)
    with fits.open(p) as h:
        w=WCS(h[2].header)
        base=np.rint(w.all_world2pix([[ra,dec]],0)[0])
        peaks=[]
        for epoch in [2210.125,2212.125,2213.625,2215.625,2219.125,2226.125,2228.625]:
            ix=abs(t-epoch)<=.125
            if not ix.any():continue
            z=np.median(d[ix],axis=0)-np.median(d[(t>=2207)&(t<2209)],axis=0)
            wt=mask*z.clip(0)
            cen=np.array([np.sum(ax*wt)/wt.sum() for ax in (x,y)])
            rd=w.all_pix2world([cen+base],0)[0]
            pos=dict(epoch=epoch,ra=rd[0],dec=rd[1],x=cen[0],y=cen[1],sum=float(z[mask].sum()),stamp=z.tolist())
            peaks.append(pos)
            print([round(float(v),5) for v in list(pos.values())[:-1]])
        meta['peaks']=peaks
        atomic('vet/8320903_position.json',json.dumps(meta))
        atomic('vet/8320903_photometry.csv','btjd,electrons_per_s\n'+''.join(f'{u:.7f},{v:.4f}\n' for u,v in zip(t,flux)))
if __name__=='__main__':measure()
