"""Contrast separate peaks from a single field using saved full-cadence differences."""
from checkpoint import P,atomic,json
import numpy as np,sys
def compare(key):
    s,d,k=key.split('_')
    m=json.loads(P(f'ledger/{s}/{d}/{k}.json').read_text())
    assert len(m['events'])==2
    rows=[json.loads(P('vet/'+s+'_'+d+'_'+prefix+k+'_morphology.json').read_text()) for prefix in ('','1_')]
    a,b=[np.array(r['delta']) for r in rows]
    y,x=np.mgrid[-8:9,-8:9]
    radius=np.maximum(abs(y),abs(x))
    cent=[np.mean([c for c in e['centroids'] if c is not None],axis=0) for e in m['evidence']]
    result=dict(key=key,spacing=m['events'][1]['t']-m['events'][0]['t'],centroid_separation=float(np.linalg.norm(cent[0]-cent[1])),centroids=np.array(cent).tolist())
    for label,mask in [('central',radius<=1),('surrounding',(radius>1)&(radius<=4)),('outer',radius>4),('all',radius<=8)]:
        result[label]=dict(correlation=float(np.corrcoef(a[mask],b[mask])[0,1]),rms=[float(np.sqrt(np.mean(z[mask]**2))) for z in (a,b)])
    print(result)
    atomic('vet/'+key+'_pair.json',json.dumps(result,indent=1))
if __name__=='__main__':compare(sys.argv[1])
