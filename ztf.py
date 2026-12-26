from vet import *
from astropy.coordinates import SkyCoord
import numpy as np
def summarize(p):
    d=json.loads(p.read_text())
    check=d['checks'].get('ZTF',{})
    if not check.get('count'):return
    m=json.loads(P(d['source']).read_text())
    f=P('cache/vet-'+sha(check['url'].encode()))
    if not f.exists() or sha(f.read_bytes())!=check['sha']:raise ValueError('No verified ZTF cache')
    rows=Table.read(f,format='ascii.ipac')
    sep=SkyCoord(rows['ra'],rows['dec']).separation(SkyCoord(m['ra'],m['dec'],unit='deg')).arcsec
    peak=m['events'][d['event']]['t']+56999.5
    near=rows[sep<32]
    records=[]
    for oid in np.unique(near['oid']):
        stream=near[near['oid']==oid]
        ix=np.argmin(abs(stream['mjd']-peak))
        records.append(dict(oid=str(oid),band=str(stream['filtercode'][ix]),n=len(stream),closest_days=float(stream['mjd'][ix]-peak),mag=float(stream['mag'][ix]),error=float(stream['magerr'][ix]),median=float(np.median(stream['mag'])),range=float(np.ptp(stream['mag']))))
    result=dict(total=len(rows),min_arcsec=min(sep),within32=len(near),streams=records)
    print(p,result)
    atomic(p.with_suffix('.ztf.json'),json.dumps(result,indent=1))
if __name__=='__main__':
    for p in P('vet').glob('*_[0-9].json'):summarize(p)
