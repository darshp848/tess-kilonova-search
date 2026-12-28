"""Inspect same-stream unflagged photometry around TESS peak dates, no network access."""
from checkpoint import P,atomic,json
from collections import defaultdict
from statistics import median
import io,csv,math
def refresh():
    buf=io.StringIO()
    w=csv.writer(buf,lineterminator='\n')
    w.writerow(['event','oid','band','dt_days','distance_arcsec','mag','magerr','baseline_count','baseline_median','brightening_mag','scatter','contrast_over_noise'])
    for p in sorted(P('vet').glob('*_*.position.csv')):
        key=p.name.removesuffix('.position.csv')
        s,d,k,j=key.split('_')
        peak=json.loads(P(f'ledger/{s}/{d}/{k}.json').read_text())['events'][int(j)]['t']+56999.5
        groups=defaultdict(list)
        for r in csv.DictReader(p.open()):
            if r['catflags']!='0' or float(r['separation_arcsec'])>=15:continue
            t=float(r['mjd'])-peak
            mag,err=float(r['mag']),float(r['magerr'])
            if err>0 and all(map(math.isfinite,[t,mag,err])):
                groups[r['oid'],r['filtercode']].append((t,mag,err,float(r['separation_arcsec'])))
        for (oid,band),data in groups.items():
            ref=[m for u,m,e,dist in data if abs(u)>=3]
            for t,mag,err,sep in sorted(data):
                if abs(t)>1:continue
                stats=['']*4
                if ref:
                    mid=median(ref)
                    scatter=1.4826*median(abs(v-mid) for v in ref)
                    noise=math.hypot(err,max(scatter,median(e for u,m,e,r in data if abs(u)>=3)))
                    stats=[round(mid,4),round(mid-mag,4),round(scatter,4),round((mid-mag)/noise,3)]
                w.writerow([key,oid,band,round(t,6),round(sep,2),mag,err,len(ref),*stats])
    atomic('vet/ztf_contrast.csv',buf.getvalue())
if __name__=='__main__':refresh()
