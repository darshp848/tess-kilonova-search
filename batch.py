from stage import *
from detect import *
import shutil
def evidence(t,d,e):
    dt=t-e['t']
    boxes=[(-3,-.75),(-.5,0),(0,.5),(2,10)]
    stamps=[]
    for lo,hi in boxes:
        mask=(dt>=lo)&(dt<hi)
        stamps.append(np.median(d[mask],0) if mask.any() else None)
    def centroid(im):
        if im is None:return None
        y,x=np.mgrid[-8:9,-8:9]
        w=np.maximum(0,im-stamps[0])*((x-e['dx'])**2+(y-e['dy'])**2<=6.25)
        if not w.sum():return None
        return [float((v*w).sum()/w.sum()) for v in (x,y)]
    return dict(stamps=[None if v is None else v.round(3).tolist() for v in stamps],centroids=[centroid(v) for v in stamps[1:3]])
def analyze(s,k,partial=False):
    root=P(f'cache/{s}_{k}')
    names=sorted(p.name[:-5] for p in root.glob("*.fits.json")) if partial else json.loads((root/'ready').read_text())
    m=positions(s,k)
    paths=P("partial" if partial else "ledger")/str(s)/k
    paths.mkdir(exist_ok=True,parents=True)
    records=[json.loads((root/(n+'.json')).read_text()) for n in names]
    assert all(n==r['name'] for n,r in zip(names,records))
    t=np.array([r['t'] for r in records])
    assert np.all(np.diff(t)>0)
    good=np.array([r['q']==0 for r in records])
    atomic(paths/'frames.csv',pd.DataFrame(records).to_csv(index=False))
    cube=np.empty(((~m.edge).sum(),sum(good),17,17),dtype='f')
    for i,n in enumerate(np.array(names)[good]):
        pix=(root/(n+'.npy')).read_bytes()
        assert sha(pix)==records[names.index(n)]['pixels']
        cube[:,i]=np.load(io.BytesIO(pix))
    frame=t[good]
    ledger=[]
    counts={key:0 for key in ['searched','edge','coverage','development','initial','positive','negative','reverse','displaced','trials','reverse_trials']}
    events=['id,mode,t,dx,dy,sn,flux,error,reason']
    validated=False
    i=-1
    for row in m.itertuples():
        gid=row.id
        if not row.edge:i+=1
        if row.dev or row.edge or (s==33 and P(f'initial/{gid}.json').exists()):
            state='development' if row.dev else 'initial' if s==33 and P(f'initial/{gid}.json').exists() else 'edge'
            ledger.append([gid,state,0,0,'',0,0,0,0,0,0])
            counts[state]+=1
            continue
        a=cube[i]
        ok=np.isfinite(a).all((1,2))
        times=frame[ok]
        mask=np.packbits(ok).tobytes().hex() if not ok.all() else '*'
        if len(times)<24 or np.ptp(times)<8 or len(np.unique(np.floor(times*4)))<24:
            counts['coverage']+=1
            ledger.append([gid,'coverage',len(times),len(np.unique(np.floor(times*4))),mask,0,0,0,0,0,0])
            continue
        a=a[ok]
        r,d,u,b=score(times,a)
        found=passed(r)
        if not validated:
            xy=np.array([row.x-row.ix,row.y-row.iy])
            injections=list(validation(times,a,261226+gid+s*100000000,xy,found))
            atomic(paths/'blind.json',json.dumps(dict(id=gid,median=float(np.median(a)),trials=injections)))
            validated=True
        if found:
            dx,dy=np.array([[e['dx'],e['dy']] for e in found]).T
            f=dict(id=gid,ra=row.ra,dec=row.dec,distance=row.d,flag=row.flag,events=found,bins=u.tolist(),apertures=b.tolist(),evidence=[evidence(times,d,e) for e in found])
            atomic(paths/f'{gid}.json',json.dumps(f))
        tally=[]
        for key in ['positive','negative','reverse','displaced']:
            hits=0
            for e in r[key]['events']:
                hits+=int(e['reason']=='pass')
                events.append(f"{gid},{key},{e['t']},{e['dx']},{e['dy']},{e['sn']:.4g},{e['flux']:.5g},{e['error']:.5g},{e['reason']}")
            counts[key]+=hits
            tally.append(hits)
        counts['searched']+=1
        counts['trials']+=r['positive']['trials']
        counts['reverse_trials']+=r['reverse']['trials']
        ledger.append([gid,'searched',len(times),len(u),mask,r['positive']['trials'],r['reverse']['trials'],*tally])
    assert len(ledger)==len(m) and i+1==len(cube)
    assert sum(counts[key] for key in ['searched','edge','coverage','development','initial'])==len(m)
    atomic(paths/'fields.csv',pd.DataFrame(ledger,columns='id state good bins valid_bits trials reverse_trials pos neg rev disp'.split()).to_csv(index=False))
    atomic(paths/'events.csv','\n'.join(events)+'\n')
    counts.update(frames=len(names),good_frames=int(sum(good)),sector=s,det=k,utc=utc())
    atomic(paths/('provisional.json' if partial else 'done.json'),json.dumps(counts))
    print(counts,flush=True)
if __name__=='__main__':
    guard=lock('analyze')
    analyze(int(sys.argv[1]),sys.argv[2])
