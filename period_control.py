"""Measure candidate periods at the survey aperture and in its surroundings."""
from calibration import read,correct,np,json,P,atomic
import sys

def compare(key,periods):
    s,d,k=key.split('_')
    m=json.loads(P(f'ledger/{s}/{d}/{k}.json').read_text())
    t,a,xy,h=read(m['ra'],m['dec'],int(s),d)
    assert h['sha256']==json.loads(P(f'vet/{key}_dense.json').read_text())['sha256']
    z=correct(a)
    e=m['events'][0]
    y,x=np.mgrid[-8:9,-8:9]
    ap=(abs(y-e['dy'])<=1)&(abs(x-e['dx'])<=1)
    gap=np.argmax(np.diff(t))
    out=[]
    for period in periods:
        for start,end in ((t.min(),t[gap]),(t[gap+1],t.max())):
            mask=(t>start+1.5)&(t<end-1)
            u=t[mask]-e['t']
            omega=2*np.pi/period
            design=np.column_stack([np.ones_like(u),u,u*u,np.cos(u*omega),np.sin(u*omega)])
            coeff=np.linalg.lstsq(design,z[mask].reshape(len(u),-1),rcond=None)[0][-2:].reshape(2,17,17)
            c=coeff[:,ap].sum(axis=1)
            amp=np.linalg.norm(coeff,axis=0)
            i=np.unravel_index(amp.argmax(),amp.shape)
            result=dict(period=period,start=t[mask].min(),end=t[mask].max(),amplitude=float(np.linalg.norm(c)),phase_cycles=float(np.arctan2(c[1],c[0])/(2*np.pi)),largest_pixel=[int(x[i]),int(y[i])],pixel_amplitude=float(amp[i]))
            out.append(result)
            print(key,period,np.round([result['amplitude'],result['phase_cycles'],result['pixel_amplitude']],3),result['largest_pixel'])
    atomic(f'vet/{key}_oscillations.json',json.dumps(dict(sha=h['sha256'],aperture=[e['dx'],e['dy']],runs=out),indent=1))
if __name__=='__main__':
    compare('37_3-1_1331969',[.1877])
    compare('37_3-1_1350976',[.64379,.57788,.57788/2])
