from cutout_reader import open_detector
"""Retain astrometry and exact per-cadence timing and quality for staged TESSCut reviews."""
from archive import P,sha,json,atomic,lock
from astropy.io import fits
from astropy.wcs import WCS
import numpy as np
import base64,zlib,sys

def pack(a):
    return base64.b64encode(zlib.compress(a.tobytes(),9)).decode()

def unpack(s,dtype):
    return np.frombuffer(zlib.decompress(base64.b64decode(s)),dtype=dtype)

def geometry(key):
    p=P('vet/'+key+'_geometry.json')
    if p.exists():
        a=json.loads(p.read_text())
        assert a['sha256']==json.loads(P('vet/'+key+'_dense.json').read_text())['sha256']
        return WCS(fits.Header.fromstring(a['header'],sep='\n'))
    s,d,k=key.split('_')
    m=json.loads(P(f'ledger/{s}/{d}/{k}.json').read_text())
    path=P(f"cache/{s}_{m['ra']}_{m['dec']}_21.zip")
    if path.exists():
        with open_detector(path,d) as h:return WCS(h[2].header)

def retain(p):
    key=p.stem.removesuffix('_dense')
    out=P('vet/'+key+'_geometry.json')
    if out.exists():return False
    s,d,k=key.split('_')
    m=json.loads(P(f'ledger/{s}/{d}/{k}.json').read_text())
    path=P(f"cache/{s}_{m['ra']}_{m['dec']}_21.zip")
    if not path.exists():return False
    r=json.loads(p.read_text())
    assert sha(path.read_bytes())==r['sha256']
    with open_detector(path,d) as h:
        w=WCS(h[2].header)
        header=h[2].header.tostring(sep='\n',padding=False)
        trial=WCS(fits.Header.fromstring(header,sep='\n'))
        pts=[[0,0],[20,20],r['xy'],[0,20],[20,0]]
        np.testing.assert_allclose(w.all_pix2world(pts,0),trial.all_pix2world(pts,0),atol=1e-10,rtol=0)
        x,y=np.rint(r['xy']).astype(int)
        t=h[1].data['TIME'].astype('<f8')
        q=h[1].data['QUALITY'].astype('<i4')
        good=(q==0)&np.isfinite(t)&np.isfinite(h[1].data['FLUX'][:,y-8:y+9,x-8:x+9]).all((1,2))
        assert len(t)==r['total'] and good.sum()==r['good']
        data=dict(header=header,sha256=r['sha256'],encoding='zlib then base64, little endian',time_f8=pack(t),quality_i4=pack(q),accepted_u1=pack(good.astype('u1')))
        for field,arr in [('time_f8',t),('quality_i4',q),('accepted_u1',good)]:
            np.testing.assert_array_equal(unpack(data[field],field.split('_')[-1]),arr)
        atomic(out,json.dumps(data))
    return True
if __name__=='__main__':
    guard=lock('geometry')
    print(sum(retain(p) for pattern in sys.argv[1:] for p in sorted(P('vet').glob(pattern+'_dense.json'))))
