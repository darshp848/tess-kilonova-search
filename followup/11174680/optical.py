from cut import *
from astropy.table import Table
from astropy.io import fits
def collect(extra=False):
    tab=Table.read(cache/'ztf',format='ascii.ipac')
    assert sha((cache/'ztf').read_bytes())==read('ztf.json')['sha']
    info=[]
    with open(cache/'request.lock','w') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        for band in (['zr'] if extra else ['zg','zr']):
            for post in [True,False]:
                sub=tab[(tab['filtercode']==band)&((tab['mjd']>59293.375)==post)]
                row=min(sub,key=lambda r:abs(float(r['mjd'])-((59305.31 if post else 59290.34) if extra else 59293.375)))
                day=str(row['filefracday'])
                url=f"https://irsa.ipac.caltech.edu/ibe/data/ztf/products/sci/{day[:4]}/{day[4:8]}/{day[8:]}/ztf_{day}_{row['field']:06d}_{band}_c{row['ccdid']:02d}_o_q{row['qid']}_sciimg.fits?center=161.981832,-17.215711&size=120arcsec&gzip=false"
                rec=dict(url=url,day=day,band=band,post=post,dt=float(row['mjd'])-59293.375,zp=float(row['magzp']),field_limit=float(row['limitmag']))
                dest=cache/(day+'.fits')
                for j in range(2):
                    try:
                        if not dest.exists():
                            time.sleep(2)
                            res=requests.get(url,timeout=(10,55))
                            res.raise_for_status()
                            assert res.content.startswith(b'SIMPLE')
                            tmp=dest.with_suffix('.tmp')
                            tmp.write_bytes(res.content)
                            tmp.replace(dest)
                        with fits.open(dest) as h:
                            assert max(h[0].data.shape)<200
                            rec.update(sha=sha(dest.read_bytes()),shape=list(h[0].data.shape))
                        break
                    except Exception as e:
                        rec.setdefault('errors',[]).append(repr(e)[:150])
                        if j==1 or isinstance(e,requests.HTTPError) and e.response.status_code in [400,404,403]:break
                        val=res.headers.get('Retry-After') if 'res' in locals() else None
                        time.sleep(max(10,(int(val) if val.isdigit() else email.utils.parsedate_to_datetime(val).timestamp()-time.time()) if val else 0))
                info.append(rec);print(rec,flush=True)
                save('references.json' if extra else 'optical.json',info)
                if len(info)==2 and not any('sha' in r for r in info):break
            if not any('sha' in r for r in info):break
if __name__=='__main__':collect();collect(True)
