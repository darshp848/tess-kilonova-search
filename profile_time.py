"""Compare fitted compact amplitudes with simultaneous sky and other high-sky intervals."""
from calibration import read,correct,np,json,P,atomic
import csv,io,sys
from scipy.stats import spearmanr
def check(key,fixed=False):
    s,d,k,j=key.split('_')
    m=json.loads(P(f'ledger/{s}/{d}/{k}.json').read_text())
    fit=json.loads(P('vet/'+key+'_profiles.json').read_text())
    e=m['events'][int(j)]
    t,a,xy,h=read(m['ra'],m['dec'],int(s),d)
    assert h['sha256']==fit['sha']
    pre=(t-e['t']>=-3)&(t-e['t']<=-.75)
    diff=correct(a)
    ref=np.median(a,axis=0)
    gy,gx=np.gradient(ref)
    y,x=np.mgrid[-8:9,-8:9]
    u,v=x-e['dx'],y-e['dy']
    mask=np.maximum(abs(u),abs(v))<=4
    b=np.stack([np.ones_like(u),u,v,ref,gy,gx,u*u,u*v,v*v],axis=-1)[mask]
    profiles=fit['fits'][1]['shifted']
    best=max(profiles,key=lambda f:f['fraction'] if f['flux']>0 else -1)
    if fixed:best=next(row for row in profiles if row["dx"]==row["dy"]==0)
    g=np.exp(-.5*((u-best['dx'])**2+(v-best['dy'])**2)/.85**2)
    gauss=g[mask]/g.sum()
    r=gauss-b@np.linalg.lstsq(b,gauss,rcond=1.e-8)[0]
    amplitude=diff[:,mask]@r/(r@r)
    amplitude-=np.median(amplitude[pre])
    frames=list(csv.DictReader(open(f'ledger/{s}/{d}/frames.csv')))
    rows=[]
    for frame in frames:
        if int(frame['q']):continue
        z=float(frame['t'])
        idx=np.argmin(abs(t-z))
        if abs(t[idx]-z)>.0034:continue
        rows.append([t[idx],z,float(frame['sky']),amplitude[idx]])
    buf=io.StringIO()
    w=csv.writer(buf,lineterminator='\n')
    w.writerow(['native_btjd','frame_btjd','sky','compact_amplitude'])
    w.writerows(rows)
    atomic('vet/'+key+('_profile_fixed.csv' if fixed else '_profile_time.csv'),buf.getvalue())
    ts,_,sky,flux=np.array(rows).T
    near=abs(ts-e['t'])<.125
    after=(ts>=e['t']-.125)&(ts<e['t']+3)
    other=abs(ts-e['t'])>3
    high=other&(sky>=np.median(sky[near])*.8)
    print(key,len(ts),near.sum(),best['dx'],best['dy'],np.round([np.median(sky[near]),np.median(flux[near]),spearmanr(sky[after],flux[after]).statistic,spearmanr(sky[other],flux[other]).statistic],3),high.sum(),np.round([np.median(flux[high]),np.max(flux[high]),np.max(sky[high])],2) if high.any() else '-',np.round([np.median(v) if (v:=amplitude[(t-e['t']>=lo)&(t-e['t']<lo+.25)]).size else np.nan for lo in np.arange(-.125,1.9,.25)],1))
if __name__=='__main__':
    for k in sys.argv[1:]:
        if k!='--fixed':check(k,'--fixed' in sys.argv)
