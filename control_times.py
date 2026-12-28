"""Reconcile passes across all detector modes at their physical observation times."""
from checkpoint import P,json,atomic
from collections import Counter,defaultdict
import io,csv
def report():
    modes=['positive','negative','reverse','displaced']
    counts=defaultdict(Counter)
    totals=Counter()
    by_sector=defaultdict(Counter)
    for p in sorted(P('ledger').glob('*/*/done.json')):
        expected=json.loads(p.read_text())
        s=int(p.parent.parent.name)
        checks=Counter()
        for e in csv.DictReader((p.parent/'events.csv').open()):
            if e['reason']!='pass':continue
            mode=e['mode']
            t=float(e['t'])*(-1 if mode=='reverse' else 1)
            assert mode in modes and t>0
            checks[mode]+=1
            counts[s,t][mode]+=1
            by_sector[s][mode]+=1
        for mode in modes:assert checks[mode]==expected[mode]
        totals.update(checks)
    buf=io.StringIO()
    w=csv.writer(buf,lineterminator='\n')
    w.writerow(['sector','btjd']+modes)
    for (s,t),v in sorted(counts.items()):
        w.writerow([s,t]+[v[m] for m in modes])
    atomic('vet/control_times.csv',buf.getvalue())
    print(totals)
    for s in sorted(by_sector):
        t=max([t for ss,t in counts if ss==s],key=lambda t:counts[s,t]['positive'])
        print(s,t,[counts[s,t][m] for m in modes],[by_sector[s][m] for m in modes])
if __name__=='__main__':report()
