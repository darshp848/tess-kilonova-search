"""Post-selection row and column test from the full-cadence difference image.
Fit outside the central seven rows and columns. No changes to survey scores."""
import numpy as np
from checkpoint import P,atomic,json
import csv,io

def estimate(a,dx,dy):
    y,x=np.mgrid[-8:9,-8:9]
    outer=np.abs(np.arange(-8,9))>3
    col=np.median(a[outer,:],axis=0)
    row=np.median(a[:,outer],axis=1)
    pred=col[None,:]+row[:,None]-np.median(a[outer,:][:,outer])
    ap=(abs(x-dx)<=1)&(abs(y-dy)<=1)
    core=(abs(x)<=3)&(abs(y)<=3)
    assert ap.sum()==9 and not (ap&~core).any()
    result=[a[ap].sum(),pred[ap].sum(),(a-pred)[ap].sum(),1-np.sum((a-pred)[core]**2)/np.sum(a[core]**2)]
    return result,col,row

def render():
    y,x=np.mgrid[-8:9,-8:9]
    a=6*x+2*y+9.+10*((x%4)<2)
    a[7:10,7:10]+=10
    assert abs(estimate(a,0,0)[0][2]-90)<1e-6
    buf=io.StringIO()
    w=csv.writer(buf,lineterminator='\n')
    w.writerow(['event','btjd','observed','predicted','remaining','central_power_explained','column_medians','row_medians','source'])
    for f in sorted(P('vet').glob('*_cluster.csv')):
        for r in csv.DictReader(f.open()):
            s,d,k,j=r['event'].split('_')
            prefix='' if s=='33' else s+'_'+d+'_'
            src=P('vet')/(prefix+('' if j=='0' else j+'_')+k+'_morphology.json')
            if not src.exists():continue
            a=np.array(json.loads(src.read_text())['delta'])
            e=json.loads(P(f'ledger/{s}/{d}/{k}.json').read_text())['events'][int(j)]
            assert e['t']==float(r['btjd'])
            vals,col,row=estimate(a,e['dx'],e['dy'])
            w.writerow([r['event'],r['btjd'],*np.round(vals,4),*[' '.join(map(str,v.round(2))) for v in [col,row]],src.name])
    atomic('vet/axis_test.csv',buf.getvalue())
if __name__=='__main__':render()
