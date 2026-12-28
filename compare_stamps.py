"""Compare repeat residuals on a common sky grid using frozen WCS metadata."""
from cross_positions import grid,P,json,atomic,io,csv,np,lru_cache
from scipy.ndimage import map_coordinates

@lru_cache(maxsize=1024)
def read(key):
    s,d,k,j=key.split('_')
    w,tab=grid(s,d)
    a=tab.loc[int(k)]
    z=json.loads(P(f'ledger/{s}/{d}/{k}.json').read_text())['evidence'][int(j)]['stamps']
    assert z[0] is not None
    diff=[np.asarray(x)-z[0] if x is not None else None for x in z[1:3]]
    return w,np.array([a.ix,a.iy]),diff
def corr(x,y):
    if np.std(x)*np.std(y)==0:return ''
    return round(np.corrcoef(x,y)[0,1],5)
def compare(key1,key2):
    w,origin,u=read(key1)
    v,other,b=read(key2)
    yy,xx=np.mgrid[-7:8,-7:8]
    r=np.maximum(abs(xx),abs(yy)).ravel()
    xy=np.column_stack((xx.ravel(),yy.ravel()))
    pix=v.all_world2pix(w.all_pix2world(xy+origin,0),0)-other
    if key1==key2:np.testing.assert_allclose(pix,xy,atol=.001)
    ok=np.max(abs(pix),axis=1)<8
    def sample(im):
        return map_coordinates(im,(pix+8).T[::-1],order=1)
    def avg(arr):return np.mean([a for a in arr if a is not None],axis=0)
    x=avg(u)[1:-1,1:-1].ravel()
    y=sample(avg(b))
    core=(r<=3)&ok
    outer=(r>=5)&ok
    def phase(i):
        if u[i] is None or b[i] is None:return ''
        return corr(u[i][1:-1,1:-1].ravel()[core],sample(b[i])[core])
    return [core.sum(),outer.sum(),corr(x[ok],y[ok]),corr(x[core],y[core]),corr(x[outer],y[outer]),phase(0),phase(1)]
def report():
    out=io.StringIO()
    w=csv.writer(out,lineterminator='\n')
    w.writerow(['host','event1','event2','arcsec','core_n','outer_n','whole','core','outer','before_core','after_core'])
    for i,r in enumerate(csv.DictReader(open('vet/cross_positions.csv'))):
        a,b=r['event1'],r['event2']
        if i%50==0:assert compare(a,a)[2:5]==[1,1,1]
        w.writerow([r['host'],a,b,r['arcsec'],*compare(a,b)])
    atomic('vet/cross_maps.csv',out.getvalue())
if __name__=='__main__':report()

def page():
    pairs=list(csv.DictReader(open('vet/cross_maps.csv')))
    matches=sorted((p for p in pairs if p['arcsec'] and float(p['arcsec'])<5),key=lambda p:float(p['arcsec']))
    body=[]
    for p in matches:
        links=''.join(f'<td><a href="{k}.html">{k}</a>' for k in (p['event1'],p['event2']))
        body.append('<tr>'+links+''.join('<td>'+p[x] for x in ('arcsec','core','outer','before_core','after_core')))
    atomic('vet/cross_maps.html',f"""<!doctype html><meta charset=utf-8><title>Repeat fields in sky coordinates</title>
<style>body{{max-width:65rem;margin:3rem auto;padding:1rem;color:#19303e;font:16px/1.55 system-ui}}table{{border-collapse:collapse}}td,th{{padding:.5rem;border-bottom:1px solid #ddd;text-align:right}}a{{color:#06578a}}</style>
<h1>Repeat fields in sky coordinates</h1>
<p>Of {len(pairs)} event pairs across sectors in the same catalog field, {len(matches)} have mean residual centroids less than five arcseconds apart. This display threshold is descriptive. All pairs appear in the <a href="cross_maps.csv">map comparison</a> and the <a href="split_centroids.csv">position check</a>.</p>
<table><tr><th>First peak<th>Second peak<th>Arcsec<th>Core<th>Outer<th>Core before<th>Core after{''.join(body)}</table>
<p>Positions for 7120156 agree to 1.91 arcseconds across two sectors. The two halves also agree within two arcseconds inside each sector. Yet the central correlation is only 0.36 and the displaced aperture rises by 7.14 robust standard deviations in sector 38. A recurrent source and changes in illumination both remain possible. For 6679795 the outer pixels agree even better than the center. Broad structure appears to repeat there. For 7793608 a central correlation of 0.82 warrants attention, though the centroid moves 15.7 arcseconds within sector 36 and sector 37 lacks a nearby full-cadence pass.</p>
<h2>How to read the correlations</h2>
<p>Each saved half-day median around the peak is differenced against the median from three to 0.75 days earlier. The second image is aligned to the first using the reference detector coordinates and bilinear interpolation. We compare the mean of available halves in a central 7 by 7 square and outside the central 9 by 9 square on a 15 by 15 grid. Only overlapping pixels enter each Pearson correlation. The last two columns compare the halves separately. Blank cells denote unavailable comparisons.</p>
<p>One TESS pixel spans about 21 arcseconds. The same stars, blends and instrumental changes can affect both measurements. Sampling, interpolation and reference pointing can shift centroids. These correlations carry no formal detection significance and do not determine a disposition.</p>""")
if __name__=='__main__':page()
