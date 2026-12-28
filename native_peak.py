"""Inspect native-cadence behavior of selected peaks, including short flares."""
from calibration import read,correct,mad,P,np,json,atomic
import sys
def trace(key):
    s,d,k,j=key.split('_')
    m=json.loads(P(f'ledger/{s}/{d}/{k}.json').read_text())
    f=P(f"cache/{s}_{m['ra']}_{m['dec']}_21.zip")
    from pixel_cache import location
    assert f.is_file() or location(m['ra'],m['dec'],int(s)).exists()
    t,a,xy,meta=read(m['ra'],m['dec'],int(s),d)
    assert meta['sha256']==json.loads(P(f'vet/{s}_{d}_{k}_dense.json').read_text())['sha256']
    e=m['events'][int(j)]
    dt=t-e['t']
    y,x=np.mgrid[-8:9,-8:9]
    r=np.maximum(abs(x-e['dx']),abs(y-e['dy']))
    diff=correct(a)
    flux=diff[:,r<=1].sum(axis=1)
    local=flux-9*np.median(diff[:,(r>=2)&(r<=3)],axis=1)
    near=abs(dt)<.125
    late=(dt>1)&(dt<=3)
    idx=abs(dt)<=1
    out=dict(sha=meta['sha256'],btjd=e['t'],time=t[idx].tolist())
    for name,v in [('aperture',flux),('local',local)]:
        base=float(np.median(v[late]))
        scale=float(mad(v[late]))
        half=(v-base)>.5*np.max(v[near]-base)
        out[name]=dict(late=base,scatter=scale,relative=(v[idx]-base).tolist(),peak=float(np.max(v[near])-base),half_count=int((half&near).sum()),n=int(near.sum()),quartiles=[float(np.median(v[(dt>=i)&(dt<i+.25)])-base) if ((dt>=i)&(dt<i+.25)).any() else None for i in np.arange(-.875,.876,.25)])
    atomic('vet/'+key+'_native.json',json.dumps(out))
    z=out['local']
    print(key,round(z['scatter'],2),round(z['peak'],2),z['half_count'],z['n'],np.round(np.asarray(z['quartiles'],dtype=float),1))
if __name__=='__main__':
    for k in sys.argv[1:]:trace(k)
