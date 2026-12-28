from checkpoint import *
import numpy as np
def stamp(a):
    if a is None:return "<p>Image unavailable</p>"
    a=np.asarray(a)
    c=max(.01,float(np.percentile(abs(a),97)))
    def rgb(x):
        u=min(1,abs(float(x))/c)**.6
        return '#%02x%02x%02x'%tuple(int(247*(1-u)+v*u) for v in ((171,42,12) if x>0 else (20,84,151)))
    pixels=''.join(f'<rect x="{x}" y="{16-y}" width="1.01" height="1.01" fill="{rgb(a[y,x])}"/>' for x in range(17) for y in range(17))
    return f'<svg viewBox="0 0 17 17" width="100%">{pixels}<circle cx="8.5" cy="8.5" r="1.5" fill="none" stroke="#333" stroke-width=".09"/></svg><small>Scale ±{c:.2f} e⁻/s</small>'
def render(p):
    f=json.loads(p.read_text())
    for j,e in enumerate(f['events']):
        key=f'{p.parent.parent.name}_{p.parent.name}_{p.stem}_{j}'
        m=json.loads(P(f'vet/{key}_diagnostics.json').read_text())
        stamps=f['evidence'][j]['stamps']
        u=np.array(f['bins'])
        b=np.array(f['apertures'])
        z=b[:,4+e['dx']+3*e['dy']]
        pts=''.join(f'<circle cx="{20+820*(x-u.min())/np.ptp(u):.2f}" cy="{135-115*(y-z.min())/np.ptp(z):.2f}" r="3" fill="{("#b13a21" if x==e["t"] else "#175068")}"/>' for x,y in zip(u,z))
        figures=''.join(f'<figure>{stamp(image)}<figcaption>{label}</figcaption></figure>' for image,label in zip(stamps,['Before','Rising side','Falling side','Late']))
        atomic(f'vet/{key}.html',f"""<!doctype html><meta charset=utf-8><title>GLADE+ {p.stem}</title><style>body{{max-width:940px;margin:5% auto;font:17px/1.5 system-ui;color:#18384a}}figure{{width:23%;margin:1%;display:inline-block}}figcaption{{font-weight:bold}}</style><h1>GLADE+ {p.stem}</h1>
        <p>Sector {p.parent.parent.name} · detector {p.parent.name} · {f['ra']:.6f}°, {f['dec']:.6f}° · {f['distance']:.2f} Mpc</p>
        <p>Peak at BTJD {e['t']}, {e['flux']:.2f} ± {e['error']:.2f} e⁻/s above baseline ({e['sn']:.2f}σ). Approximate absolute magnitude {20.44-2.5*np.log10(e['flux'])-5*np.log10(f['distance'])-25:.1f} before corrections.</p>
        <h2>Reference-subtracted stamps</h2>{figures}<p>Red indicates excess flux, blue a deficit. The ring marks the rounded host position. Each stamp uses its own 97th percentile absolute scale.</p>
        <h2>Quarter-day aperture medians</h2><svg viewBox="0 0 860 160" width="100%">{pts}</svg>
        <p>BTJD {u.min()} to {u.max()} · range {z.min():.1f} to {z.max():.1f} e⁻/s · peak marked red</p>
        <p>This peak follows the largest gap by {m['after_gap_days']:.2f} days. Within half a day, {m['nearby_threshold_fields']} detector fields have six-sigma maxima in at least one search direction. The central seven-pixel square changes by {m['local_extrema'][0]:.1f} to {m['local_extrema'][1]:.1f} e⁻/s. Mixed signs warrant pointing and crowding checks.</p>
        <a href="../{p}">Time series and pixels</a> · <a href="{key}_diagnostics.json">Control and coincidence data</a>""")
if __name__=='__main__':
    for p in P('ledger').glob('*/*/[0-9]*.json'):render(p)
