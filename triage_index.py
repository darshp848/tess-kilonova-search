"""Snapshot of post-selection evidence across detectors. No selection changes."""
import csv,html,collections,json
from checkpoint import P,atomic,utc
def render():
    from archive_report import render as archive_summary
    archive_summary()
    summaries=[]
    rows=[]
    unknown=collections.Counter()
    metrics={r['event']:r for path in P('vet').glob('*_cluster.csv') for r in csv.DictReader(path.open())}
    gaps={r['key']:r for path in P('vet').glob('*_gap_test.csv') for r in csv.DictReader(path.open())}
    checks=list(csv.DictReader(open('vet/checks.csv')))
    for r in checks:
        key='_'.join(r[k] for k in ('sector','det','id','event'))
        brief=metrics.get(key,{})
        gap=gaps.get(key,{})
        if r['review']:continue
        case=P("vet",key+".json")
        if case.exists() and json.loads(case.read_text()).get("assessment"):continue
        label=html.escape(key)
        file=key+'.html'
        if P('vet',file).exists():label=f'<a href="{file}">{label}</a>'
        st=' · '.join(k for k in ('Gaia','VSX','AGN','ASASSN','GraceDB','ZTF','SkyBoT') if r[k] in ('pending','unavailable'))
        unknown.update(st.split(' · ') if st else [])
        cols=[r['btjd'],brief.get('sn'),brief.get('sky_ratio'),brief.get('offset_z'),brief.get('peer_abs_corr'),brief.get('local_flux'),brief.get('motion_px'),gap.get('matched'),r['dense'],st]
        rows.append('<tr><td>'+label+''.join('<td>'+html.escape(v or '—') for v in cols))
    for p in sorted(P('vet').glob('*_cluster.csv')):
        prefix=p.stem.removesuffix('_cluster')
        field=[x for x in checks if x['sector']+'_'+x['det']==prefix]
        if not field:continue
        n=sum(bool(x['review']) for x in field)
        missing=sum(x['dense']=='pending' for x in field)
        summaries.append(f'<tr><td><a href="{p.name}">{prefix}</a><td>{len(field)}<td>{n}<td>{missing}')
    atomic('vet/triage.html',f"""<!doctype html><meta charset=utf-8><title>Trigger follow-up snapshot</title>
<style>body{{margin:4%;font:16px/1.45 system-ui;color:#18384a}}a{{color:#00645f}}p{{max-width:78ch}}td,th{{padding:.5em;text-align:left;border-bottom:1px solid #ddd}}section{{overflow:auto}}tr:hover{{background:#edf6f6}}</style>
<h1>Trigger follow-up</h1><p>{utc()} · <strong>{len(rows)} of {len(checks)}</strong> bulk peaks await an individual assessment. Review notes remain provisional while other checks are outstanding. See the <a href="15773412.html">asteroid crossing near 15773412</a>, <a href="10809060.html">two peaks near 10809060</a>, <a href="5102.html">NGC 5102 case</a>, <a href="sector36_review.html">sector 36 review</a>, <a href="archive_coverage.html">archive coverage</a>, <a href="checks.csv">full query ledger</a>, <a href="native_support.html">native exposure counts</a>, <a href="review_audit.csv">audited native matches</a> (<a href="review_audit.json">snapshot and counts</a>), <a href="individual.html">case notes</a>, <a href="original121.html">original cohort</a> <a href="gap_review.html">gap tests</a>, <a href="corner_outcomes.html">corner tests</a>, <a href="38_3-3.html">sector 38 detector 3-3</a>, <a href="native38_31.html">sector 38 detector 3-1</a>, <a href="8922432.html">8922432</a>, <a href="cross_maps.html">repeat images</a>, <a href="motion.html">motion review</a>, <a href="paired.html">paired peaks</a>, <a href="sector37_control.html">sector 37 controls</a>, <a href="catalog_offsets.csv">catalog separations</a> <a href="shared_events.csv">shared photometry</a> <a href="repeat_visits.html">other sector searches</a> and <a href="repeat_review.html">repeat-sector measurements</a>.</p>
<p><a href="38_4-4.html">Detector 4-4 maps for sector 38</a> · <a href="2014926.json">Pre-gap comparison for 2014926</a></p><h2>Detectors with comparison tables</h2><table><tr><th>Sector and detector<th>Peaks<th>Notes<th>Dense pending{''.join(summaries)}</table>
<h2>Awaiting assessment</h2>
<p>Sky is relative to the median. Offset is the signed contrast five pixels away in robust noise units. Peer correlation measures agreement with absolute excursions in other triggered fields. Local flux is in electrons per second and motion is in pixels. The gap column indicates a nearby match after dropping the first post-gap bin. Dashes indicate unavailable or inapplicable values. These diagnostics cannot establish contamination on their own.</p>
<section><table><tr><th>Event<th>BTJD<th>S/N<th>Sky<th>Offset<th>Peer correlation<th>Local flux<th>Motion<th>Gap test<th>Dense<th>Pending or unavailable{''.join(rows)}</table></section>""")
    print(len(rows),len(checks),unknown)
if __name__=='__main__':render()
