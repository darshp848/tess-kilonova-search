"""Re-score native images holding one outer 5x5 corner at its median plus common sky."""
from calibration import read,score,np,json,P,atomic
from detect import passed
import sys
def check(key):
    s,d,k=key.split('_')
    m=json.loads(P(f'ledger/{s}/{d}/{k}.json').read_text())
    t,a,_,h=read(m['ra'],m['dec'],int(s),d)
    saved=json.loads(P(f'vet/{key}_dense.json').read_text())
    assert h['sha256']==saved['sha256']
    ref=np.median(a,axis=0)
    yy,xx=np.mgrid[-8:9,-8:9]
    edge=(np.maximum(abs(xx),abs(yy))>=4)&(np.minimum(abs(xx),abs(yy))<=3)
    sky=np.median((a-ref)[:,edge],axis=1)
    results=[]
    for tag in ['original','upper_right','upper_left','lower_right','lower_left']:
        b=a.copy()
        if tag!='original':
            y=slice(0,5) if tag.startswith('upper') else slice(-5,None)
            x=slice(-5,None) if tag.endswith('right') else slice(0,5)
            b[:,y,x]=ref[None,y,x]+sky[:,None,None]
            assert np.array_equal(b[:,6:11,6:11],a[:,6:11,6:11])
        r,_,u,z=score(t,b)
        if tag=='original':
            assert json.loads(json.dumps(r))==saved['results'] and z.tolist()==saved['apertures']
        delta=[]
        for e in m['events']:
            j=(e['dy']+1)*3+e['dx']+1
            w=u-e['t']
            delta.append(float(z[w==0,j][0]-np.median(z[(w>=-3)&(w<=-.75),j])))
        print(tag,[(x['t'],round(x['sn'],2)) for x in passed(r)],np.round(delta,2))
        results.append(dict(region=tag,positive=passed(r),peak_minus_pre=delta))
    atomic(f'vet/{key}_corners.json',json.dumps(dict(sha=h['sha256'],runs=results),indent=1))
if __name__=='__main__':
    for key in sys.argv[1:]:check(key)
