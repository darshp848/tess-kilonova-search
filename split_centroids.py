"""Sensitivity of approximate cross-sector positions to separate half-day stamps."""
from cross_positions import grid,P,json,atomic,io,csv,SkyCoord,np,lru_cache
@lru_cache(maxsize=1024)
def split(key):
    s,d,k,j=key.split('_')
    m=json.loads(P(f'ledger/{s}/{d}/{k}.json').read_text())
    w,tab=grid(s,d)
    a=tab.loc[int(k)]
    pts=m['evidence'][int(j)]['centroids']
    def world(pt):
        if pt is None:return
        return SkyCoord(*w.all_pix2world([np.asarray(pt)+[a.ix,a.iy]],0)[0],unit='deg')
    assert len(pts)==2
    return tuple(map(world,pts))
def sep(x,y):
    if x is None or y is None:return ''
    return round(x.separation(y).arcsec,3)
def report():
    buf=io.StringIO()
    w=csv.writer(buf,lineterminator='\n')
    w.writerow(['host','event1','event2','mean_arcsec','within_first','within_second','before_before','after_after','before_after','after_before'])
    for r in csv.DictReader(open('vet/cross_positions.csv')):
        a,b=split(r['event1'])
        c,d=split(r['event2'])
        values=[sep(x,y) for x,y in [(a,b),(c,d),(a,c),(b,d),(a,d),(b,c)]]
        w.writerow([r['host'],r['event1'],r['event2'],r['arcsec'],*values])
    atomic('vet/split_centroids.csv',buf.getvalue())
if __name__=='__main__':report()
