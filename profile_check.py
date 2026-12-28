"""Post-selection sensitivity of the compact fit to background curvature and width."""
from calibration import read,correct,np,json,P,atomic
import sys

def profile(key):
    if key=='sn':
        m=json.loads(P('sn.json').read_text())
        t,a,xy,h=read(64.525621,-63.615744,1)
        assert h['sha256']==m['sha256']
        pre=t<t.min()+4
        peak=t>t.max()-4
        dx,dy=0,0
    else:
        s,d,k,j=key.split('_')
        m=json.loads(P(f'ledger/{s}/{d}/{k}.json').read_text())
        e=m['events'][int(j)]
        if not P(f"vet/{key}_compact.json").exists():raise FileNotFoundError("Missing cached diagnostic for "+key)
        t,a,xy,h=read(m['ra'],m['dec'],int(s),d)
        old=json.loads(P(f'vet/{key}_compact.json').read_text())
        assert h['sha256']==old['dense_sha']
        pre=(t-e['t']>=-3)&(t-e['t']<=-.75)
        peak=abs(t-e['t'])<.125
        dx,dy=e['dx'],e['dy']
    diff=correct(a)
    image=np.median(diff[peak],axis=0)-np.median(diff[pre],axis=0)
    ref=np.median(a,axis=0)
    gy,gx=np.gradient(ref)
    y,x=np.mgrid[-8:9,-8:9]
    u,v=x-dx,y-dy
    mask=np.maximum(abs(u),abs(v))<=4
    z=image[mask]
    fits=[]
    for degree in (1,2):
        cols=[np.ones_like(u),u,v,ref,gy,gx]
        if degree==2:cols.extend([u*u,u*v,v*v])
        b=np.stack(cols,axis=-1)[mask]
        def residual(vec):return vec-b@np.linalg.lstsq(b,vec,rcond=1.e-8)[0]
        r=residual(z)
        def fit(width,i=0,j=0):
            g=np.exp(-.5*((u-i)**2+(v-j)**2)/width**2)
            a1=residual(g[mask]/g.sum())
            flux=float((a1@r)/(a1@a1))
            return dict(width=width,dx=i,dy=j,flux=round(flux,3),fraction=round(float(1-np.sum((r-flux*a1)**2)/max(r@r,1.e-15)),4))
        fixed=[fit(w) for w in (.65,.85,1.05,1.4,1.8,2.2,2.6)]
        if degree==1 and key!='sn':assert fixed[:3]==[dict(dx=0,dy=0,**row) for row in old['fits']]
        shifted=[fit(.85,i,j) for i in range(-3,4) for j in range(-3,4)]
        best=max(shifted,key=lambda g:g['fraction'] if g['flux']>0 else -1)
        fits.append(dict(degree=degree,residual_power=float(r@r),fixed=fixed,shifted=shifted))
        print(key,degree,round(r@r),[(f['width'],round(f['flux']),f['fraction']) for f in fixed],best,flush=True)
    atomic('vet/'+key+'_profiles.json',json.dumps(dict(sha=h['sha256'],n_pre=int(pre.sum()),n_peak=int(peak.sum()),dx=dx,dy=dy,fits=fits),indent=1))
if __name__=='__main__':
    for key in sys.argv[1:]:profile(key)
