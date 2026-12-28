"""Post-selection diagnostic of synchronized changes before the S38 gap."""
from pointing import read,np,P,json,laplace,atomic
from scipy.stats import spearmanr
import csv,io

def correlate(a,b):
    return round(float(spearmanr(a,b).statistic),4)

def compare():
    keys=['1152199','14053526']
    profiles={}
    y,x=np.mgrid[-8:9,-8:9]
    mask=(np.maximum(abs(y),abs(x))>=4)&(np.maximum(abs(y),abs(x))<=7)
    for p in sorted(P('vet').glob('38_2-4_*_dense.json')):
        k=p.stem.split('_')[2]
        m=json.loads(P(f'ledger/38/2-4/{k}.json').read_text())
        t,a,xy,meta=read(m['ra'],m['dec'],38,'2-4')
        assert meta['sha256']==json.loads(p.read_text())['sha256']
        ref=np.median(a,axis=0)
        design=np.stack([np.ones_like(ref),*np.gradient(ref),laplace(ref)],axis=-1)[mask].astype(float)
        sel=(t>=2345.125)&(t<2346.5)
        beta=(a[sel]-ref)[:,mask]@np.linalg.pinv(design).T
        profiles[k]=(t[sel],beta)
    t=profiles[keys[0]][0]
    same=[k for k,(u,b) in profiles.items() if len(t)==len(u) and np.max(abs(t-u))<.002]
    outer=np.median([profiles[k][1] for k in same if k not in keys],axis=0)
    values=[]
    for k in keys:
        v=json.loads(P(f'vet/38_2-4_{k}_0_native.json').read_text())
        assert np.allclose(v['time'],t,rtol=0,atol=.002)
        values.append(v['local']['relative'])
    out=io.StringIO()
    w=csv.writer(out)
    w.writerow(['btjd',*keys,'peer_sky','peer_grad_y','peer_grad_x','peer_laplacian'])
    w.writerows(zip(t,*values,*outer.T))
    atomic('vet/pre_gap38.csv',out.getvalue())
    results=dict(same=same,excluded=sorted(set(profiles)-set(same)),windows={})
    for name,z in [('day_before',t<2346),('peak',abs(t-2346.125)<.125),('all',t>0)]:
        a,b=np.asarray(values)[:,z]
        results['windows'][name]=[int(z.sum()),correlate(a,b),*[ [correlate(u,c) for c in outer[z].T] for u in (a,b)]]
    atomic('vet/pre_gap38.json',json.dumps(results,indent=1))
    rows=''.join(f'<tr><td>{label}<td>{n}<td>{rho}<td>{a[3]}<td>{b[3]}<td>{a[0]}<td>{b[0]}' for label,(n,rho,a,b) in results['windows'].items())
    atomic('vet/pre_gap38.html',f"""<!doctype html><meta charset=utf-8><title>Two peaks before the sector 38 gap</title>
<style>body{{max-width:55rem;margin:4rem auto;font:17px/1.55 system-ui;color:#192c3a}}td,th{{padding:.5rem;text-align:right;border-bottom:1px solid #ccd}}</style>
<h1>Two peaks before the sector 38 gap</h1>
<p>At BTJD 2346.125 the median sky looked ordinary on detector 2-4. The local light curves of
<a href="38_2-4_1152199_0.html">1152199</a> (A) and <a href="38_2-4_14053526_0.html">14053526</a> (B) nevertheless track changes in image shape elsewhere on the detector. This favors a common instrumental contribution. Neither position is a secure optical counterpart.</p>
<p>Spearman correlations compare local aperture light to the other target and to the median outer stamp fits in {len(same)-2} other cutouts. Shape uses the coefficient of the reference image Laplacian, a proxy for changes in image width. Sky uses the constant term. The fits also include both image gradients. Only pixels four to seven pixels from center in maximum coordinate distance enter these fits.</p>
<table><tr><th>Window<th>Frames<th>A vs B<th>A shape<th>B shape<th>A sky<th>B sky{rows}</table>
<p>The first interval begins at BTJD 2345.125 and ends at 2346. The peak covers 2346 to 2346.25. The full window extends through the last good sample before 2346.5. Time alignment is within 0.002 day. The comparison fields were selected for other triggers. Correlated exposures and the choice of these cases after screening preclude interpreting these numbers as independent significance tests. Blends and concurrent variability remain possible.</p>
<a href="pre_gap38.csv">Native series</a> · <a href="pre_gap38.json">Comparison IDs and correlations</a> · <a href="individual.html">All reviews</a>""")
    print(len(same),results['windows'])
if __name__=='__main__':compare()
