"""Independent aperture on the VSX variable near GLADE+ 1161186."""
from calibration import *
def check():
    ra,dec=92.07421,-46.84956
    v=json.loads(P('ledger/34/3-3/1161186.json').read_text())
    rows=[]
    for sector in [5,6,7,32,33,34,87,98]:
        p,url=cut(v['ra'],v['dec'],sector,21 if sector==34 else 11)
        with fits.open(p) as h:
            w=WCS(h[2].header)
            x,y=np.rint(w.all_world2pix([[ra,dec]],0)[0]).astype(int)
            d=h[1].data
            a=d['FLUX'].astype('f')
            yy,xx=np.indices(a.shape[1:])
            mask=(abs(xx-x)<=1)&(abs(yy-y)<=1)
            if mask.sum()!=9:
                rows.append(dict(sector=sector,url=url,sha=sha(p.read_bytes()),state='aperture crosses cutout boundary'))
                continue
            f=a[:,mask].sum(1)-9*np.nanmedian(a,axis=(1,2))
            ok=(d['QUALITY']==0)&np.isfinite(f)&(a[:,mask]!=0).all(1)&(f>0)&np.isfinite(d['TIME'])
            u,b=bins(d['TIME'][ok],f[ok])
            b=b/np.median(b)
            q=np.argmin([np.median(b[abs(u-t)<=.375]) for t in u])
            center=u[q]
            print(sector,x,y,u[0],u[-1],center,b[q],flush=True)
            rows.append(dict(sector=sector,sha=sha(p.read_bytes()),url=url,center=[int(x),int(y)],bins=u.tolist(),relative=b.tolist()))
    atomic('vet/1161186_eclipse.json',json.dumps(rows))
if __name__=='__main__':check()
