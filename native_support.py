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
if __name__=='__main__':report()
