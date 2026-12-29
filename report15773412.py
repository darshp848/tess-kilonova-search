"""Compare the measured motion with the spacecraft ephemeris queries."""
from checkpoint import P,atomic,json
from astropy.coordinates import SkyCoord
from astropy import units as u
from html import escape
base='38_1-3_15773412'
p=json.loads(P('vet/'+base+'_pairs.json').read_text())
q=json.loads(P('vet/'+base+'_sky.json').read_text())
points=p['pairs']
circles=''
rows=''
pred=[]
for i,r in enumerate(points):
    circles+=f'<circle cx="{340+50*r["x"]}" cy="{200-50*r["y"]}" r="6" fill="#00776c"><title>Pair {i+1}, BTJD {r["btjd"]:.5f}</title></circle>'
for a in q:
    i=a['pair']
    r=points[i]
    value='Epoch unavailable'
    if a['valid']:
        item,=[line.split('|') for line in a['response'].splitlines() if line.strip().startswith('67535 ')]
        pos=SkyCoord(item[2],item[3],unit=(u.hourangle,u.deg))
        pred.append(pos)
        sep=pos.separation(SkyCoord(r['ra'],r['dec'],unit=u.deg)).arcsec
        assert abs(sep-float(item[-1]))<.02
        value=f'{sep:.2f}″'
    rows+=f"""<tr><td><a href="{escape(a['url'])}">{r['utc_jd']:.7f}</a></td><td>{r['ra']:.6f}</td><td>{r['dec']:.6f}</td><td>{value}</td></tr>"""
def delta(a,b):return [round(float(x.arcsec),1) for x in a.spherical_offsets_to(b)]
meas=delta(*(SkyCoord(points[i]['ra'],points[i]['dec'],unit=u.deg) for i in (0,-1)))
exp=delta(pred[0],pred[-1])
print(meas,exp)
atomic('vet/15773412.html',f"""<!doctype html><meta charset="utf-8"><title>Asteroid crossing near 15773412</title>
<style>body{{max-width:750px;margin:4vh auto;font:17px/1.55 system-ui;color:#18384a}}a{{color:#00645f}}td,th{{padding:.45em;text-align:right;border-bottom:1px solid #cadadc}}svg{{width:100%;background:#f3f8fa}}</style>
<h1>A moving source near 15773412</h1>
<p>Sector 38 · camera 1 · CCD 3 · BTJD 2350.875</p>
<p><strong>Probable (67535) 2000 RY100.</strong> The sampled peak reached 6.57σ. It failed the full-cadence transient test. Ten consecutive exposures in the six-hour bin exceeded half the local maximum. Tracking the source explains this short rise as an aperture crossing.</p>
<svg viewBox="0 0 640 290" role="img" aria-label="The peak moves from upper left to lower right through the selected aperture.">
<rect x="215" y="75" width="150" height="150" fill="#e3eadb" stroke="#597142" stroke-dasharray="5 4"/>{circles}
<text x="26" y="22">Start</text><text x="542" y="235">End</text><text x="26" y="270">Shaded square shows the 3 × 3 aperture</text></svg>
<p>Each point marks the brightest pixel after averaging a separate pair of exposures and smoothing with a 0.7-pixel Gaussian. Overlapping points are possible. The reference spans BTJD 2350.4–2350.7. The fitted path spans {p['travel']:.2f} pixels. The RMS residual falls from {p['fixed_rms']:.2f} pixels for a fixed position to {p['moving_rms']:.2f} for constant velocity. This diagnostic follows inspection of noisy single-frame maxima.</p>
<table><tr><th>UTC Julian date</th><th>Measured RA °</th><th>Dec °</th><th>SkyBoT offset</th></tr>{rows}</table>
<p>The measured first-to-last displacement is {-meas[0]}″ west and {meas[1]}″ north. SkyBoT predicts {-exp[0]}″ west and {exp[1]}″ north for the TESS observer. Positions use whole pixels, about 21″ across. The third query returned an unsupported epoch. The moving signal is rejected as a stationary transient. A weaker superposed signal cannot be excluded.</p>
<p><a href="{base}_0.html">Trigger</a> · <a href="{base}_track.csv">Single exposures</a> · <a href="{base}_pairs.json">Exposure pairs</a> · <a href="{base}_sky.json">SkyBoT responses</a> · <a href="../moving15773412.py">Measurement code</a></p>""")
