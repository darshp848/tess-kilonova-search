"""Predict local photometry in a held-out window from the other stamps' shifts."""
from pointing import read,np,P,json,laplace,atomic,correct,mad
from scipy.stats import spearmanr
def series(k):
    m=json.loads(P(f'ledger/34/3-2/{k}.json').read_text())
    t,a,xy,meta=read(m['ra'],m['dec'],34,'3-2')
    assert meta['sha256']==json.loads(P(f'vet/34_3-2_{k}_dense.json').read_text())['sha256']
    y,x=np.mgrid[-8:9,-8:9]
    if k=='8222314':
        e=m['events'][0]
        r=np.maximum(abs(x-e['dx']),abs(y-e['dy']))
        diff=correct(a)
        return t,diff[:,r<=1].sum(axis=1)-9*np.median(diff[:,(r>=2)&(r<=3)],axis=1)
    mask=(np.maximum(abs(y),abs(x))>=4)&(np.maximum(abs(y),abs(x))<=7)
    ref=np.median(a,axis=0)
    design=np.stack([np.ones_like(ref),*np.gradient(ref),laplace(ref)],axis=-1)[mask].astype(float)
    return t,(a-ref)[:,mask]@np.linalg.pinv(design).T
def fit():
    t,f=series('8222314')
    train=abs(t-2242.625)>3
    pre=(t>=2239.625)&(t<=2241.875)
    near=abs(t-2242.625)<.125
    post=(t>=2242.25)&(t<2243.625)
    def contrast(x):
        return float(np.median(x[near])-np.median(x[pre]))
    out=dict(raw=contrast(f),train=int(train.sum()),near=int(near.sum()))
    for k in ['8200785','8278550']:
        u,b=series(k)
        np.testing.assert_allclose(t,u,atol=.002,rtol=0)
        for mode,vals in [('gradients',b[:,1:3]),('full',b)]:
            z=np.column_stack([np.ones(len(t)),vals])
            coef=np.linalg.lstsq(z[train],f[train],rcond=None)[0]
            pred=z@coef
            resid=f-pred
            out[k+'_'+mode]=dict(prediction=contrast(pred),residual=contrast(resid),scatter=float(mad(resid[train])),rho=float(spearmanr(pred[post],f[post]).statistic),extrapolated=int(((vals[near]<vals[train].min(0))|(vals[near]>vals[train].max(0))).any(1).sum()))
    print(out)
    atomic('vet/motion34.json',json.dumps(out,indent=1))
if __name__=='__main__':fit()
