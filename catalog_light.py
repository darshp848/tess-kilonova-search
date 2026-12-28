"""Diagnostic fixed-position Gaussian amplitudes at VSX sources, conditioned on local gradients."""
from calibration import read,correct,np,json,P,atomic
from dense_geometry import geometry
from archive import sha
import sys,csv,io

def check(key,source=None):
    s,d,k=key.split('_')
    m=json.loads(P(f'ledger/{s}/{d}/{k}.json').read_text())
    if source:
        a,b,c=source.split('_')
        other=json.loads(P(f'ledger/{a}/{b}/{c}.json').read_text())
        assert k==c and (m['ra'],m['dec'])==(other['ra'],other['dec'])
    catalog=json.loads(P(f'vet/{source or key}_0.json').read_text())['checks']['VSX']
    data=P('cache/vet-'+sha(catalog['url'].encode())).read_bytes()
    assert sha(data)==catalog['sha']
    rows=[l.split('\t') for l in data.decode().splitlines() if l.strip() and not l.startswith('#')][3:]
    assert len(rows)==catalog['count']>0
    w=geometry(key)
    origin=np.rint(w.all_world2pix([[m['ra'],m['dec']]],0)[0])
    t,a,_,h=read(m['ra'],m['dec'],int(s),d)
    assert h['sha256']==json.loads(P(f'vet/{key}_dense.json').read_text())['sha256']
    diff=correct(a)
    ref=np.median(a,axis=0)
    gy,gx=np.gradient(ref)
    y,x=np.mgrid[-8:9,-8:9]
    buf=io.StringIO()
    out=csv.writer(buf,lineterminator='\n')
    out.writerow(['source','x','y','event','sigma_px','btjd','cadences','relative_amplitude','source_sha','cutout_sha'])
    bins=(np.floor(t*4)+.5)/4
    for row in rows:
        dx,dy=w.all_world2pix([list(map(float,row[4:6]))],0)[0]-origin
        u,v=x-dx,y-dy
        mask=np.maximum(abs(x-round(dx)),abs(y-round(dy)))<=4
        if mask.sum()!=81:continue
        b=np.stack([np.ones_like(u),u,v,ref,gy,gx,u*u,u*v,v*v],axis=-1)[mask]
        for sigma in (.65,.85,1.05):
            g=np.exp(-.5*(u*u+v*v)/sigma**2)
            g=g[mask]/g.sum()
            r=g-b@np.linalg.lstsq(b,g,rcond=1e-8)[0]
            assert np.isclose(g@r/(r@r),1)
            z=diff[:,mask]@r/(r@r)
            for j,e in enumerate(m['events']):
                delta=t-e['t']
                l=z-np.median(z[(delta>=-3)&(delta<=-.75)])
                print(k,j,sigma,round(dx,2),round(dy,2),np.round([np.median(l[bins==e['t']]),*np.percentile(l[abs(delta)>3],[5,95])],2))
                for time in np.unique(bins):
                    sel=bins==time
                    out.writerow([row[1].strip(),round(dx,5),round(dy,5),j,sigma,time,sel.sum(),round(np.median(l[sel]),5),catalog['sha'],h['sha256']])
    atomic('vet/'+key+'_vsx_light.csv',buf.getvalue())
if __name__=='__main__':
    for key in sys.argv[1:]:check(key)
