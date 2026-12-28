"""Exploratory comparison of stellar variability across two observing intervals."""
from calibration import read,correct,np,P,json,atomic
from astropy.timeseries import LombScargle
from dense_geometry import geometry
from archive import sha
import sys

def check(key):
    s,d,k=key.split('_')
    m=json.loads(P(f'ledger/{s}/{d}/{k}.json').read_text())
    t,a,xy,h=read(m['ra'],m['dec'],int(s),d)
    assert h['sha256']==json.loads(P(f'vet/{key}_dense.json').read_text())['sha256']
    cat=json.loads(P(f'vet/{key}_0.json').read_text())['checks']['Gaia']
    data=P('cache/vet-'+sha(cat['url'].encode())).read_bytes()
    assert sha(data)==cat['sha']
    rows=[l.split('\t') for l in data.decode().splitlines() if l.strip() and not l.startswith('#')][3:]
    row=min(rows,key=lambda r:float(r[4]) if r[4].strip() else 99)
    w=geometry(key)
    origin=np.rint(w.all_world2pix([[m['ra'],m['dec']]],0)[0])
    x,y=w.all_world2pix([list(map(float,row[2:4]))],0)[0]-origin
    coords=[x,y]
    x,y=np.rint([x,y]).astype(int)+8
    assert 1<=x<=15 and 1<=y<=15
    z=correct(a)[:,y-1:y+2,x-1:x+2].sum(axis=(1,2))
    gap=int(np.argmax(np.diff(t)))
    out=dict(source=row,sha=h['sha256'],xy=coords,runs=[])
    for start,end in [(t[0],t[gap]),(t[gap+1],t[-1])]:
        valid=(t>start+1.5)&(t<end-1)
        u=t[valid]
        v=z[valid]
        trend=np.polyval(np.polyfit(u-u.mean(),v,2),u-u.mean())
        signal=v-trend
        freq,power=LombScargle(u,signal).autopower(minimum_frequency=.5,maximum_frequency=40,samples_per_peak=10)
        j=power.argmax()
        design=np.column_stack([np.ones(len(u)),np.sin(2*np.pi*freq[j]*u),np.cos(2*np.pi*freq[j]*u)])
        coeff=np.linalg.lstsq(design,signal,rcond=None)[0]
        out['runs'].append(dict(start=u.min(),end=u.max(),samples=len(u),frequency=freq[j],power=power[j],amplitude=np.linalg.norm(coeff[1:]),resolution=1/np.ptp(u)))
    atomic('vet/'+key+'_stellar.json',json.dumps(out,indent=1))
    print(key,coords,out['runs'])
if __name__=='__main__':
    for k in sys.argv[1:]:check(k)
