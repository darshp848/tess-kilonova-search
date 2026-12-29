"""Follow the short brightening in independent pairs of consecutive frames."""
from calibration import P,read,json,correct,np,atomic,open_detector,sha,get,save
from scipy.ndimage import gaussian_filter
from astropy.time import Time
from astropy.wcs import WCS
from urllib.parse import urlencode
import sys
base='vet/38_1-3_15773412'
def fit():
    m=json.loads(P('ledger/38/1-3/15773412.json').read_text())
    t,a,_,h=read(m['ra'],m['dec'],38,'1-3')
    assert h['sha256']==json.loads(P(base+'_dense.json').read_text())['sha256']
    z=correct(a)
    z-=np.median(z[(t>2350.4)&(t<2350.7)],axis=0)
    rows=[]
    with open_detector(P(f"cache/38_{m['ra']}_{m['dec']}_21.zip"),'1-3') as f:
        d=f[1].data
        w=WCS(f[2].header)
        origin=np.rint(w.all_world2pix([[m['ra'],m['dec']]],0)[0])
        idx=np.where((t>=2350.725)&(t<=2350.99))[0]
        assert len(idx)==38
        for i,j in idx.reshape(-1,2):
            q=gaussian_filter(z[[i,j]].mean(axis=0),.7)
            y,x=np.unravel_index(q.argmax(),q.shape)
            ra,dec=w.all_pix2world([origin+[x-8,y-8]],0)[0]
            times=[]
            for k in [i,j]:
                l=np.nanargmin(abs(d['TIME']-t[k]))
                assert abs(d['TIME'][l]-t[k])<1e-7
                times.append(t[k]-d['TIMECORR'][l])
            jd=float(Time(np.mean(times)+2457000,format='jd',scale='tdb').utc.jd)
            rows.append(dict(btjd=float(t[[i,j]].mean()),utc_jd=jd,x=int(x-8),y=int(y-8),ra=ra,dec=dec,peak=float(q.max())))
    dt=np.array([r['btjd'] for r in rows])
    dt-=dt.mean()
    pos=np.array([[r['x'],r['y']] for r in rows])
    slope,b=np.polyfit(dt,pos,1)
    def rms(r):return np.sqrt(np.mean((r*r).sum(axis=1)))
    out=dict(sha=h['sha256'],pairs=rows,velocity=slope.tolist(),moving_rms=rms(pos-b-dt[:,None]*slope),fixed_rms=rms(pos-b),travel=np.linalg.norm(slope)*np.ptp(dt))
    atomic(base+'_pairs.json',json.dumps(out,indent=1))
    print(slope,out['moving_rms'],out['fixed_rms'],out['travel'])
def query():
    rows=json.loads(P(base+'_pairs.json').read_text())['pairs']
    result=[]
    for i in (0,6,12,18):
        r=rows[i]
        url='https://ssp.imcce.fr/webservices/skybot/api/conesearch.php?'+urlencode({'-ep':"%.7f"%r['utc_jd'],'-ra':"%.6f"%r['ra'],'-dec':"%.6f"%r['dec'],'-rs':360,'-mime':'text','-observer':'@tess','-output':'object'})
        p=P('cache/vet-'+sha(url.encode()))
        b=p.read_bytes() if p.exists() else get(url,2000000)
        ok=b.startswith(b'#') and b'Flag: -1' not in b
        if ok and not p.exists():save(p,b)
        result.append(dict(pair=i,url=url,sha=sha(b),valid=ok,response=b.decode(errors='replace')[:2400]))
        atomic(base+'_sky.json',json.dumps(result,indent=1))
        print(i,b[:260])
if __name__=='__main__':
    if '--query' in sys.argv:query()
    else:fit()
