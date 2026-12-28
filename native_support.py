"""Count native samples at both reported and recovered epochs without reselecting peaks."""
from dense_geometry import P,json,np,unpack,atomic
from collections import Counter
import csv,io
def report():
    buf=io.StringIO()
    w=csv.writer(buf,lineterminator='\n')
    w.writerow(['event','sampled_btjd','accepted','preceding_bin','following_bin','median_occupied','span_minutes','match_btjd','match_accepted','first_after_longest_gap','geometry'])
    counts=Counter()
    for r in csv.DictReader(open('vet/review_audit.csv')):
        k,j=r['event'].rsplit('_',1)
        s,d,uid=k.split('_')
        path=P(f'vet/{k}_geometry.json')
        if not path.exists():
            counts['missing']+=1
            continue
        g=json.loads(path.read_text())
        assert g['sha256']==r['sha256']
        t=unpack(g['time_f8'],'<f8')[unpack(g['accepted_u1'],'u1')>0]
        assert len(t)==int(r['accepted'])
        a=(np.floor(t*4)+.5)/4
        u=float(r['btjd'])
        gap=a[np.argmax(np.diff(t))+1]
        ref=np.median(np.unique(a,return_counts=True)[1])
        def n(v):return int((a==v).sum())
        e=json.loads(P(f'ledger/{s}/{d}/{uid}.json').read_text())['events'][int(j)]
        dense=json.loads(P(f'vet/{k}_dense.json').read_text())
        hits=[q for q in dense['results']['positive']['events'] if q['reason']=='pass' and abs(q['t']-u)<=.75 and np.hypot(q['dx']-e['dx'],q['dy']-e['dy'])<=1.5]
        assert bool(hits)==(r['match']=='matched'),r
        v=min((x['t'] for x in hits),key=lambda q:abs(q-u),default=None)
        w.writerow([r['event'],u,n(u),n(u-.25),n(u+.25),ref,round(np.ptp(t[a==u])*1440,2) if n(u) else '',v,n(v) if v else '',u==gap,path.name])
        counts['all']+=1
        counts['sparse']+=int(n(u)<ref/2)
        counts['gap']+=int(u==gap)
        if v:
            counts['match']+=1
            counts['thin_match']+=int(n(v)<ref/2)
            counts['shift']+=int(v!=u)
    print(counts)
    atomic('vet/native_support.csv',buf.getvalue())

def page():
    rows=list(csv.DictReader(open('vet/native_support.csv')))
    audit=json.loads(P('vet/review_audit.json').read_text())
    groups={'All':rows}
    for r in rows:groups.setdefault(r['event'].split('_')[0],[]).append(r)
    lines=[]
    for name,values in groups.items():
        m=[x for x in values if x['match_btjd']]
        def short(x,key):return int(x[key])<float(x['median_occupied'])/2
        values=[len(values),sum(short(x,'accepted') for x in values),len(m),sum(short(x,'match_accepted') for x in m),sum(x['match_btjd']!=x['sampled_btjd'] for x in m),sum(x['first_after_longest_gap']=='True' for x in m)]
        lines.append(f'<tr><th>{name}</th>'+''.join(f'<td>{v}</td>' for v in values)+'</tr>')
    assert len(rows)<=audit['reviewed']
    atomic('vet/native_support.html',f"""<!doctype html><meta charset="utf-8"><title>Native coverage at detected peaks</title>
<style>body{{font:17px/1.5 system-ui;color:#18384a;max-width:850px;margin:4vh auto}}td,th{{padding:.55em;border-bottom:1px solid #ccd;text-align:right}}</style>
<h1>How much of each peak was observed?</h1>
<p>At audit {audit['commit'][:8]}, exact timing masks cover {len(rows)} of {audit['reviewed']} assessed peaks. Counts refer to peaks. Two peaks in one field can share exposures.</p>
<p>A sparse bin has fewer than half as many usable native exposures as the median occupied six-hour bin in that field. This descriptive check leaves the selection unchanged. A native match lies within 0.75 days and 1.5 pixels of the sampled detection. When several qualify, the table uses the nearest in time.</p>
<table><tr><th>Sector</th><th>Peaks</th><th>Sparse sampled epoch</th><th>Native matches</th><th>Sparse match epoch</th><th>Match in another bin</th><th>Matches with sampled peak just after longest native gap</th></tr>
{''.join(lines)}</table>
<p>At <a href="37_1-2_1157311_0_native.json">1157311</a> only three accepted frames fell in the selected bin. The aperture passed, yet subtracting the local ring yielded a median about 140 flux units below the later baseline. The nearby field <a href="37_1-2_1154090_0_native.json">1154090</a> rose by about 21 units in three frames at the same epoch. The missing preceding bins limit both rise measurements.</p>
<p><a href="native_support.csv">Counts, spans and geometry files</a> · <a href="review_audit.csv">Assessment audit</a> · <a href="gap_review.html">Sampled gap test</a></p>""")
if __name__=="__main__":
    report()
    page()
