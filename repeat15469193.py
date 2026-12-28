"""Compare the compact residual at two recorded high sky intervals in detector 38 1-2."""
from calibration import read,correct,np,json,P,atomic
from scipy.stats import spearmanr
from dense_geometry import geometry
from archive import sha
from astropy.coordinates import SkyCoord
def inspect(separate=False):
    key='38_1-2_15469193'
    m=json.loads(P('ledger/38/1-2/15469193.json').read_text())
    t,a,xy,h=read(m['ra'],m['dec'],38,'1-2')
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
    for epoch in [2335.125,2348.125]:
        sel=abs(t-epoch)<.125
        if separate:base=np.median(z[(t>=epoch+4)&(t<epoch+7)],axis=0)
        image=(np.median(z[sel],axis=0)-base)[mask]
        r=image-b@np.linalg.lstsq(b,image,rcond=1.e-8)[0]
        maps.append(r)
        peak=int(np.argmax(r))
        results.append(dict(btjd=epoch,n=int(sel.sum()),peak=[int(u[mask][peak]),int(v[mask][peak])],amplitude=r[peak],residual=r.reshape(9,9).round(4).tolist()))
    cor=[float(np.corrcoef([q[sel] for q in maps])[0,1]) for sel in [mask[mask],np.maximum(abs(u[mask]),abs(v[mask]))<=1,np.maximum(abs(u[mask]),abs(v[mask]))>1]]
    q=np.loadtxt(f'vet/{key}_0_profile_fixed.csv',delimiter=',',skiprows=1)
    pairs=[]
    for row in q[(q[:,0]>=2335)&(q[:,0]<2338)]:
        p=q[np.argmin(abs(q[:,0]-row[0]-13))]
        if abs(p[0]-row[0]-13)<.002:pairs.append([*row[[0,2,3]],*p[[0,2,3]]])
    rho=spearmanr(np.array(pairs)[:,2],np.array(pairs)[:,5]).statistic
    cat=json.loads(P(f'vet/{key}_0.json').read_text())['checks']['Gaia']
    raw=P('cache/vet-'+sha(cat['url'].encode())).read_bytes()
    assert sha(raw)==cat['sha']
    rows=[l.split('\t') for l in raw.decode().splitlines() if l.strip() and not l.startswith('#')][3:]
    assert len(rows)==cat['count']
    w=geometry(key)
    origin=np.rint(w.all_world2pix([[m['ra'],m['dec']]],0)[0])
    pt=SkyCoord(*w.all_pix2world([origin+[e['dx'],e['dy']]],0)[0],unit='deg')
    near=sorted([(pt.separation(SkyCoord(float(row[2]),float(row[3]),unit='deg')).arcsec,row[1],row[4]) for row in rows])
    out=dict(sha=h['sha256'],gaia=cat['sha'],maps=results,correlations=cor,paired_times_sky_amplitudes=pairs,rho=rho,nearest_gaia=near[:5])
    out['baseline']='separate late intervals' if separate else 'common pre-trigger interval'
    atomic('vet/15469193_late.json' if separate else 'vet/15469193.json',json.dumps(out,indent=1,allow_nan=False))
    print([(q['n'],q['peak'],q['amplitude']) for q in results],cor,len(pairs),rho,near[:3])
if __name__=='__main__':
    inspect()
    inspect(True)

def page():
    m=json.loads(P('vet/15469193_late.json').read_text())
    lines=[]
    for col,color in [(2,'#155f75'),(5,'#bf4d2f')]:
        points=' '.join(f'{55+210*(r[0]-2335):.1f},{222-2.2*r[col]:.1f}' for r in m['paired_times_sky_amplitudes'])
        lines.append(f'<polyline stroke="{color}" stroke-width="2.6" fill="none" points="{points}"/>')
    atomic('vet/15469193.html',f"""<!doctype html><meta charset=utf-8><title>Repeated compact excess near 15469193</title>
<style>body{{margin:4rem auto;max-width:48rem;font:17px/1.5 system-ui;color:#18384a}}a{{color:#00645f}}svg{{width:100%;font-size:14px}}</style>
<h1>A compact excess repeats near 15469193</h1>
<p>The sector 38 trigger at BTJD 2348.125 survives full-cadence selection and omission of the first post-gap bin. A compact Gaussian at the sampled aperture accounts for 72% of residual power at the narrowest trial width. A similar pattern is already present at the beginning of the usable record, about 13 days earlier.</p>
<h2>Fitted amplitude at the same pixel</h2>
<p><b style="color:#155f75">From BTJD 2335</b> · <b style="color:#bf4d2f">From BTJD 2348</b></p>
<svg viewBox="0 0 738 286" role="img" aria-label="Both amplitudes reach about 80 and decline together over three days.">
<path d="M55 24V222H685M55 134H685M55 46H685" fill="none" stroke="#bbcbd0"/>
<text x="22" y="51">80</text><text x="22" y="139">40</text><text x="30" y="227">0</text>
{''.join(lines)}<text x="52" y="244">0</text><text x="262" y="244">1</text><text x="472" y="244">2</text><text x="682" y="244">3</text><text x="295" y="273">Days from start</text></svg>
<p>The fixed-width fit uses a width of 0.85 pixel. Rank correlation is 0.93 for 36 pairs of exposures separated by 13 days within 0.002 day. The first interval lacks a measured rise. The comparison was selected after screening and cannot establish a period.</p>
<p>Both six-hour stamps contain 36 native exposures. Using separate baselines four to seven days later, the central nine residual pixels have a correlation of 0.995 and the remaining 72 pixels correlate at 0.88. Using a common baseline before the second peak gives 0.96 and −0.38 respectively. The central resemblance persists, while the surroundings depend on baseline choice.</p>
<p>The later fitted light follows sky with rank correlation 0.91 over three days. Gaia lists a G 20.07 source 8.7 arcseconds from the aperture center and a G 15.15 source 22.2 arcseconds away. These separations do not identify a counterpart. Repeated illumination or blended variability is favored. A separate contribution remains uncertain.</p>
<a href="38_1-2_15469193_0.html">Trigger</a> · <a href="38_1-2_15469193_0.json">Catalogs</a> · <a href="38_1-2_15469193_0_profile_fixed.csv">Fitted series</a> · <a href="15469193.json">Common baseline</a> · <a href="15469193_late.json">Separate baselines</a>""")
if __name__=='__main__':page()
