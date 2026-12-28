"""Join the complete sector 36 assessment audit to independent sensitivity checks."""
from pathlib import Path
import csv,json

v=Path('vet')
def rows(pattern):
    for f in sorted(v.glob(pattern)):
        with f.open() as stream:
            yield from csv.DictReader(stream)
def indexed(pattern,key='event'):
    return {x[key]:x for x in rows(pattern) if x[key].startswith('36_')}
a=indexed('review_audit.csv')
g=indexed('36_*_gap_test.csv','key')
c=indexed('corner_outcomes.csv')
p=indexed('36_*_cluster.csv')
axis=indexed('axis_test.csv')
checks={x['data'][:-5]:x for x in rows('checks.csv') if x['sector']=='36'}
assert len(a)==1202 and a.keys()==g.keys()==p.keys()==checks.keys()==c.keys()
motion=set()
for file in ['native_motion.csv','gap_motion.csv']:
    for k,r in indexed(file).items():
        if r['travel'] and float(r['travel'])>2 and float(r['rms'])<.5:
            motion.add(k)
commit=json.loads((v/'review_audit.json').read_text())['commit']
m={k for k in a if a[k]['match']=='matched'}
stable={k for k in m if c[k]['matches_in_variations']=='4'}
first={k for k in a if g[k]['at_omitted']=='True'}
recover={k for k in a if g[k]['matched']=='True'}
def counts(group):
    return ' '.join(f'<td>{len(group & s)}</td>' for s in (a.keys(),m,stable,recover,stable&recover,motion))
def table(group):
    return f'<tr><th>{group}</th>{counts(groups[group])}</tr>'
groups={'All peaks':set(a),'First bin after longest gap':first,'Other bins':set(a)-first}
for d in sorted({k.split('_')[1] for k in a}):
    groups[d]={k for k in a if k.split('_')[1]==d}
def record(k):
    score=axis.get(k,{}).get('central_power_explained','')
    native=json.loads((v/(k+'_native.json')).read_text())['local']
    trace=' / '.join('—' if z is None else f'{z:.1f}' for z in native['quartiles'][2:5])
    return f"""<tr><td><a href="{a[k]['assessment']}">{k}</a></td><td>{a[k]['btjd']}</td><td>{p[k]['peer_abs_corr'] or '—'}</td><td>{p[k]['offset_z']}</td><td>{score or '—'}</td><td><a href="{k}_native.json">{trace}</a></td><td>{'yes' if k in motion else '—'}</td></tr>"""
print(len(m),len(stable),len(first),len(first&recover),len(stable&recover),motion,len(axis))
out=f"""<!doctype html><meta charset="utf-8"><title>Sector 36 individual review</title>
<style>body{{font:17px/1.5 system-ui;color:#182944;margin:3em auto;max-width:60em;padding:1em}}td,th{{padding:.3em .55em;border-bottom:1px solid #ccd;text-align:right}}th:first-child{{text-align:left}}tr:nth-child(even){{background:#eef5fa}}a{{color:#006790}}</style>
<h1>Sector 36 · individual review</h1>
<p>All 1,202 positive peaks have <a href="individual.html">individual notes</a> and full-cadence data at audit {commit[:8]}. Of {len(m)} time and position matches, {len(stable)} retained a match under all four alternative corner backgrounds. Only {len(stable&recover)} also matched when the first sampled bin after the longest gap was removed in a separate replay.</p>
<p>{len(first)} peaks fell in that first bin. Only {len(first&recover)} of these retained a nearby pass on omission. Losing the bin could also remove a real brief transient. These tests describe sensitivity to sampling and background. They impose no new rejection rule.</p>
<table><tr><th>Subset</th><th>Peaks</th><th>Native match</th><th>Native + four corners</th><th>Gap replay match</th><th>Both tests and native</th><th>Motion flags</th></tr>
{''.join(map(table,groups))}</table>
<h2>Peaks with matches in both tests and at full cadence</h2>
<p>Event links open assessments. Flux links open the full-cadence series. Local values are median aperture fluxes after subtracting a surrounding ring and the median level one to three days later. Each bin spans six hours. Peer correlation measures shared changes in absolute residuals. Displaced significance measures flux elsewhere in the stamp. The strip fraction estimates central power explained by outer rows and columns. Negative values indicate a poor prediction. Shared variation can coexist with a local source.</p>
<table><tr><th>Event</th><th>BTJD</th><th>Peer correlation</th><th>Displaced σ</th><th>Strip fraction</th><th>Local flux before / peak / after</th><th>Motion flag</th></tr>
{''.join(record(k) for k in sorted(stable&recover))}</table>
<p>Motion flags require travel above two pixels and RMS below half a pixel in either <a href="native_motion.csv">native</a> or <a href="gap_motion.csv">gap</a> fits. A dash includes insufficient sampling. See <a href="motion.html">track evidence</a> and <a href="castafiore.html">the Castafiore identification</a>.</p>
<h2>Four close checks</h2>
<p><strong>8150011 stays open.</strong> The local rise lasts two bins. The <a href="36_4-2_native_peers.csv">native peer comparison</a> shows weak anticorrelation (−0.27 over 432 frames). A line through the <a href="36_4-2_8150011_motion.json">brightest residuals</a> misses by 3.43 pixels RMS, so it does not establish a moving object. In the next bin the <a href="8150011_shape.csv">outer residual pattern</a> retains a correlation of 0.96 with the peak. Scaling the peak by the outer pixels predicts 20.3 flux units in the central nine, close to the observed 20.0. This comparison uses a fitted plane and an earlier reference. Extended contamination is plausible, although the same scaling predicts the preceding bin poorly. Sectors 33 and 35 showed no sampled repeat.</p>
<p><strong>1210017 and 1321289.</strong> At the catalogued variable positions, peak-bin Gaussian amplitudes of <a href="36_2-1_1210017_vsx_light.csv">21.5</a> and <a href="36_2-2_1321289_vsx_light.csv">−1.5</a> fall inside their respective 5th to 95th percentile ranges more than three days from the trigger, using a width of 0.85 pixel. Proximity alone cannot assign either peak to a variable.</p>
<p><strong>6679814.</strong> The local rise peaks before the selected bin. The fixed <a href="36_4-4_6679814_0_profiles.json">compact fit</a> at width 0.85 pixel is negative under both linear and quadratic background models. A <a href="cross_positions.csv">sector 38 peak</a> lies 35.4 arcseconds away using sampled centroids. A common source remains uncertain.</p>
<h2>Remaining uncertainty</h2>
<p>For examples of competing explanations see <a href="8922432.html">recurring illumination at 8922432</a>, <a href="8901961.html">the dwarf nova near 8901961</a> and the <a href="original121.html">original 121 cases</a>. Catalog coverage and repeat-sector follow-up are incomplete. No kilonova identification follows from these tests.</p>
<p><a href="../ledger/36/summary.html">Sector ledger</a> · <a href="review_audit.csv">Audit</a> · <a href="corner_outcomes.csv">Corners</a> · <a href="gap_review.html">Gap replay</a> · <a href="axis_test.csv">Strip estimates</a> · <a href="archive_coverage.html">Archive coverage</a></p>"""
(v/'sector36_review.html').write_text(out)
