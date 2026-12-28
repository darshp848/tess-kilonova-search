"""Leave each host out of its detector's native local-light comparison."""
from calibration import P,atomic,json,np,read,correct,mad
from scipy.stats import spearmanr
import csv,io,sys

def analyze(s,d,lo,hi):
    rows=list(csv.DictReader(open(f'vet/{s}_{d}_cluster.csv')))
    keys=[];curves=[];ref=None
    for row in rows:
        key=row['event']
        _,_,k,j=key.split('_')
        m=json.loads(P(f'ledger/{s}/{d}/{k}.json').read_text())
        e=m['events'][int(j)]
        path=P(f'vet/{s}_{d}_{k}_dense.json')
        if not path.exists():continue
        t,a,xy,h=read(m['ra'],m['dec'],int(s),d)
        assert h['sha256']==json.loads(path.read_text())['sha256']
        y,x=np.mgrid[-8:9,-8:9]
        r=np.maximum(abs(x-e['dx']),abs(y-e['dy']))
        diff=correct(a)
        local=diff[:,r<=1].sum(axis=1)-9*np.median(diff[:,(r>=2)&(r<=3)],axis=1)
        if ref is None:ref=t[(t>=lo)&(t<hi)]
        j=np.argmin(abs(t[:,None]-ref),axis=0)
        assert np.max(abs(t[j]-ref))<.002 and len(set(j))==len(ref)
        keys.append(key)
        curves.append((local[j]-np.median(local[j]))/mad(local[j]))
    f=io.StringIO();w=csv.writer(f,lineterminator='\n')
    w.writerow(['event','peers','start','end','frames','rho','rho_diff','rho_binned'])
    z=np.array(curves)
    for key,x in zip(keys,z):
        mask=[v.rsplit('_',1)[0]!=key.rsplit('_',1)[0] for v in keys]
        common=np.median(z[mask],axis=0)
        def rho(a,b):return round(float(spearmanr(a,b).statistic),4)
        def bins(a):
            labels=np.floor(ref*4)
            return [np.median(a[labels==i]) for i in np.unique(labels)]
        w.writerow([key,sum(mask),ref[0],ref[-1],len(ref),rho(x,common),rho(np.diff(x),np.diff(common)),rho(bins(x),bins(common))])
    atomic(f'vet/{s}_{d}_native_peers.csv',f.getvalue())
    a=io.StringIO()
    w=csv.writer(a,lineterminator='\n')
    w.writerow(['btjd',*keys])
    w.writerows(zip(ref,*curves))
    atomic(f'vet/{s}_{d}_native_light.csv',a.getvalue())
if __name__=='__main__':analyze(sys.argv[1],sys.argv[2],*map(float,sys.argv[3:]))
