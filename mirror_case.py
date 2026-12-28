"""Inspect signed spatial patterns across three threshold crossings in 7150195."""
import numpy as np
from checkpoint import json,P,atomic
def write():
    panels=[]
    for i,peak in enumerate([2309.375,2321.125,2322.875]):
        path='37_4-3_'+(str(i)+'_' if i else '')+'7150195_morphology.json'
        m=json.loads(P('vet/'+path).read_text())
        z=np.array(m['delta'])
        scale=np.max(abs(z))
        cells=[]
        for y in range(16,-1,-1):
            for x in range(17):
                v=z[y,x]
                color='#ae3218' if v>0 else '#135590'
                cells.append(f'<i title="x {x-8}, y {y-8}, {v:.1f}" style="background:{color};opacity:{abs(v)/scale:.4f}"></i>')
        panels.append(f'<section><a href="37_4-3_7150195_{i}.html">BTJD {peak}</a><div>{"".join(cells)}</div><a href="{path}">Scale ±{scale:.0f}</a></section>')
    atomic('vet/7150195.html','''<!doctype html><meta charset=utf-8><title>Three peaks near 7150195</title>
<style>body{font:17px/1.55 system-ui;color:#18384a;max-width:890px;margin:5vh auto}a{color:#00645f}main{display:flex;gap:15px;flex-wrap:wrap}section{flex:1;min-width:205px;text-align:center}div{position:relative;display:grid;grid-template-columns:repeat(17,1fr);background:white;margin:10px 0}i{aspect-ratio:1}div:after{content:"";position:absolute;inset:29.41%;border:1px dashed #132430;pointer-events:none}</style>
<h1>Three peaks near 7150195</h1><p>The <a href="37_4-3_7150195_0.json">catalog checks</a> returned ten Gaia sources within 75 arcseconds, all fainter than G = 17.9. None has a reported variability classification. VSX returned no entries. These results cannot exclude an uncataloged variable.</p>
<p>The pattern repeats across the detector stamp and changes sign. This strongly favors a shared image artifact. A weaker superposed source remains possible.</p><main>'''+''.join(panels)+'''</main>
<p>Red shows a rise and blue a decline in electrons per second relative to each peak’s own earlier reference. The 17×17 images use separate symmetric scales. The dashed box marks the central 7×7 pixels. Hover for pixel values.</p>
<p>Outside the box, the first and last maps have a correlation of 0.99982 despite being 13.5 days apart. The intervening map is almost their negative, with correlations of −0.99662 and −0.99530. The pattern persists far beyond the selected apertures. Regression on neighboring pixels reduces peak contrasts of 70, 1,757 and 53 to about 1.7, −5.2 and −0.7 electrons per second. That test can also absorb real light from an extended blend.</p>
<p>The first event loses its dense pass, the second passes in a different aperture and the third retains a matching pass. At the first and third epochs the fitted compact amplitude continues rising for more than a day. The shifted aperture at the intervening peak has negative fitted amplitude despite its 254σ sampled excess. All three sampled peaks survive the gap test. Timing alone would miss this spatial evidence.</p>
<p><a href="repeat_maps.csv">Spatial comparisons</a> · <a href="37_4-3_7150195_dense.json">Full cadence</a> · <a href="37_4-3_7150195_0_profile_fixed.csv">First fit</a> · <a href="37_4-3_7150195_1_profile_fixed.csv">Second fit</a> · <a href="37_4-3_7150195_2_profile_fixed.csv">Third fit</a> · <a href="../repeat_maps.py">Calculation</a></p>''')
if __name__=='__main__':write()
