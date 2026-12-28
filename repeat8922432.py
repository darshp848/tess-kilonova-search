"""Compare the compact residual at two recorded high sky intervals in detector 36 4-1."""
from calibration import read,correct,np,json,P,atomic
from scipy.stats import spearmanr
from dense_geometry import geometry
from archive import sha
from astropy.coordinates import SkyCoord
def inspect(separate=False):
    key='36_4-1_8922432'
    m=json.loads(P('ledger/36/4-1/8922432.json').read_text())
    t,a,xy,h=read(m['ra'],m['dec'],36,'4-1')
    assert h['sha256']==json.loads(P(f'vet/{key}_dense.json').read_text())['sha256']
    z=correct(a).astype(float)
    e=m['events'][0]
    y,x=np.mgrid[-8:9,-8:9]
    u=x-e['dx']
    v=y-e['dy']
    ref=np.median(a,axis=0)
    gy,gx=np.gradient(ref)
    mask=np.maximum(abs(u),abs(v))<=4
    b=np.stack([np.ones_like(u),u,v,ref,gy,gx,u*u,u*v,v*v],axis=-1)[mask]
    base=np.median(z[(t>=e['t']-3)&(t<=e['t']-.75)],axis=0)
    maps=[]
    results=[]
    for epoch in [2281.125,2293.875]:
        sel=abs(t-epoch)<.125
        if separate:base=np.median(z[(t>=epoch+4)&(t<epoch+7)],axis=0)
        image=(np.median(z[sel],axis=0)-base)[mask]
        r=image-b@np.linalg.lstsq(b,image,rcond=1.e-8)[0]
        maps.append(r)
        peak=int(np.argmax(r))
        results.append(dict(btjd=epoch,n=int(sel.sum()),peak=[int(u[mask][peak]),int(v[mask][peak])],amplitude=r[peak],residual=r.reshape(9,9).round(4).tolist()))
    cor=[float(np.corrcoef([q[sel] for q in maps])[0,1]) for sel in [mask[mask],np.maximum(abs(u[mask]),abs(v[mask]))<=1,np.maximum(abs(u[mask]),abs(v[mask]))>1]]
    return dict(maps=results,correlations=cor)
if __name__=='__main__':
    out={k:inspect(flag) for k,flag in [('common',False),('separate',True)]}
    atomic('vet/8922432.json',json.dumps(out,indent=1))
    for name,d in out.items():print(name,d['correlations'],[(v['n'],v['peak'],v['amplitude']) for v in d['maps']])

def panel(row):
    a=np.array(row['residual'])
    lim=10.
    svg=''
    for (y,x),v in np.ndenumerate(a):
        mix=min(1,abs(v)/lim)
        base=np.array([178,55,20] if v>0 else [22,91,164])
        color='#%02x%02x%02x'%tuple(np.rint(250*(1-mix)+mix*base).astype(int))
        svg+=f'<rect x="{x*20}" y="{(8-y)*20}" width="20" height="20" fill="{color}"><title>{v:.2f} e⁻/s</title></rect>'
    return f'<figure><svg viewBox="0 0 180 180" width="100%">{svg}<rect x="60" y="60" width="60" height="60" fill="none" stroke="#242832"/></svg><figcaption>BTJD {row["btjd"]} · {row["n"]} frames</figcaption></figure>'
if __name__=='__main__':
    panels=''.join(map(panel,out['separate']['maps']))
    atomic('vet/8922432.html',f"""<!doctype html><meta charset="utf-8"><title>Repeated structure near 8922432</title>
<style>body{{max-width:48rem;margin:3rem auto;padding:1rem;font:17px/1.55 system-ui;color:#173045}}section{{display:flex;gap:1rem}}figure{{flex:1;margin:0;text-align:center}}</style>
<h1>Repeated structure near 8922432</h1>
<p>The sampled peak at BTJD 2293.875 exceeds 100σ relative to the survey noise estimate. A similar pattern appears 12.75 days earlier, also under bright sky. The same pixel is brightest in both residual maps, two columns right and two rows below the aperture center.</p>
<section>{panels}</section>
<p>Red marks positive residuals and blue negative, saturating at ±10 e⁻/s. The outline shows the sampled aperture. Both images use a separate reference from four to seven days after each interval. The fit removes a quadratic background, the reference image and its gradients over nine by nine pixels.</p>
<p>The full maps correlate at 0.986 and the pixels outside the aperture at 0.987. The central pixels agree less closely at 0.805. Using the same reference before the second peak gives 0.912 for the full images. The earlier interval was selected after looking for high sky and strong fixed amplitudes. These correlations are descriptive. The repetition across the stamp favors a shared artifact, though a faint superposed source remains possible.</p>
<a href="8922432.json">Residuals</a> · <a href="36_4-1_8922432_0_profile_fixed.csv">Sky and fitted light</a> · <a href="36_4-1_8922432_0.html">Trigger</a> · <a href="individual.html#36_4-1_8922432_0">Assessment</a>""")
