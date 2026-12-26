from archive import *
from astropy.io import fits
from astropy.wcs import WCS
import numpy as np,io,gzip,warnings
release=json.loads(P('release.json').read_text())
order=sorted(release['sectors'],key=lambda s:(not 33<=s<=39, s in [*range(14,27),*range(40,49),*range(1,7),*range(9,13),*range(27,31),67,68,69,96],s))
def url(name):
    y,d,s,c=name[4:8],name[8:11],name.split('-')[1],name[24:27]
    return f'https://stpubdata.s3.amazonaws.com/tess/public/ffi/{s}/{y}/{d}/{c}/{name}'
def listing(s):
    p=P(f'cache/s{s}')
    if not p.exists():save(p,get(f'https://archive.stsci.edu/missions/tess/download_scripts/sector/tesscurl_sector_{s}_ffic.sh',90000000))
    b=p.read_bytes()
    names=sorted(set(re.findall(r'-o (tess\d+-s\d+-[1-4]-[1-4]-\d+-s_ffic.fits) ',b.decode())))
    if len(names)!=b.count(b'curl ') or not names:raise ValueError((len(names),b.count(b'curl '),b[:100]))
    return names,sha(b)
def header(b):
    f=io.BytesIO(b)
    fits.Header.fromfile(f)
    h=fits.Header.fromfile(f)
    return h,f.tell()
def inventory(s):
    names,digest=listing(s)
    rows={}
    for i in range(1,5):
        for j in range(1,5):
            k=f'{i}-{j}'
            sub=[n for n in names if n[24:27]==k]
            if not sub:
                rows[k]=dict(count=0)
                continue
            for n in [sub[len(sub)*q//10] for q in [5,4,6,3,7]]:
                p=P('cache/'+n+'.hdr')
                if not p.exists():save(p,get(url(n),span=28800))
                b=p.read_bytes()
                try:h,_=header(b)
                except OSError as ex:
                    if "missing END" not in str(ex):raise
                    b=get(url(n),span=115200)
                    h,_=header(b)
                    save(p,b)
                if h.get('DQUALITY')==0 and 'CRVAL1' in h:break
            else:raise ValueError(('WCS',s,k))
            rows[k]=dict(name=n,sha256=sha(b),count=len(sub),ra=h['CRVAL1'],dec=h['CRVAL2'])
    atomic(f'index/{s}.json',json.dumps(dict(sector=s,script_sha=digest,detectors=rows),indent=1))
if __name__=='__main__':
    guard=lock('inventory')
    P('index').mkdir(exist_ok=True)
    for s in order:
        if P(f'index/{s}.json').exists():continue
        try:inventory(s);print(utc(),s,flush=True)
        except Exception as e:
            print(utc(),s,repr(e),flush=True)
            if s==33:raise
            time.sleep(10)
