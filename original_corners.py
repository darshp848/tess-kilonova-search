"""Do native replay passes near the original 121 persist under each corner substitution?"""
from checkpoint import P,atomic,json
from collections import Counter
import csv,io,math
def audit():
    f=io.StringIO()
    w=csv.writer(f,lineterminator='\n')
    w.writerow(['event','outcome','original','upper_right','upper_left','lower_right','lower_left','matches_in_variations','source'])
    counts=Counter()
    for row in csv.DictReader(P('vet/original121.csv').open()):
        key=row['event']
        s,d,k,j=key.split('_')
        e=json.loads(P(f'ledger/{s}/{d}/{k}.json').read_text())['events'][int(j)]
        path=key.rsplit('_',1)[0]+'_corners.json'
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
    assert sum(counts.values())==121
    atomic('vet/original_corners.csv',f.getvalue())
    print(counts)
if __name__=='__main__':audit()
