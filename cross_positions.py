"""Compare approximate excess positions using each sector's frozen reference WCS."""
from stage import positions,header,sha,P,json,atomic
from astropy.wcs import WCS
from astropy.coordinates import SkyCoord
from functools import lru_cache
import csv,io,itertools,numpy as np
from collections import defaultdict
@lru_cache(maxsize=32)
def grid(s,d):
    r=json.loads(P(f'index/{s}.json').read_text())['detectors'][d]
    raw=P('cache/'+r['name']+'.hdr').read_bytes()
    assert sha(raw)==r['sha256']
    return WCS(header(raw)[0]),positions(int(s),d).set_index('id')
def locate(key):
    s,d,k,j=key.split('_')
    m=json.loads(P(f'ledger/{s}/{d}/{k}.json').read_text())
    pts=[x for x in m['evidence'][int(j)]['centroids'] if x is not None]
    if not pts:return None
    w,tab=grid(s,d)
    a=tab.loc[int(k)]
    assert np.allclose([a.ra,a.dec],[m['ra'],m['dec']],rtol=0,atol=1.e-6)
    coord=w.all_pix2world([np.mean(pts,axis=0)+[a.ix,a.iy]],0)[0]
    return SkyCoord(*coord,unit='deg'),len(pts)
def refresh():
    groups=defaultdict(list)
    for r in csv.DictReader(open('vet/cross_sector.csv')):groups[r['host']].append(r)
    out=io.StringIO()
    w=csv.writer(out,lineterminator='\n')
    w.writerow(['host','event1','event2','both_persist','n1','n2','ra1','dec1','ra2','dec2','arcsec'])
    for host,rows in groups.items():
        for a,b in itertools.combinations(rows,2):
            if a['sector']==b['sector']:continue
            x,y=locate(a['event']),locate(b['event'])
            info=['']*7
            if x and y:
                info=[x[1],y[1],x[0].ra.deg,x[0].dec.deg,y[0].ra.deg,y[0].dec.deg,round(x[0].separation(y[0]).arcsec,3)]
            w.writerow([host,a['event'],b['event'],all(r['persists_after_omission']=='True' for r in [a,b]),*info])
    atomic('vet/cross_positions.csv',out.getvalue())
    from cross_context import refresh as contextualize
    contextualize()
    import compare_stamps
    compare_stamps.report()
    compare_stamps.page()
    from split_centroids import report
    report()
if __name__=='__main__':refresh()
