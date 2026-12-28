"""Report supplemental recurrence measurements separately from survey visits."""
from checkpoint import P,json,atomic
from collections import Counter
import numpy as np,io,csv
def refresh():
    buf=io.StringIO()
    w=csv.writer(buf,lineterminator='\n')
    w.writerow(['event','repeat_sector','state','peak_btjd','median_subtracted_peak','scatter','centered_peak_over_scatter','bins_within_quarter_day','peak_at_end_or_start','stamp_peak_x','stamp_peak_y','central_sum','central_local','evidence'])
    counts=Counter()
    for p in sorted(P('vet').glob('*_diagnostics.json')):
        key=p.stem.removesuffix('_diagnostics')
        s,d,k,j=key.split('_')
        for q in sorted(set(json.loads(p.read_text())['repeats'])-{int(s)}):
            file=P(f'vet/recurrence/{k}_{q}.json')
            m=json.loads(file.read_text()) if file.exists() else {}
            state=m.get('state','measured' if 'peak' in m else 'pending')
            counts[state]+=1
            info=['']*10
            if 'peak' in m:
                t=np.array(m['bins'])
                z=np.array(m['stamp'])
                y,x=np.unravel_index(z.argmax(),z.shape)
                r=np.maximum(*np.abs(np.indices(z.shape)-4))
                flux=z[r<=1].sum()
                loc=flux-9*np.median(z[(r>=2)&(r<=3)])
                peak=m['peak']-np.median(m['flux'])
                info=[m['epoch'],round(peak,3),round(m['mad'],3),round(peak/m['mad'],2) if m['mad']>0 else '',int((abs(t-m['epoch'])<=.25).sum()),m['epoch'] in [t[0],t[-1]],x-4,y-4,round(flux,3),round(loc,3)]
            w.writerow([key,q,state,*info,str(file.relative_to('vet')) if m else ''])
    atomic('vet/repeat_summary.csv',buf.getvalue())
    print(counts)
if __name__=='__main__':refresh()
