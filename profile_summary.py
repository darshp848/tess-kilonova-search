"""Summarize the available selected sector 36 compact-component tests."""
from checkpoint import atomic,json,P
import numpy as np
def report():
    out=[]
    for f in sorted(P('vet').glob('36_*_profile_time.csv')):
        key=f.name.split('_profile')[0]
        host=key.split('_')[2]
        if host not in {"1277466","2249661","7132798","1150863","1158852","11174680","1169248","6695409","6977107"}:continue
        info=json.loads(P('vet/'+key+'_compact.json').read_text())
        if max((g['fraction'] for g in info['fits'] if g['flux']>0),default=0)<.15:continue
        grid=json.loads(P('vet/'+key+'_profiles.json').read_text())['fits'][1]['shifted']
        best=max(grid,key=lambda g:g['fraction'] if g['flux']>0 else -1)
        fixed=P('vet/'+key+'_profile_fixed.csv') if best['dx'] or best['dy'] else f
        def stats(file):
            t,_,sky,v=np.loadtxt(file,delimiter=',',skiprows=1).T
            peak=abs(t-info['btjd'])<.125
            other=(abs(t-info['btjd'])>3)&(sky>=.8*np.median(sky[peak]))
            assert peak.any() and other.any()
            return f'<td><a href="{file.name}">{np.median(v[peak]):.1f}</a></td><td>{np.median(v[other]):.1f}</td><td>{max(v[other]):.1f}</td>'
        out.append(f'<tr><td><a href="{key}_profiles.json">{host}</a></td><td>{info["btjd"]}</td><td>{best["dx"]}, {best["dy"]}</td>{stats(f)}{stats(fixed)}</tr>')
    page=P('vet/sky_profiles.html')
    atomic(page,page.read_text().split('<h2>Additional comparisons')[0]+'''<h2>Additional comparisons at fixed and shifted positions</h2>
<p>At 67 completed detectors, nine tested sector 36 events had both a matching full-cadence pass and a positive centered component explaining at least 15% of the plane-fit residual power. This is a follow-up subset chosen after inspection. The 15% criterion has no effect on survey selection.</p>
<p>For all nine, the maximum amplitude during other bright-sky intervals exceeds the peak-bin median at the best grid point. This also holds when fixing the position to the survey aperture. Maxima depend on sample size and these checks cannot establish the cause of any one event. The fixed-position median for 2249661 becomes negative under the quadratic fit, illustrating the sensitivity to background modeling.</p>
<table style="font-size:.85em"><thead><tr><th>Source</th><th>BTJD</th><th>Shift x,y</th><th colspan="3">Best grid point</th><th colspan="3">Search position</th></tr><tr><th></th><th></th><th>pixels</th><th>Peak</th><th>Other median</th><th>Other max</th><th>Peak</th><th>Other median</th><th>Other max</th></tr></thead><tbody>'''+''.join(out)+'''</tbody></table>
<p>Peak columns link to paired measurements. Values are in electrons per second. The strongest grid point can fall on a different source. Grid offsets are relative to the selected aperture.</p>''')
if __name__=='__main__':report()
