from cut import *
from urllib.parse import urlencode
from astropy.table import Table
import numpy as np
mjd=2293.875+56999.5
url='https://irsa.ipac.caltech.edu/cgi-bin/ZTF/nph_light_curves?'+urlencode(dict(POS='CIRCLE 161.981832 -17.215711 0.016667',TIME=f'{mjd-10} {mjd+15}',FORMAT='ipac_table',BAD_CATFLAGS_MASK=32768))
p=cache/'ztf'
r=dict(url=url,utc=utc(),source='IRSA ZTF')
with open(cache/'request.lock','w') as lock:
    fcntl.flock(lock,fcntl.LOCK_EX)
    for attempt in range(3):
        try:
            if not p.exists():
                res=requests.get(url,timeout=(10,50))
                res.raise_for_status()
                if not res.content.strip():raise ValueError('empty response')
                tmp=p.with_suffix('.tmp')
                tmp.write_bytes(res.content)
                tmp.replace(p)
            table=Table.read(p,format='ascii.ipac')
            r.update(sha=sha(p.read_bytes()),count=len(table),streams=[])
            for oid in np.unique(table['oid']):
                a=table[table['oid']==oid]
                i=np.argmin(abs(a['mjd']-mjd))
                sep=3600*np.hypot((float(a['ra'][i])-161.981832)*np.cos(np.deg2rad(-17.215711)),float(a['dec'][i])+17.215711)
                r['streams'].append(dict(oid=str(oid),band=str(a['filtercode'][i]),sep=sep,n=len(a),nearest_days=a['mjd'][i]-mjd,mag=a['mag'][i],err=a['magerr'][i],median=np.median(a['mag'])))
            break
        except Exception as e:
            r.setdefault('errors',[]).append(str(e)[:200])
            if attempt==2 or p.exists():break
            retry=res.headers.get('Retry-After') if 'res' in globals() else None
            time.sleep(max(10*2**attempt,(int(retry) if retry.isdigit() else email.utils.parsedate_to_datetime(retry).timestamp()-time.time()) if retry else 0))
save('ztf.json',r)
print(r)
