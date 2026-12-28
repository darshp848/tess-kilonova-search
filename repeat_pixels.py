"""Inspect the localization and stability of a repeat-sector maximum from its cached cutout."""
from calibration import P,json,sha,fits,WCS,np,atomic
from urllib.parse import urlparse,parse_qs
import sys
def inspect(key):
    m=json.loads(P('vet/recurrence/'+key+'.json').read_text())
    q=parse_qs(urlparse(m['url']).query)
    ra,dec=float(q['ra'][0]),float(q['dec'][0])
    p=P(f"cache/{m['sector']}_{ra}_{dec}_11.zip")
    assert sha(p.read_bytes())==m['sha']
    with fits.open(p) as h:
        a=h[1].data
        w=WCS(h[2].header)
        xy=w.all_world2pix([[ra,dec]],0)[0]
        x,y=np.rint(xy).astype(int)
        cube=a['FLUX'][:,y-4:y+5,x-4:x+5].astype(float)
        t=a['TIME'].astype(float)
        good=(a['QUALITY']==0)&np.isfinite(t)&np.isfinite(cube).all((1,2))
        u=(np.floor(t*4)+.5)/4
        peak=m['epoch']
        pre=good&(u>=peak-3)&(u<=peak-.75)
        direction='before'
        if not pre.any():
            direction='after'
            pre=good&(u>=peak+.75)&(u<=peak+3)
        if not pre.any():return
        ref=np.median(cube[pre],axis=0)
        rows=[]
        for b in np.unique(u[good&(abs(u-peak)<=1.5)]):
            use=good&(u==b)
            z=np.median(cube[use],axis=0)-ref
            sky=float(np.median(z))
            z-=sky
            iy,ix=np.unravel_index(z.argmax(),z.shape)
            rows.append(dict(btjd=b,n=int(use.sum()),median_sky_change=sky,maximum=[int(ix)-4,int(iy)-4],peak=float(z.max()),central=float(z[3:6,3:6].sum()),difference=np.round(z,3).tolist()))
        atomic('vet/repeat_'+key+'_pixels.json',json.dumps(dict(sha=m['sha'],host_xy=xy.tolist(),reference_direction=direction,reference_count=int(pre.sum()),rows=rows)))
        print(key,[(r['btjd'],r['n'],r['maximum'],round(r['peak'],1),round(r['central'],1),round(r['median_sky_change'],1)) for r in rows if abs(r['btjd']-peak)<=.25])
if __name__=='__main__':
    for key in sys.argv[1:]:inspect(key)
