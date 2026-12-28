"""Screen cached TESSCut light curves for moving maxima. No selection changes."""
from calibration import read,correct,P,np,json,atomic
from archive import lock
import csv,io,sys

def screen(p,alternate=False):
    key=p.stem.removesuffix('_dense')
    suffix='_gaptrack.json' if alternate else '_motion.json'
    out=P('vet/'+key+suffix)
    if alternate:
        primary=P('vet/'+key+'_motion.json')
        if not primary.exists():screen(p)
        if not primary.exists():return
        first=json.loads(primary.read_text())
        if all(r['state']=='measured' for r in first['events']):return
    if out.exists():return
    s,d,k=key.split('_')
    m=json.loads(P(f'ledger/{s}/{d}/{k}.json').read_text())
    from pixel_cache import location
    if not location(m["ra"],m["dec"],int(s)).exists() and not P(f"cache/{s}_{m['ra']}_{m['dec']}_21.zip").is_file():return
    t,a,xy,meta=read(m['ra'],m['dec'],int(s),d)
    assert meta['sha256']==json.loads(p.read_text())['sha256']
    diff=correct(a)
    y,x=np.mgrid[-8:9,-8:9]
    records=[]
    for j,e in enumerate(m['events']):
        dt=t-e['t']
        inside=abs(dt)<=.14
        pre=(dt>-.49)&(dt<-.24)
        if alternate:
            if first['events'][j]['state']=='measured':continue
            pre=(dt>=-2.5)&(dt<=-.75)
            if inside.any():
                start=dt[inside][0]
                inside=(dt>=start)&(dt<=start+.28)
        row=dict(event=key+'_'+str(j),n=int(inside.sum()),pre=int(pre.sum()))
        records.append(row)
        if pre.sum()<3 or inside.sum()<8 or np.ptp(dt[inside])<.12:
            row['state']='insufficient sampling'
            continue
        cube=diff[inside]-np.median(diff[pre],axis=0)
        coords=[]
        for z in cube:
            iy,ix=np.unravel_index(z.argmax(),z.shape)
            w=np.maximum(0,z-np.median(z))*((x-ix+8)**2+(y-iy+8)**2<=4)
            if not w.sum():break
            coords.append([float((q*w).sum()/w.sum()) for q in (x,y)])
        if len(coords)!=len(cube):
            row['state']='undefined centroid'
            continue
        u=dt[inside]
        slope,intercept=np.polyfit(u,coords,1)
        rms=float(np.sqrt(np.mean(np.sum((np.array(coords)-u[:,None]*slope-intercept)**2,axis=1))))
        dist=float(np.min(np.linalg.norm(np.array(coords)-[e['dx'],e['dy']],axis=1)))
        row.update(state='measured',rms=round(rms,4),travel=round(float(np.linalg.norm(slope)*np.ptp(u)),4),closest=round(dist,4),pixels_day=slope.tolist(),times=t[inside].tolist(),xy=np.round(coords,4).tolist())
    atomic(out,json.dumps(dict(sha256=meta['sha256'],events=records)))
def table(alternate=False):
    buf=io.StringIO()
    w=csv.DictWriter(buf,fieldnames=['event','state','n','pre','travel','rms','closest'],extrasaction='ignore',lineterminator='\n')
    w.writeheader()
    for p in sorted(P('vet').glob('*_gaptrack.json' if alternate else '*_motion.json')):
        data=json.loads(p.read_text())
        if 'events' in data:w.writerows(data['events'])
    atomic('vet/gap_motion.csv' if alternate else 'vet/native_motion.csv',buf.getvalue())
if __name__=='__main__':
    guard=lock('native-motion')
    alternate=sys.argv[1:]==["--gap"]
    for i,p in enumerate(sorted(P('vet').glob('*_dense.json'),reverse=True)):
        screen(p,alternate)
        if i%30==0:table(alternate)
    table(alternate)
    if alternate:table(False)
