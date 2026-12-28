"""Examine possible focus relaxation at the S34 post-gap peak."""
from pointing import read,np,P,json,laplace,atomic
from scipy.stats import spearmanr
import csv,io
def run():
    key='34_3-2_8222314_0'
    v=json.loads(P(f'vet/{key}_native.json').read_text())
    ts=np.array(v['time'])
    sel=(ts>=2242.25)&(ts<=2243.625)
    ts=ts[sel]
    traces=[ts,np.array(v['local']['relative'])[sel]]
    names=['btjd','local_8222314']
    y,x=np.mgrid[-8:9,-8:9]
    mask=(np.maximum(abs(y),abs(x))>=4)&(np.maximum(abs(y),abs(x))<=7)
    for k in ('8200785','8278550','8222314'):
        m=json.loads(P(f'ledger/34/3-2/{k}.json').read_text())
        t,a,xy,meta=read(m['ra'],m['dec'],34,'3-2')
        assert meta['sha256']==json.loads(P(f'vet/34_3-2_{k}_dense.json').read_text())['sha256']
        ref=np.median(a,axis=0)
        design=np.stack([np.ones_like(ref),*np.gradient(ref),laplace(ref)],axis=-1)[mask].astype(float)
        j=np.argmin(abs(t[:,None]-ts),axis=0)
        assert max(abs(t[j]-ts))<.002
        beta=(a[j]-ref)[:,mask]@np.linalg.pinv(design).T
        traces.extend(beta.T)
        names.extend([k+'_'+s for s in ['sky','gy','gx','laplacian']])
        print(k,len(ts),ts[0],np.round([spearmanr(traces[1],z).statistic for z in beta.T],3))
    buf=io.StringIO()
    w=csv.writer(buf,lineterminator='\n')
    w.writerow(names)
    w.writerows(zip(*traces))
    atomic('vet/focus34.csv',buf.getvalue())
if __name__=='__main__':run()
