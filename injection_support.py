"""Reconstruct the time coverage available to each blind injection from its host mask."""
from checkpoint import P,json,atomic
import numpy as np,csv,io,math
from collections import defaultdict,Counter
def audit():
    strata=defaultdict(list)
    detail=io.StringIO()
    w=csv.writer(detail,lineterminator='\n')
    w.writerow(['sector','det','host','trial','class','epoch','T','usable_frames','sampled_frames','possible_peak_bins','peak_gap_days','prior','hit'])
    fields=0
    for receipt in sorted(P('ledger').glob('*/*/done.json')):
        p=receipt.parent
        f=p/'blind.json'
        if not f.exists():
            assert json.loads(receipt.read_text())['searched']==0
            continue
        m=json.loads(f.read_text())
        fields+=1
        with (p/'fields.csv').open() as fp:
            field=next(r for r in csv.DictReader(fp) if r['state']=='searched')
        assert int(field['id'])==int(m['id'])
        frames=list(csv.DictReader((p/'frames.csv').open()))
        t=np.array([float(r['t']) for r in frames if int(r['q'])==0])
        mask=field['valid_bits']
        if mask!='*':t=t[np.unpackbits(np.frombuffer(bytes.fromhex(mask),dtype='u1'))[:len(t)].astype(bool)]
        bins=(np.unique(np.floor(t*4))+.5)/4
        assert len(bins)==int(field['bins']) and len(t)==int(field['good'])
        dt=bins[None,:]-bins[:,None]
        supported=((dt>=-3)&(dt<=-.75)).sum(1)>=3
        supported&=((dt>=1)&(dt<=2)).sum(1)>=2
        supported&=((dt>=2)&(dt<=10)).sum(1)>=2
        supported&=(abs(dt)==.25).any(1)&((dt>=-1)&(dt<0)).any(1)
        assert Counter(e['kind'] for e in m['trials'])=={'fast':24,'slow':4,'flare':4}
        for j,e in enumerate(m['trials']):
            n=int(np.sum(supported&(abs(bins-e['t'])<=.75)))
            assert abs(min(abs(t-e['t']))-e['gap'])<1.e-5
            assert not e['hit'] or (n and not e['prior'])
            w.writerow([p.parent.name,p.name,m['id'],j,e['kind'],e['t'],e['mag'],len(t),len(frames),n,e['gap'],e['prior'],e['hit']])
            frac=len(t)/len(frames)
            for tag in ['all','support_none' if n==0 else 'support_1_to_3' if n<=3 else 'support_4_plus','frames_under_90pct' if frac<.9 else 'frames_90_to_under_99pct' if frac<.99 else 'frames_99pct_plus','T'+str(int(e['mag']))]:
                strata[e['kind'],tag].append((e['prior'],e['hit']))
    out=io.StringIO()
    w=csv.writer(out,lineterminator='\n')
    w.writerow(['kind','stratum','N','prior','hits','low95','high95'])
    for (kind,tag),values in sorted(strata.items()):
        n=len(values)
        prior,h=np.sum(values,axis=0).astype(int)
        z=1.959964
        c=(h+.5*z*z)/(n+z*z)
        err=z/(n+z*z)*math.sqrt(h*(n-h)/n+.25*z*z)
        w.writerow([kind,tag,n,prior,h,round(max(0,c-err),5),round(min(1,c+err),5)])
    atomic('ledger/injection_coverage.csv',detail.getvalue())
    atomic('ledger/injection_strata.csv',out.getvalue())
    rows=[]
    for r in csv.DictReader(io.StringIO(out.getvalue())):
        if r['kind']!='fast' or r['stratum'].startswith('T'):continue
        label={'all':'All fast injections','frames_under_90pct':'Under 90% of frames usable','frames_90_to_under_99pct':'90% to below 99% usable','frames_99pct_plus':'99% or more usable','support_none':'No possible peak bins','support_1_to_3':'1 to 3 possible peak bins','support_4_plus':'4 or more possible peak bins'}[r['stratum']]
        n,h=int(r['N']),int(r['hits'])
        rows.append(f"<tr><td>{label}<td>{h:,} / {n:,}<td>{h/n:.1%}<td>{float(r['low95']):.1%} to {float(r['high95']):.1%}")
    atomic('ledger/injection_coverage.html',f"""<!doctype html><meta charset=utf-8><title>Timing coverage of blind injections</title>
<style>body{{font:17px/1.6 system-ui;color:#193549;max-width:810px;margin:5vh auto;padding:1em}}a{{color:#00625d}}td,th{{text-align:right;padding:.5em;border-bottom:1px solid #cde}}td:first-child,th:first-child{{text-align:left}}</style>
<h1>Could the observing times support a detection?</h1>
<p>The first valid field on each of {fields:,} searched detectors received 24 fast injections, four flares and four slow transients. This audit reconstructs usable times from the actual host masks. Initial full-cadence tiles are reported <a href="../validation.csv">separately</a>.</p>
<table><tr><th>Fast injections<th>Recovered<th>Fraction<th>Wilson 95% interval{''.join(rows)}</table>
<p>Frame coverage is the fraction of selected frames with accepted quality and finite pixels. Peak coverage counts quarter-day bins within 0.75 day of the injected epoch that could satisfy the frozen timing rules. It requires at least three baseline bins, two early and two late bins, an adjacent bin and at least one earlier bin within a day. Flux, shape and position still determine whether any such bin passes.</p>
<p>Frame and peak counts divide the same trials in two different ways. All trials remain in the overall denominator. The intervals describe binomial sampling only. Shared fields and backgrounds limit independence. These injected shapes and brightnesses do not establish a population efficiency or a rate.</p>
<p><a href="injection_coverage.csv">Trial ledger</a> · <a href="injection_strata.csv">Coverage and brightness by class</a> · <a href="../protocol.html">Frozen rules</a></p>""")
    print(fields)
if __name__=='__main__':audit()
