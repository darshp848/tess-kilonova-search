"""Post-selection checks. Never modify search decisions or catalog responses."""
from checkpoint import P,atomic,json
import numpy as np
import csv,io,sys
from detect import mad
def compare(root):
    sector,det=root.parent.name,root.name
    prefix=f'{sector}_{det}'
    files={p.stem:json.loads(p.read_text()) for p in root.glob('[0-9]*.json')}
    if not files:return
    frames=[r for r in csv.DictReader((root/'frames.csv').open()) if int(r['q'])==0]
    sky=np.array([float(r['sky']) for r in frames])
    times=np.array([float(r['t']) for r in frames])
    peers={}
    for uid,f in files.items():
        b=np.array(f['apertures'])[:,13]
        peers[uid]=dict(zip(f['bins'],(b-np.median(b))/max(.01,mad(b))))
    # Align peer bins once. Exclude each host before taking the median.
    columns={v:i for i,v in enumerate(sorted(set().union(*peers.values())))}
    matrix=np.full((len(peers),len(columns)),np.nan)
    row={key:i for i,key in enumerate(peers)}
    for key,vals in peers.items():
        for v,value in vals.items():matrix[row[key],columns[v]]=abs(value)
    out=[]
    for uid,f in sorted(files.items()):
        b=np.array(f['apertures'])
        t=np.array(f['bins'])
        for j,e in enumerate(f['events']):
            peak=e['t']
            dt=t-peak
            idx=dt==0
            pre=(dt>=-3)&(dt<=-.75)
            local=(dt>=-3)&(dt<=4)
            k=4+3*e['dy']+e['dx']
            x=b[:,k]-np.median(b[pre,k])
            z=b[:,k+9]-np.median(b[pre,k+9])
            def corr(a,y):
                valid=local&np.isfinite(y)
                if valid.sum()<6 or not np.std(a[valid]) or not np.std(y[valid]):return None
                return round(float(np.corrcoef(a[valid],y[valid])[0,1]),3)
            ref=matrix[:,[columns[v] for v in t]]
            ref=np.delete(ref,row[uid],axis=0)
            rel=None
            if len(ref)>=5:
                # Median absolute excursion detects common disturbances of either polarity.
                rel=corr(abs(x),np.nanmedian(ref,axis=0))
            ev=f['evidence'][j]
            before,rise,fall,late=ev['stamps']
            diff=np.mean([a for a in (rise,fall) if a is not None],axis=0)-before
            y0,x0=np.mgrid[-8:9,-8:9]
            r=np.maximum(abs(y0-e['dy']),abs(x0-e['dx']))
            raw=diff[r<=1].sum()
            loc=raw-9*np.median(diff[(r>=2)&(r<=3)])
            cent=ev['centroids']
            motion=round(float(np.linalg.norm(np.subtract(*cent))),2) if all(cent) else None
            stem=f'{prefix}_{uid}'
            d=P(f'vet/{stem}_dense.json')
            dense='pending'
            if d.exists():
                events=json.loads(d.read_text())['results']['positive']['events']
                hits=[a for a in events if abs(a['t']-peak)<=.75 and a['reason']=='pass']
                dense='none' if not hits else ('matched' if any(np.hypot(a['dx']-e['dx'],a['dy']-e['dy'])<=1.5 for a in hits) else 'offset')
            out.append(dict(event=stem+'_'+str(j),btjd=peak,sn=round(e['sn'],2),sky_ratio=round(np.median(sky[abs(times-peak)<=.125])/np.median(sky),2),offset_z=round(z[idx][0]/max(.01,mad(z)),2),offset_corr=corr(x,z),peer_abs_corr=rel,peers=len(ref),stamp_flux=round(raw,2),local_flux=round(loc,2),motion_px=motion,dense=dense))
    buf=io.StringIO()
    w=csv.DictWriter(buf,fieldnames=out[0])
    w.writeheader()
    w.writerows(out)
    atomic(f'vet/{prefix}_cluster.csv',buf.getvalue())
if __name__=='__main__':
    for arg in sys.argv[1:]:compare(P(arg))
