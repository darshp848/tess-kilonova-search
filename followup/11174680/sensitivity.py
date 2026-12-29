from difference import frames,positions,X,Y
from measure import *
def optical_checks():
    rows=[]
    for other in [None,*read('references.json')]:
        xy,post,before,kernels,norm,seeing=frames('zr',other)
        postmeta,pre=[v for v in read('optical.json') if v['band']=='zr']
        ref=other or pre
        ratio=10**(.4*(postmeta['zp']-ref['zp']))*norm[1]/norm[0]
        pts=[(i,j) for i in range(-40,41,10) for j in range(-40,41,10) if min(np.linalg.norm(np.array([i,j])-k) for k in xy.values())>10]
        for tag,scale in [('star',1),('header',ratio)]:
            d=post-before*scale
            for radius in [2.5,4.5,6.5]:
                def measure(pt):
                    dist=np.hypot(X-pt[0],Y-pt[1])
                    return (d[dist<radius]-np.median(d[(dist>=7)&(dist<10)])).sum()
                ctrl=np.array([measure(pt) for pt in pts])
                err=mad(ctrl)
                for key,pt in xy.items():
                    delta=measure(pt)-np.median(ctrl)
                    rows.append([ref['dt'],tag,scale,radius,key,delta,err,delta/err])
    table('optical_checks','reference_days scale ratio radius position delta mad score',rows)
def tests():
    stats={}
    for style in ['slope','nearest','outer']:
        b,z,c=model(a,style)
        energy=lambda d:np.sum(d[test][:,pair]**2)
        stats[style]=dict(reduction=1-energy(c)/energy(z),rms=np.sqrt(np.mean(c[test][:,pair]**2)),original=np.sqrt(np.mean(z[test][:,pair]**2)))
    raw=np.median(a[pre],0)
    # Measure widths supported by the residual independently of the nominal template.
    rec={}
    for key,mask in [('control',rise),*blocks[:3]]:
        im=contrast(z,mask)
        use=(abs(x)<=3)&(abs(y)<=3)
        def fun(v):
            u,l,width,A,c0,j,k=v
            return (A*psf((u,l),width)+c0+x*j+y*k-im)[use]
        par=least_squares(fun,[-.3,-1,.6,80,0,0,0],bounds=([-2,-2,.2,0,-np.inf,-np.inf,-np.inf],[2,2,1.3,np.inf,np.inf,np.inf,np.inf])).x
        rec[key]=par.tolist()
    # Control same elapsed times in all other apertures from this detector
    entries=list(csv.DictReader(open(root/'ledger/36/1-1/events.csv')))
    times=np.array(dense['bins'])
    n=np.array([len({e['id'] for e in entries if abs(abs(float(e['t']))-v)<=.5}) for v in times])
    table('peers','btjd unique_over_threshold',zip(times,n))
    stats.update(motion_fit=rec,peers_median=np.median(n),peers_max=n.max(),peer_bins_at_least_657=int(sum(n>=657)),total_bins=len(n))
    save('sensitivity.json',stats)
if __name__=='__main__':optical_checks();tests()
