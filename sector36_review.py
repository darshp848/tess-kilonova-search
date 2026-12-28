"""Join the complete sector 36 assessment audit to independent sensitivity checks."""
from pathlib import Path
import csv,json,html
from collections import Counter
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
    return f"""<tr><td><a href="{a[k]['assessment']}">{k}</a></td><td>{a[k]['btjd']}</td><td>{p[k]['peer_abs_corr'] or '—'}</td><td>{p[k]['offset_z']}</td><td>{score or '—'}</td><td>{'yes' if k in motion else '—'}</td></tr>"""
print(len(m),len(stable),len(first),len(first&recover),len(stable&recover),motion,len(axis))
