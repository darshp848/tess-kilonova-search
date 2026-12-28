"""Do native replay passes near the original 121 persist under each corner substitution?"""
from checkpoint import P,atomic,json
from collections import Counter
import csv,io,math
def audit(all_reviews=False):
    f=io.StringIO()
    w=csv.writer(f,lineterminator='\n')
    w.writerow(['event','outcome','original','upper_right','upper_left','lower_right','lower_left','matches_in_variations','source'])
    counts=Counter()
    source='vet/review_audit.csv' if all_reviews else 'vet/original121.csv'
    missing=[]
    for row in csv.DictReader(P(source).open()):
        if all_reviews:
            row['cutout_sha256']=row['sha256']
            row['outcome']=row['match']
        key=row['event']
        s,d,k,j=key.split('_')
        e=json.loads(P(f'ledger/{s}/{d}/{k}.json').read_text())['events'][int(j)]
        path=key.rsplit('_',1)[0]+'_corners.json'
        if all_reviews and not P('vet/'+path).exists():
            missing.append(key)
            continue
        m=json.loads(P('vet/'+path).read_text())
        assert m['sha']==row['cutout_sha256'] and e['t']==float(row['btjd'])
        outcomes=[]
        for run in m['runs']:
            hits=[x for x in run['positive'] if abs(x['t']-e['t'])<=.75]
            outcomes.append('matched' if any(math.hypot(x['dx']-e['dx'],x['dy']-e['dy'])<=1.5 for x in hits) else 'offset' if hits else 'none')
        assert outcomes[0]==row['outcome'] and len(outcomes)==5
        n=outcomes[1:].count('matched')
        counts[(outcomes[0],n)]+=1
        w.writerow([key,row['outcome'],*outcomes,n,path])
    if all_reviews:
        meta=json.loads(P('vet/review_audit.json').read_text())
        assert sum(counts.values())+len(missing)==meta['reviewed']
        atomic('vet/corner_outcomes.csv',f.getvalue())
        report(counts,missing,meta)
        print(counts,len(missing))
        return
    assert sum(counts.values())==121
    atomic('vet/original_corners.csv',f.getvalue())
    print(counts)
def report(counts,missing,meta):
    body=''
    for mode in ['matched','offset','none']:
        cells=[counts[mode,i] for i in range(5)]
        body+='<tr><th>'+mode+''.join(f'<td>{n}' for n in [*cells,sum(cells)])
    extra=', '.join(missing) or 'None'
    atomic('vet/corner_outcomes.html',f"""<!doctype html><meta charset=utf-8><title>Full-cadence corner tests</title>
<style>body{{max-width:50rem;margin:3rem auto;font:17px/1.6 system-ui;color:#19303e}}td,th{{padding:.6rem;text-align:right;border-bottom:1px solid #ddd}}</style>
<h1>How often does a full-cadence match survive?</h1>
<p>Snapshot <code>{meta['commit'][:10]}</code> includes {meta['reviewed']} reviewed peaks from {meta['total']} triggers. The table covers {sum(counts.values())} of those reviews. Columns count how many of four single-corner replacements yield a match.</p>
<table><tr><th>Original scan<th>0<th>1<th>2<th>3<th>4<th>Total{body}</table>
<p>A match requires a passing peak within 0.75 day and 1.5 pixels of the sampled event. Offset means a time match alone. None means no pass within the time window. Each replay first reproduces the saved full-cadence results and aperture series. Then one outer 5 by 5 corner at a time is replaced by its median image plus a sky estimate from the outer strips. Central pixels are unchanged.</p>
<p>Changes can arise through background subtraction, noise estimates or selection of a different peak. Even a persistent match may reflect scattered light or a variable star. These are correlated tests on a selected sample. They do not change survey decisions or measure detection efficiency.</p>
<p><a href="reversals.html">Nine reversals in the first 1,778</a> · <a href="corner_outcomes.csv">Event outcomes</a> · <a href="corner_survey.csv">Aperture contrasts</a> · <a href="original121.html">Original cohort</a></p>
<p>Reviews awaiting a replay ({len(missing)})<br>{extra}</p>""")
if __name__=='__main__':
    import sys
    audit('--all' in sys.argv)
