"""Identify repeated host IDs among positive events without counting them as confirmations."""
from checkpoint import P,atomic,json
from collections import defaultdict,Counter
import csv,io
def update():
    index=defaultdict(list)
    for p in sorted(P('vet').glob('*_gap_test.csv')):
        for row in csv.DictReader(p.open()):
            s,d,k,j=row['key'].split('_')
            field=P(f'ledger/{s}/{d}/{k}.json')
            if not (field.parent/'done.json').exists():continue
            e=json.loads(field.read_text())['events'][int(j)]
            assert float(row['peak'])==e['t']
            index[k].append((int(s),row['key'],e['t'],e['t']-float(row['omitted']),row['matched'],e['dx'],e['dy'],round(e['sn'],3)))
    buf=io.StringIO()
    w=csv.writer(buf,lineterminator='\n')
    w.writerow(['host','sector','event','btjd','days_from_first_post_gap_bin','persists_after_omission','dx','dy','sn'])
    groups=Counter()
    for k,records in sorted(index.items()):
        sectors=tuple(sorted({r[0] for r in records}))
        if len(sectors)<2:continue
        groups[sectors]+=1
        for r in sorted(records):w.writerow([k,*r])
    atomic('vet/cross_sector.csv',buf.getvalue())
    print(groups)
if __name__=='__main__':update()
