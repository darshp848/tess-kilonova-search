"""Display detector-position dependence among all searched fields in 38 4-4."""
from checkpoint import P,atomic
import csv
from collections import defaultdict,Counter
def report():
    fields={r['id'] for r in csv.DictReader(open('ledger/38/4-4/fields.csv')) if r['state']=='searched'}
    coords={r['id']:(float(r['x']),float(r['y'])) for r in csv.DictReader(open('index/38.fields')) if r['det']=='4-4' and r['id'] in fields}
    assert len(coords)==len(fields)==1730
    passes=defaultdict(set)
    for r in csv.DictReader(open('ledger/38/4-4/events.csv')):
        if r['reason']=='pass':passes[abs(float(r['t'])),r['mode']].add(r['id'])
    def area(x,y):return int(x>=1068)+2*int(y>=1024)
    population=Counter(area(x,y) for x,y in coords.values())
    blocks=[]
    for t in [2348.125,2348.625]:
        cards=[]
        for mode,color in [('positive','#027366'),('negative','#a54223'),('displaced','#5047ae')]:
            sel=passes[t,mode]
            levels=Counter(area(*coords[k]) for k in sel)
            plots=[]
            for k,(x,y) in sorted(coords.items(),key=lambda z:z[0] in sel):
                on=k in sel
                plots.append(f'<circle cx="{(x-44)/8:.1f}" cy="{256-y/8:.1f}" r="{1.65 if on else .65}" fill="{color if on else "#bec9cf"}"><title>{k}</title></circle>')
            cards.append(f"""<article><b style="color:{color}">{mode.capitalize()} · {len(sel)}</b>
<svg viewBox="0 0 256 256" role="img" aria-label="{mode} passes at {t}"><path d="M0 128H256M128 0V256" stroke="#dae1e4"/>{''.join(plots)}</svg>
<div>{''.join(f'<span>{levels[i]}/{population[i]} · {100*levels[i]/population[i]:.1f}%</span>' for i in [2,3,0,1])}</div></article>""")
        blocks.append(f'<h2>BTJD {t}</h2><section>{"".join(cards)}</section><p><a href="38_4-4_{t}_controls.csv">Counts by quadrant and magnitude</a> · <a href="38_4-4_{t}_offsets.csv">Passing apertures</a></p>')
    atomic('vet/38_4-4.html',"""<!doctype html><meta charset=utf-8><title>Sector 38 detector 4-4</title><style>
body{font:16px/1.5 system-ui;color:#18384a;margin:3rem auto;width:94%;max-width:980px}p{max-width:80ch}section{display:grid;grid-template-columns:repeat(auto-fit,minmax(265px,1fr));gap:1.25rem}article{text-align:center}svg{display:block;margin:.6rem auto;background:#f7f9fb;width:100%}div{display:grid;grid-template-columns:1fr 1fr;gap:2px;font-size:14px}span{background:#f1f5f6;padding:.4rem}a{color:#00645f}</style>
<h1>Sector 38 · detector 4-4</h1>
<p>The concentration of triggers shifts across the detector in 12 hours. In the upper right, 93 of 301 positions pass the positive search at the first epoch and only six at the second. In the lower left the count increases from six to 42 among 186 positions. Negative and displaced controls also change with position, suggesting a detector-wide contribution.</p>
<p>Gray dots show all 1,730 searched catalog positions. Color marks a pass in the indicated mode at that time. Tables beneath each map follow the same orientation, with detector x increasing to the right and y upward. Each cell divides passes by the searched positions in that quadrant. Hover over a dot for its catalog ID.</p>"""+''.join(blocks)+"""
<p>The epochs were chosen after screening. Adjacent fields may share pixels, and the same field can pass in more than one mode. These maps describe the contamination environment. Individual peaks may also include astrophysical light.</p>
<a href="quiet38.html">Two earlier peaks</a> · <a href="38_4-4_cluster.csv">Individual diagnostics</a> · <a href="38_4-4_gap_test.csv">Gap check</a> · <a href="../ledger/38/4-4/fields.csv">All visits</a>""")
if __name__=='__main__':report()
