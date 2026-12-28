"""Measure a moving peak in the full-cadence difference images. Diagnostic only."""
from calibration import *
from astropy.coordinates import SkyCoord
def track(p,start,end):
    f=json.loads(p.read_text());s=int(p.parent.parent.name)
    t,a,xy,m=read(f['ra'],f['dec'],s,p.parent.name)
    d=correct(a)
    select=(t>=start)&(t<=end)
    ref=np.median(d[(t>start-.35)&(t<start-.1)],axis=0)
    cube=d[select]-ref
    y,x=np.mgrid[-8:9,-8:9]
    rows=[]
    for u,z in zip(t[select],cube):
        iy,ix=np.unravel_index(z.argmax(),z.shape)
        w=np.maximum(0,z-np.median(z))*((x-ix+8)**2+(y-iy+8)**2<=4)
        cx,cy=[(q*w).sum()/w.sum() for q in (x,y)]
        rows.append([u,cx,cy,z.max(),z[8:11,8:11].sum()])
    data=pd.DataFrame(rows,columns=['btjd','x','y','peak','aperture'])
    with open_detector(cut(f['ra'],f['dec'],s,21)[0],p.parent.name) as h:
        w=WCS(h[2].header)
        origin=np.rint(w.all_world2pix([[f['ra'],f['dec']]],0)[0])
        loc=w.all_pix2world(data[['x','y']].values+origin,0)
        data[['ra','dec']]=loc
        sky=SkyCoord(loc,unit='deg')
    dt=data.btjd-data.btjd.mean()
    fit=np.polyfit(dt,data[['x','y']],1)
    diff=data[['x','y']].values-(dt.values[:,None]*fit[0]+fit[1])
    stats=dict(n=len(rows),interval_days=float(np.ptp(dt)),pixels_day=fit[0].tolist(),rms_pixels=float(np.sqrt(np.mean(np.sum(diff**2,axis=1)))),separation_arcsec=float(sky[0].separation(sky[-1]).arcsec),sha=m['sha256'])
    key='vet/'+str(s)+'_'+p.parent.name+'_'+p.stem+'_track'
    atomic(key+'.csv',data.to_csv(index=False))
    atomic(key+'.json',json.dumps(stats,indent=1))
    print(stats)
    print(data.iloc[[0,len(rows)//2,-1]])
if __name__=='__main__':track(P('ledger/35/1-1/9678982.json'),2256.91,2257.25)
