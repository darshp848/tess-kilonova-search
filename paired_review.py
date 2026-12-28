"""Summarize within-detector repeats while preserving all host associations."""
from checkpoint import P,json,atomic
import csv,io,itertools,numpy as np
def refresh(s):
    buf=io.StringIO()
    w=csv.writer(buf,lineterminator='\n')
    w.writerow(['field','first','second','btjd1','btjd2','days','centroid_distance_px','central_correlation','both_dense_matched','same_sampled_aperture'])
    for p in sorted(P('ledger/'+s).glob('*/[0-9]*.json')):
        det=p.parent.name
        if not (p.parent/'done.json').exists():continue
        m=json.loads(p.read_text())
        if len(m['events'])<2:continue
        key=f'{s}_{det}_{p.stem}'
        def center(j):
            pts=[v for v in m['evidence'][j]['centroids'] if v is not None]
            return np.mean(pts,axis=0) if pts else None
        def image(j):
            q=P(f"vet/{s}_{det}_{str(j)+'_' if j else ''}{p.stem}_morphology.json")
            if q.exists():return np.array(json.loads(q.read_text())['delta'])[7:10,7:10].ravel()
        def match(e):
            path=P('vet/'+key+'_dense.json')
            if not path.exists():return None
            events=json.loads(path.read_text())['results']['positive']['events']
            return any(v['reason']=='pass' and abs(v['t']-e['t'])<=.75 and np.hypot(v['dx']-e['dx'],v['dy']-e['dy'])<=1.5 for v in events)
        for i,j in itertools.combinations(range(len(m['events'])),2):
            a,b=m['events'][i],m['events'][j]
            c,d=center(i),center(j)
            x,y=image(i),image(j)
            sep=round(float(np.linalg.norm(c-d)),3) if c is not None and d is not None else ''
            rho=round(float(np.corrcoef(x,y)[0,1]),4) if x is not None and y is not None and np.std(x)*np.std(y)>0 else ''
            w.writerow([key,i,j,a['t'],b['t'],abs(a['t']-b['t']),sep,rho,match(a) and match(b),(a['dx'],a['dy'])==(b['dx'],b['dy'])])
    atomic('vet/'+s+'_pairs.csv',buf.getvalue())
if __name__=='__main__':refresh('36')
