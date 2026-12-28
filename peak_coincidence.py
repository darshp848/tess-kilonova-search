"""Tabulate detector-level control coincidences at each positive epoch."""
from checkpoint import P,json,atomic
from collections import defaultdict,Counter
import csv,io

def refresh():
    out=io.StringIO()
    writer=csv.writer(out,lineterminator='\n')
    writer.writerow(['sector','det','btjd','searched','positive','negative','reverse','displaced','also_negative','also_displaced','same_host_both_controls','positive_left','positive_right','negative_left','negative_right','first_post_gap','samples_if_first','retained'])
    for p in sorted(P('ledger').glob('*/*/done.json')):
        r=json.loads(p.read_text())
        if not r['positive']:continue
        d=p.parent
        s,det=d.parent.name,d.name
        gap=defaultdict(list)
        for row in csv.DictReader(open(f'vet/{s}_{det}_gap_test.csv')):
            gap[float(row['peak'])].append(row)
        bins=defaultdict(lambda:defaultdict(list))
        counts=Counter()
        for row in csv.DictReader((d/'events.csv').open()):
            if row['reason']!='pass':continue
            mode=row['mode']
            counts[mode]+=1
            bins[abs(float(row['t']))][mode].append(row)
        for mode in ('positive','negative','reverse','displaced'):assert counts[mode]==r[mode]
        for t,groups in sorted(bins.items()):
            pos=groups['positive']
            if not pos:continue
            assert len(gap[t])==len(pos)
            a,b,c=[{z['id'] for z in groups[m]} for m in ('positive','negative','displaced')]
            first=gap[t][0]['at_omitted']=='True'
            writer.writerow([s,det,t,r['searched'],len(pos),len(groups['negative']),len(groups['reverse']),len(groups['displaced']),len(a&b),len(a&c),len(a&b&c),*[sum(int(z['dx'])==x for z in groups[mode]) for mode in ('positive','negative') for x in (-1,1)],first,gap[t][0]['samples_in_bin'] if first else '',sum(z['matched']=='True' for z in gap[t])])
    atomic('vet/peak_coincidence.csv',out.getvalue())
if __name__=='__main__':refresh()
