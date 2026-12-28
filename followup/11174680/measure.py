from scene import *
from scipy.optimize import least_squares
from collections import Counter
from astropy import units as unit
from astropy.coordinates import SkyCoord
from scipy.spatial.distance import cdist
def table(name,header,rows):
    tmp=out/(name+'.tmp')
    with tmp.open('w') as f:
        wr=csv.writer(f,lineterminator='\n')
        wr.writerow(header.split())
        for r in rows:wr.writerow([f'{v:.12g}' if isinstance(v,(float,np.floating)) else v for v in r])
    tmp.replace(out/(name+'.csv'))
def position(im):
    core=(abs(x)<=3)&(abs(y)<=3)
    def residual(v):
        u,l,A,c,j,k=v
        return (A*psf((u,l),.65)+c+j*x+k*y-im)[core]
    return least_squares(residual,[-.3,-1,80,0,0,0],bounds=([-2,-2,0,-np.inf,-np.inf,-np.inf],[2,2,np.inf,np.inf,np.inf,np.inf])).x[:3]
def blockidx(mask,rng):
    ix=np.where(mask)[0]
    start=rng.integers(0,len(ix),size=(len(ix)+5)//6)
    return ix[((start[:,None]+np.arange(6))%len(ix)).ravel()[:len(ix)]]
def summary(v):return np.round(np.percentile(v,[2.5,50,97.5],axis=0),5).tolist()
loc=np.array([-.3,-1.])
def make():
    rng=np.random.default_rng(11174680)
    b,z,c=model(a)
    _,_,nearest=model(a,'nearest')
    _,_,sv=model(a,'outer')
    frozen=np.full_like(z,np.nan)
    frozen[g]=correct(a[g])
    ref=np.median(a[g],0)
    mat=np.stack([np.ones_like(ref),*np.gradient(ref),laplace(ref)],axis=-1)[outer].astype(float)
    beta=(a-ref)[:,outer]@np.linalg.pinv(mat).T
    u,h=bins(t[g],beta[g])
    db=h[u==p][0]-np.median(h[(u>=p-3)&(u<=p-.75)],0)
    assert np.allclose(db,vet('_0_pointing')['peak_minus_pre'])
    metrics=dict(host=host.tolist(),star=star.tolist(),windows={},positions={},slopes={},pointing={},controls={})
    for key,v in [('raw',z),('slope',c),('near',nearest),('sv',sv)]:
        delta=(v[:,outer]@np.linalg.pinv(mat).T)
        metrics['pointing'][key]=contrast(delta).tolist()
    metrics['pointing']['frozen_fit']=db.tolist()
    # Record frame-level fluxes, even across rejected frames. Never use flagged frames in fitting.
    cols=[b,z[:,7,7],z[:,7,8],z[:,9,8],z[:,8,8],frozen[:,ap].sum(1),*beta[:,1:].T,
          flux(z,weights(host)),flux(c,weights(host)),flux(c,weights(loc)),flux(c,weights(star)),
          flux(nearest,weights(loc)),flux(sv,weights(loc))]
    keep=((t>=2290.875)&(t<2297))|(t<2283)
    table('frames','ffi btjd quality good sky_change left hot bright center aperture gy gx lap host_raw host_corrected feature_corrected star_corrected feature_nearest feature_outer',
          ([names[i],t[i],q[i],int(g[i]),*[v[i] for v in cols]] for i in np.where(keep)[0]))
    for label,sel in [('first_rise',rise),('first_fall',fall),('event_rise',test&(t<2294.3)),('event_fall',test&(t>=2294.3))]:
        res={}
        for key,signal in [('hot',z[:,7,8]),('left',z[:,7,7]),('bright',z[:,9,8]),('gx',beta[:,2])]:
            res[key]=[b[sel]@signal[sel]/sum(b[sel]**2),spearmanr(b[sel],signal[sel]).statistic]
        res.update(n=int(sel.sum()),start=t[sel].min(),end=t[sel].max(),sky=[min(b[sel]),max(b[sel])])
        metrics['slopes'][label]=res
    for key,sel in [('first_rise',rise),('first_fall',fall&(b>950)),*blocks[:3]]:
        est=position(contrast(z,sel))
        samples=np.array([position(np.median(z[blockidx(sel,rng)],0)-np.median(z[blockidx(pre,rng)],0)) for _ in range(160)])
        radec=w.all_pix2world([np.rint(xy)+est[:2]],0)[0]
        d=SkyCoord(*radec,unit='deg').separation(SkyCoord(bulk['ra'],bulk['dec'],unit='deg')).arcsec
        metrics['positions'][key]=dict(xy_flux=est.tolist(),ranges=summary(samples),radec=radec.tolist(),offset_arcsec=d,
                                      pair_fraction=float(contrast(z,sel)[7,7:9].clip(0).sum()/contrast(z,sel)[6:11,6:11].clip(0).sum()))
    apertures=[]
    positions={'host':host,'feature':loc,'star':star}
    fields=[]
    for label,sel in blocks:
        metrics['windows'][label]=dict(n=int(sel.sum()),sky=float(np.median(b[sel])),start=t[sel].min(),end=t[sel].max())
        for style,v in [('raw',z),('frozen',frozen),('slope',c),('nearest',nearest),('outer',sv)]:
            stamp=contrast(v,sel)
            for key,pos in positions.items():
                for mask in ['none','bright','hottest','pair','row','joint']:
                    wt=weights(pos,mask=mask,joint=mask=='joint' and key!='star')
                    fields.append([label,style,key,mask,(stamp*wt).sum(),np.linalg.norm(wt)])
            apertures.append([label,style,stamp[7,8],stamp[7,7],stamp[9,8],stamp[ap].sum(),stamp[ap&~pair].sum(),stamp[ap&~((x==0)&(y==-1))].sum()])
    table('masks','window method position mask fitted_flux noise_gain',fields)
    table('pixels','window method hot left bright aperture no_pair no_hot',apertures)
    # Spatial controls use the very same times and preprocessing. Centers are split by 3 pixels.
    ctrl=[(i,j) for i in range(-5,6,3) for j in range(-5,6,3) if np.hypot(i,j)>3]
    cr=[]
    for label,sel in blocks:
        for style,v in [('raw',z),('slope',c),('nearest',nearest),('outer',sv)]:
            stamp=contrast(v,sel)
            sample=np.array([(stamp*weights(pos,center=pos)).sum() for pos in ctrl])
            cr.extend([[label,style,*pos,s] for pos,s in zip(ctrl,sample)])
            metrics['controls'][label+'_'+style]=dict(n=len(ctrl),spatial_mad=mad(sample),median=np.median(sample),bounds=[min(sample),max(sample)])
    table('controls','window method x y fitted_flux',cr)
    events=list(csv.DictReader(open(root/'ledger/36/1-1/events.csv')))
    hit=[r for r in events if abs(abs(float(r['t']))-p)<=.5]
    metrics['peers']=dict(threshold=len(set(v['id'] for v in hit)),passes=dict(Counter(v['mode'] for v in hit if v['reason']=='pass')),
                         ctrl_ids=len(set(v['id'] for v in hit if v['reason']=='pass' and v['mode']!='positive')))
    # Width of the brightest two-pixel structure compared with the same region of a template.
    for width in (.65,.85,1.05):
        m=psf(loc,width)
        metrics[str(width)]=m[pair].sum()/m[6:11,6:11].sum()
    save('metrics.json',metrics)
if __name__=='__main__':make()
