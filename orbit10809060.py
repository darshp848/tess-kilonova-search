"""Signed native difference patterns for the sector 38 double peak."""
from checkpoint import P,json,atomic
import numpy as np
from html import escape
def report():
    fields=['38_3-4_10809060_morphology.json','38_3-4_1_10809060_morphology.json']
    maps=[np.asarray(json.loads((P('vet')/f).read_text())['delta']) for f in fields]
    y,x=np.mgrid[-8:9,-8:9]
    core=np.maximum(abs(x),abs(y))<=3
    def rho(mask):
        return np.corrcoef([z[mask] for z in maps])[0,1]
    events=json.loads(P('ledger/38/3-4/10809060.json').read_text())['events']
    native=json.loads(P('vet/38_3-4_10809060_dense.json').read_text())['results']['positive']['events']
    panels=[]
    scale=np.max(np.abs(maps))
    for j,(z,f,e) in enumerate(zip(maps,fields,events)):
        q,=[r for r in native if r['reason']=='pass' and r['t']==e['t']]
        rect=[]
        for row in reversed(range(17)):
            for col in range(17):
                v=z[row,col]
                color='#b33b15' if v>0 else '#005b9b'
                rect.append(f'<rect x="{col}" y="{16-row}" width="1" height="1" fill="{color}" opacity="{abs(v)/scale:.5f}"><title>{col-8}, {row-8} · {v:.3f}</title></rect>')
        for r,color in [(e,'#16161e'),(q,'#008060')]:
            rect.append(f'<rect x="{7+r["dx"]}" y="{7-r["dy"]}" width="3" height="3" fill="none" stroke="{color}" stroke-width=".11"/>')
        panels.append(f"""<article><a href="38_3-4_10809060_{j}.html">BTJD {e['t']}</a><svg viewBox="0 0 17 17">{''.join(rect)}</svg>
        Sampled {e['sn']:.2f}σ · native {q['sn']:.2f}σ<br><a href="{f}">Signed pixel values</a></article>""")
    atomic('vet/10809060.html',f"""<!doctype html><meta charset="utf-8"><title>Two peaks near 10809060</title>
<style>body{{font:17px/1.5 system-ui;color:#18384a;max-width:760px;margin:5vh auto}}main{{display:flex;gap:2em}}article{{flex:1}}svg{{width:100%}}a{{color:#00645f}}</style>
<h1>Two peaks 13.5 days apart</h1>
<p>Sector 38 · detector 3-4 · GLADE+ 10809060</p>
<p>Both peaks survive the sampled gap test. The native search selects different aperture centers. The first moves one row and the second moves two, beyond the 1.5-pixel matching tolerance.</p>
<main>{''.join(panels)}</main>
<p>Black squares mark sampled apertures and green squares mark native ones. Red indicates a rise and blue a decline, on the same scale of ±{scale:.2f} electrons per second. Detector row increases upward.</p>
<p>The central seven-by-seven differences have correlation {rho(core):.3f}, while the outer pixels have correlation {rho(~core):.3f}. The central pattern largely reverses. The first displaced measurement is quiet. The second falls by 5.94 robust scatter units and tracks its aperture in the opposite direction.</p>
<p>Recurring field structure or redistribution is plausible. The two dates alone do not identify a periodic source. A superposed variable remains possible.</p>
<p><a href="38_3-4_cluster.csv">Displaced measurements</a> · <a href="38_3-4_gap_test.csv">Gap test</a> · <a href="38_3-4_10809060_dense.json">Native search</a> · <a href="repeat_maps.csv">Map comparisons</a></p>""")
if __name__=='__main__':report()
