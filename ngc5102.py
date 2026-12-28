"""Measure flux conservation and image position at the extended nucleus of NGC 5102."""
from calibration import read,correct,np,json,P,atomic
from scipy.stats import spearmanr
import csv,io,gzip
m=json.loads(P('ledger/37/1-2/1260966.json').read_text())
with gzip.open('cache/map37.csv.gz','rt') as f:
    host=next(r for r in csv.DictReader(f) if r['id']=='1260966')
assert host['gwgc']=='NGC5102' and m['distance']==float(host['d'])
t,a,xy,h=read(m['ra'],m['dec'],37,'1-2')
assert h['sha256']==json.loads(P('vet/37_1-2_1260966_dense.json').read_text())['sha256']
e=m['events'][0]
z=correct(a).astype(float)
y,x=np.mgrid[-8:9,-8:9]
r=np.maximum(abs(x),abs(y))
pre=(t>=e['t']-3)&(t<=e['t']-.75)
z-=np.median(z[pre],axis=0)
ref=np.median(a,axis=0)
# Estimate nuclear centroid from the original cutout after edge-sky subtraction.
b=a[:,r<=3]-np.median(a[:,r>=7],axis=1)[:,None]
cent=[b@q[r<=3]/b.sum(axis=1) for q in (x,y)]
values=[z[:,np.maximum(abs(x),abs(y-i))<=1].sum(axis=1) for i in (1,-1)]
values.extend(z[:,r<=i].sum(axis=1) for i in (1,2,3,4,5,6))
out=io.StringIO()
w=csv.writer(out,lineterminator='\n')
w.writerow(['btjd','frames','cx','cy','selected','opposite','center3','center5','center7','center9','center11','center13','sha'])
bins=(np.floor(t*4)+.5)/4
for u in np.unique(bins):
    mask=bins==u
    w.writerow([u,int(mask.sum()),*[round(float(np.median(v[mask])-np.median(v[pre])),6) for v in cent+values],h['sha256']])
atomic('vet/5102.csv',out.getvalue())
print(e,xy)
for mask in [np.ones_like(t,dtype=bool),abs(t-e['t'])<1,abs(t-e['t'])>3]:
    print(mask.sum(),[round(float(spearmanr(values[0][mask],v[mask]).statistic),3) for v in cent+values[1:]])
# Direct photometry at one common center using three choices of background.
buf=io.StringIO()
w=csv.writer(buf,lineterminator='\n')
w.writerow(['btjd','sky_inner_radius','aperture_side','peak_minus_pre','late_scatter','sha'])
for radius in (5,6,7):
    sky=np.median(a[:,r>=radius],axis=1)
    for i in (0,1,2,3,4):
        sel=r<=i if i else np.maximum(abs(x),abs(y-1))<=1
        flux=a[:,sel].sum(axis=1)-sel.sum()*sky
        flux-=np.median(flux[pre])
        late=flux[(t>=e['t']+1)&(t<=e['t']+3)]
        scatter=1.4826*np.median(abs(late-np.median(late)))
        for u in np.unique(bins):
            w.writerow([u,radius,2*i+1 if i else 'selected3',round(float(np.median(flux[bins==u])),3),round(float(scatter),3),h['sha256']])
atomic('vet/5102_direct.csv',buf.getvalue())
