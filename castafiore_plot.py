"""Compare native image centroids to separate SkyBoT predictions."""
from castafiore import P,base,json,atomic,pd,np,SkyCoord,units
from astropy.coordinates import SkyOffsetFrame
def plot():
    z=json.loads(P('vet/castafiore_positions.json').read_text())
    track=pd.read_csv(base+'_track.csv')
    m=json.loads(P('ledger/36/1-3/12610406.json').read_text())
    origin=SkyCoord(m['ra'],m['dec'],unit='deg')
    frame=SkyOffsetFrame(origin=origin)
    def image(p):
        q=p.transform_to(frame)
        return 350-q.lon.arcsec*2.7,120-q.lat.arcsec*2.7
    sx,sy=image(SkyCoord(track.ra,track.dec,unit='deg'))
    dots=''.join(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="3.5"><title>BTJD {t:.5f}</title></circle>' for x,y,t in zip(sx,sy,track.btjd))
    marks=''
    body=''
    for r in z['comparison']:
        i=r['index']
        dist='Epoch unavailable'
        if 'separation_arcsec' in r:
            row=next(line for line in r['preview'].splitlines() if line.strip().startswith('1683 |')).split('|')
            p=SkyCoord(row[2].strip(),row[3].strip(),unit=(units.hourangle,units.deg))
            x,y=image(p)
            assert abs(np.hypot(sx[i]-x,sy[i]-y)/2.7-r['separation_arcsec'])<.001
            dist=f"{r['separation_arcsec']:.2f}″"
            marks+=f'<circle cx="{x:.2f}" cy="{y:.2f}" r="7"><title>Exposure {i+1} · {dist}</title></circle>'
        body+=f'<tr><td>{i+1}<td>{r["btjd"]:.6f}<td>{r["utc_jd"]:.7f}<td>{dist}'
    atomic('vet/castafiore.html',f"""<!doctype html><meta charset=utf-8><title>Asteroid crossing near 12610406</title>
<style>body{{max-width:46rem;margin:3rem auto;padding:1rem;color:#162f41;font:17px/1.55 system-ui}}td,th{{padding:.45rem;text-align:right;border-bottom:1px solid #ddd}}a{{color:#075772}}</style>
<h1>Asteroid crossing near 12610406</h1>
<p>In 40 TESS exposures the brightest residual traveled 201 arcseconds in 6.5 hours. Four available positions for (1683) Castafiore agree within five arcseconds over 5.67 hours. The observed motion excludes a stationary host transient as the explanation for this peak.</p>
<svg viewBox="0 0 700 255" role="img" aria-label="The residual moves from east to west. Four asteroid positions follow the same track.">
<rect width="700" height="255" fill="#f2f6f8"/>
<g stroke="#789" fill="none"><path d="M340 120h20M350 110v20"/><path d="M40 218h81" stroke-width="3"/></g>
<g font-family="system-ui" font-size="15" fill="#435970"><text x="40" y="240">30″</text><text x="365" y="116">Host</text><text x="30" y="33">East</text><text x="630" y="33">West</text></g>
<g fill="#086b79">{dots}</g><g fill="none" stroke="#c85421" stroke-width="2.5">{marks}</g></svg>
<p>Teal dots show measured positions. Orange rings show predictions for the TESS observer. North is up. Rings mark positions, without implying an uncertainty radius.</p>
<table><tr><th>Exposure<th>BTJD<th>UTC Julian date<th>Separation{body}</table>
<p>For each exposure we removed the barycentric time correction stored in the cutout and converted TDB to UTC. SkyBoT did not cover the first epoch. Two additional early exposures were checked after that response. The original nominal peak query used BTJD 2295.875 plus 2,457,000 and is separate from this comparison. No formal astrometric uncertainty is inferred from these offsets.</p>
<a href="36_1-3_12610406_track.csv">Track</a> · <a href="castafiore_positions.json">Queries and results</a> · <a href="36_1-3_12610406_0.html">Trigger</a> · <a href="motion.html">Motion review</a>""")
if __name__=='__main__':plot()
