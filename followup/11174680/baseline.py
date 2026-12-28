from cut import *
import numpy as np,csv
from astropy.io import fits
from astropy.wcs import WCS
from detect import score,passed,scan,correct,bins,mad
bulk=read(root/'ledger/36/1-1/11174680.json')
p=2293.875
def load(s):
    prod=read(out/f'product{s}.json')
    assert sha(path(s).read_bytes())==prod['sha256']
    with fits.open(path(s)) as h:
        assert h[0].header['SECTOR']==s
        d=h[1].data
        t=d['TIME'].astype(float);q=d['QUALITY'].astype(int)
        w=WCS(h[2].header);xy=w.all_world2pix([[bulk['ra'],bulk['dec']]],0)[0]
        x,y=np.rint(xy).astype(int)
        radius=8 if s==36 else 4
        a=d['FLUX'][:,y-radius:y+radius+1,x-radius:x+radius+1].astype('f')
        names=[v.split('/')[-1]+'c.fits' for v in d['FFI_FILE']]
        valid=(q==0)&np.isfinite(t)&np.isfinite(a).all((1,2))
        return t,q,a,valid,w,xy,names
def catalog(w,xy):
    cat=[]
    for line in vet('_0')['checks']['Gaia']['preview'][3:]:
        dist,g,ra,dec,mag,*_=line.split('\t')
        dx,dy=w.all_world2pix([[float(ra),float(dec)]],0)[0]-np.rint(xy)
        cat.append(dict(id=g,G=float(mag),dx=dx,dy=dy,arcsec=float(dist)))
    return cat
if __name__=='__main__':
    t,q,a,valid,w,xy,names=load(36)
    assert len(t)==dense['total'] and sum(valid)==dense['good'] and np.allclose(xy,dense['xy'])
    rows=list(csv.DictReader(open(root/'ledger/36/1-1/frames.csv')))
    print(names[:1],rows[0]['name'])
    print('catalog',catalog(w,xy))
    results={}
    for key,z in [('bulk',bulk),('dense',dense)]:
        b=np.array(z['apertures']);u=np.array(z['bins'])
        rec=scan(u,b[:,:9])
        hits=[e for e in rec['events'] if e['reason']=='pass']
        assert hits and hits[0]['t']==p
        results[key]=hits
    r,d,u,b=score(t[valid],a[valid])
    assert np.array_equal(u,dense['bins'])
    delta=np.max(abs(b-np.array(dense['apertures'])))
    print('peak',passed(r),'aperture delta',delta)
    results.update(max_abs_difference=delta,raw_dense=passed(r),xy=xy.tolist(),gaia=catalog(w,xy))
    assert delta<.001
    if rows[0]['name'] in names:
        idx=[names.index(row['name']) for row in rows if int(row['q'])==0]
        v=np.array([float(row['t']) for row in rows if int(row['q'])==0])
        rb,_,ub,bb=score(v,a[idx])
        results.update(matched=len(v),raw_bulk=passed(rb),bulk_delta=np.max(abs(bb-np.array(bulk['apertures']))))
    save('replay.json',results)
