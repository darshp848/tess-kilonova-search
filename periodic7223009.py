"""Compare phase-folded local excess near a cataloged eclipsing star with the trigger."""
from calibration import read,correct,np,P,json,atomic
from dense_geometry import geometry
import csv,sys
def inspect(key):
    s,d,k=key.split('_')
    assert k=='7223009'
    m=json.loads(P(f'ledger/{s}/{d}/{k}.json').read_text())
    t,a,xy,h=read(m['ra'],m['dec'],int(s),d)
    assert h['sha256']==json.loads(P(f'vet/{key}_dense.json').read_text())['sha256']
    cat=json.loads(P('vet/38_4-1_7223009_0.json').read_text())['checks']['VSX']
    star=cat['preview'][3].split('\t')
    assert star[1].strip()=='Gaia DR3 4650902063458096128'
    period=float(star[3])
    w=geometry(key)
    origin=np.rint(w.all_world2pix([[m['ra'],m['dec']]],0)[0])
    coord=w.all_world2pix([list(map(float,star[4:6]))],0)[0]-origin
    e=m['events'][0]
    dt=t-e['t']
    phase=np.floor(20*((dt/period+.025)%1)).astype(int)
    cut=np.argmax(np.diff(t))
    z=correct(a)
    y,x=np.mgrid[-8:9,-8:9]
    out=dict(sha=h['sha256'],vsx=cat['sha'],period=period,reference_btjd=e['t'],star_xy=coord.tolist(),bins=20)
    for name,(dx,dy) in [('star',np.rint(coord)),('trigger',(e['dx'],e['dy']))]:
        r=np.maximum(abs(y-dy),abs(x-dx))
        flux=z[:,r<=1].sum(1)-9*np.median(z[:,(r>1)&(r<=3)],1)
        curves=[]
        for lo,hi in [(t[0],t[cut]),(t[cut+1],t[-1])]:
            keep=(t>lo+1.5)&(t<hi-1)&(abs(dt)>1)
            v=flux-np.median(flux[keep])
            curves.append([float(np.median(v[keep&(phase==i)])) for i in range(20)])
        bump=np.median(flux[abs(dt)<.125])-np.median(flux[(dt>=-3)&(dt<-.75)])
        out[name]=dict(phase_medians=curves,correlation=float(np.corrcoef(curves)[0,1]),peak_minus_pre=float(bump))
        print(key,name,np.round([out[name]['correlation'],bump,*np.min(curves,axis=1),*np.max(curves,axis=1)],3),np.argmin(curves,axis=1))
    atomic('vet/'+key+'_folded.json',json.dumps(out,indent=1,allow_nan=False))
if __name__=='__main__':
    for key in sys.argv[1:]:inspect(key)
