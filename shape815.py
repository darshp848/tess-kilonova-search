"""Test for recurrence in the outer pixels, independent of the central nine."""
from calibration import read,correct,np,json,P,atomic
import csv,io
m=json.loads(P('ledger/36/4-2/8150011.json').read_text())
t,a,_,h=read(m['ra'],m['dec'],36,'4-2')
assert h['sha256']==json.loads(P('vet/36_4-2_8150011_dense.json').read_text())['sha256']
d=correct(a)
e=m['events'][0]
y,x=np.mgrid[-8:9,-8:9]
r=np.maximum(abs(x-e['dx']),abs(y-e['dy']))
base=np.median(d[(t>=2281.25)&(t<2281.75)],axis=0)
b=np.stack([x,y,np.ones_like(x)],axis=-1)
def diff(u):
    sel=abs(t-u)<.125
    z=np.median(d[sel],axis=0)-base
    return sel.sum(),z-b@np.linalg.lstsq(b[r>=3],z[r>=3],rcond=None)[0]
_,q=diff(e['t'])
out=io.StringIO()
w=csv.writer(out,lineterminator='\n')
w.writerow(['btjd','frames','outer_rho','central_rho','outer_scale','central_sum','central_predicted','source_sha'])
for u in np.unique(np.floor(t*4)/4+.125):
    n,z=diff(u)
    def cor(mask):return round(np.corrcoef(q[mask],z[mask])[0,1],5)
    scale=(q[r>=3]@z[r>=3])/(q[r>=3]@q[r>=3])
    w.writerow([u,n,cor(r>=3),cor(r<=1),round(scale,4),round(z[r<=1].sum(),3),round(q[r<=1].sum()*scale,3),h['sha256']])
atomic('vet/8150011_shape.csv',out.getvalue())
