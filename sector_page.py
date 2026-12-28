"""Render a reconciled sector with the frozen control counts and omission test."""
from checkpoint import P,atomic,json
import csv,sys
from collections import Counter
def report(s):
    root=P('ledger')/str(s)
    m=json.loads((root/'reconciled.json').read_text())
    rows=[r for r in csv.DictReader(open('batches.csv')) if int(r['sector'])==s]
    assert len(set(r['det'] for r in rows))==len(rows)==16
    def total(k):return sum(int(r[k]) for r in rows)
    assert total('positive')==m['triggers']
    gaps=Counter()
    for r in rows:
        g=list(csv.DictReader(open(f"vet/{s}_{r['det']}_gap_test.csv"))) if int(r['positive']) else []
        assert len(g)==int(r['positive'])
        gaps.update((x['at_omitted']=='True',x['matched']=='True') for x in g)
    print(gaps)
    gaprows=''.join(f'<tr><td>{name}<td>{gaps[b,True]+gaps[b,False]:,}<td>{gaps[b,True]:,}<td>{gaps[b,False]:,}' for name,b in [('First bin after the gap',True),('Other bins',False)])
    counts=''.join(f"<tr><td><a href='{r['det']}/fields.csv'>{r['det']}</a><td>{r['searched']}<td>{r['edge']}<td>{r['positive']}<td>{r['negative']}<td>{r['reverse']}<td>{r['displaced']}" for r in rows)
    more='<p><a href="../../vet/sector37_control.html">Sector 37 controls</a> · <a href="../../vet/37_orbit_pairs.html">Repeated peaks</a> · <a href="../../vet/1153264.html">Dwarf nova near 1153264</a></p>' if s==37 else ''
    atomic(root/'summary.html',f"""<!doctype html><meta charset=utf-8><title>Sector {s} coverage and review</title>
<style>body{{font:17px/1.5 system-ui;max-width:52rem;margin:4rem auto;color:#18384a}}a{{color:#00645f}}td,th{{padding:.35rem .64rem;text-align:right;border-bottom:1px solid #d5dce5}}td:first-child{{text-align:left}}</style>
<h1>Sector {s} coverage and review</h1>
<p>Across {m['visits']:,} visits to {m['galaxies']:,} distinct galaxies, the survey searched {m['searched_galaxies']:,} galaxies and excluded {m['excluded_galaxies']:,}. {m['overlaps']:,} galaxies appeared on multiple detectors. The <a href="reconciled.json">reconciliation</a> accounts for all 16 detectors.</p>
<p>Of {total('frames'):,} sampled frames, {total('good_frames'):,} passed quality checks. The search yielded {total('positive'):,} positives, {total('negative'):,} negative controls, {total('reverse'):,} time-reversed controls and {total('displaced'):,} displaced controls. These counts share pixels and illumination changes. Individual review continues.</p>
<h2>Omitting the first bin after the longest gap</h2>
<table><tr><th>Original peak<th>Total<th>Remained nearby<th>Lost or moved{gaprows}</table>
<p>Nearby passes fall within 0.75 day and 1.5 pixels. Omission can also erase a real transient. All original triggers remain under review.</p>{more}
<h2>Detector records</h2><table><tr><th>Fields<th>Searched<th>Edge<th>Positive<th>Negative<th>Reversed<th>Displaced{counts}</table>
<p><a href="../../vet/gap_review.html">Sampling checks</a> · <a href="../../vet/triage.html">Review queue</a> · <a href="../../vet/individual.html">Case notes</a></p>""")
if __name__=='__main__':report(int(sys.argv[1]))
