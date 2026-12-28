"""Local background sensitivity at both selected centers for native matches."""
from calibration import P,np,json,atomic,read,correct,mad
import math,csv,sys,io

def compare(key):
    s,d,k,j=key.split('_')
    m=json.loads(P(f'ledger/{s}/{d}/{k}.json').read_text())
    e=m['events'][int(j)]
    full=json.loads(P(f'vet/{s}_{d}_{k}_dense.json').read_text())
    hits=[q for q in full['results']['positive']['events'] if q['reason']=='pass' and abs(q['t']-e['t'])<=.75]
    if not hits:return []
    t,a,xy,h=read(m['ra'],m['dec'],int(s),d)
    assert h['sha256']==full['sha256']
    diff=correct(a)
    y,x=np.mgrid[-8:9,-8:9]
    rows=[]
    for q in [e,*hits]:
        r=np.maximum(abs(x-q['dx']),abs(y-q['dy']))
        aperture=diff[:,r<=1].sum(axis=1)
        dt=t-q['t']
        near=abs(dt)<.125
        pre=(dt>=-3)&(dt<=-.75)
        late=(dt>1)&(dt<=3)
        out=[key,'sampled' if q is e else 'native',q['t'],q['dx'],q['dy'],int(near.sum())]
        for lo,hi in [(0,0),(2,3),(3,4),(4,5)]:
            v=aperture if hi==0 else aperture-9*np.median(diff[:,(r>=lo)&(r<=hi)],axis=1)
            out.extend(round(float(l),4) for l in [np.median(v[near])-np.median(v[pre]),np.median(v[near])-np.median(v[late]),mad(v[late])])
        rows.append(out)
    return rows
def report(s,d):
    buf=io.StringIO()
    w=csv.writer(buf,lineterminator='\n')
    w.writerow(['key','center','btjd','dx','dy','frames']+[a+'_'+b for a in ['ap','ring23','ring34','ring45'] for b in ['pre_change','late_change','late_scatter']])
    for r in csv.DictReader(open(f'vet/{s}_{d}_cluster.csv')):w.writerows(compare(r['event']))
    atomic(f'vet/{s}_{d}_centers.csv',buf.getvalue())
if __name__=='__main__':report(*sys.argv[1:])
