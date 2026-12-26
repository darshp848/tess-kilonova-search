"""Compact evidence linked to every peak. Diagnostic only, no selection changes."""
from checkpoint import *
import numpy as np
def table(root):
    sector,det=root.parent.name,root.name
    rows=[]
    for p in sorted(root.glob('[0-9]*.json')):
        m=json.loads(p.read_text())
        prefix=f'{sector}_{det}_'
        key=prefix+p.stem
        def load(stem):
            path=P('vet/'+stem+'.json')
            return json.loads(path.read_text()) if path.exists() else {}
        dense=load(key+'_dense')
        for j,e in enumerate(m['events']):
            event=key+'_'+str(j)
            diag=load(event+'_diagnostics')
            if not diag:continue
            series=load(event+'.ztf')
            near=min([abs(r['closest_days']) for r in series.get('streams',[])],default=None)
            a=load(f"{prefix}{str(j)+'_' if j else ''}{p.stem}_morphology")
            v=load(event)
            peak=e['t']
            survive=[f"{r['t']} ({r['sn']:.1f}σ)" for r in dense.get('results',{}).get('positive',{}).get('events',[]) if r['reason']=='pass' and abs(r['t']-peak)<=.75]
            y,x=np.mgrid[-8:9,-8:9]
            radius=np.maximum(abs(x-e['dx']),abs(y-e['dy']))
            before,rise,fall,late=m['evidence'][j]['stamps']
            diff=np.mean([s for s in (rise,fall) if s is not None],axis=0)-before
            flux=diff[radius<=1].sum()
            residual=flux-9*np.median(diff[(radius>=2)&(radius<=3)])
            def link(file,label):
                return f'<a href="{file}">{label}</a>' if P('vet/'+file).exists() else ''
            links=[link(event+'.json','Archives'),link(key+'_dense.json','Dense'),link(event+'_pointing.json','Shift'),link(key+'_neighbors.json','Stars'),link(f"{prefix}{str(j)+'_' if j else ''}{p.stem}_morphology.json",'Fit'),link(event+'.ztf.json','ZTF')]
            cols=[link(event+'.html',p.stem),str(peak),str(diag['nearby_threshold_fields']),f'{flux:.1f}',f'{residual:.1f}',(', '.join(survive) or 'Fails') if dense else 'Pending',f"{a['rho']:.2f}" if a else '—',f"{v['uncorrected_absolute_mag']:.1f}" if v else '—',f'{near:.2f}' if near else '—',' · '.join(filter(bool,links))]
            print(' '.join(cols[1:-1]),p.stem)
            rows.append('<tr>'+''.join(f'<td>{c}</td>' for c in cols)+'</tr>')
    atomic(f'vet/{sector}_{det}_evidence.html',f"""<!doctype html><meta charset=utf-8><title>Peak evidence · {sector} {det}</title>
<style>body{{font:16px/1.5 system-ui;color:#18384a;margin:4%;max-width:1200px}}td,th{{text-align:left;border-bottom:1px solid #bcd;padding:.55em}}a{{color:#00645f}}table{{border-collapse:collapse}}p{{max-width:80ch}}</style>
<h1>Peak evidence · Sector {sector} · Detector {det}</h1>
<table><tr><th>GLADE+</th><th>BTJD</th><th>Fields</th><th>Flux</th><th>Local</th><th>Full cadence</th><th>ρ</th><th>M</th><th>ZTF Δd</th><th>Data</th></tr>{''.join(rows)}</table>
<p>Fields counts positions with any six-sigma maximum within half a day, including controls. Flux is the 3×3 aperture sum in the average of available rising and falling difference stamps relative to the pre-event stamp, in e⁻/s. Local subtracts the median per pixel of the surrounding 7×7 square excluding the aperture. Both are diagnostic averages and can differ from the peak bin. This check may remove part of a real source.</p>
<p>Full cadence lists passing peaks within 0.75 day. Spearman ρ compares the brightest and faintest residual pixels within the central 7×7 outside four days of peak. M assumes the host distance and no extinction. ZTF Δd gives the closest time difference in days within 32 arcsec. Dashes indicate missing or inapplicable data. Follow the galaxy number for images and the query records for coverage.</p>""")
if __name__=='__main__':table(P(sys.argv[1]))
