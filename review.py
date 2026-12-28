from calibration import *
from vet import inspect_event,nearby
from audit import check_batch
def review(p):
    f=json.loads(p.read_text())
    events=pd.read_csv(p.parent/'events.csv')
    frames=pd.read_csv(p.parent/'frames.csv')
    valid=frames[frames.q==0]
    gaps=np.diff(valid.t)
    end=valid.t.iloc[np.argmax(gaps)+1]
    for j,e in enumerate(f['events']):
        key=f'{p.parent.parent.name}_{p.parent.name}_{p.stem}_{j}'
        out=P('vet')/(key+'_diagnostics.json')
        stamps=f['evidence'][j]['stamps']
        sides=[a for a in stamps[1:3] if a is not None]
        image=np.mean(sides,axis=0)-stamps[0]
        patch=image[5:12,5:12]
        hits=events[(abs(events.t.abs()-e['t'])<=.5)]
        control=hits[(hits['mode']!='positive')&(hits.reason=='pass')]
        data=dict(peak=e['t'],after_gap_days=float(e['t']-end),gap_days=float(max(gaps)),nearby_threshold_fields=hits.id.nunique(),controls_within_half_day=control.id.to_list(),local_extrema=[float(patch.min()),float(patch.max())],center=float(image[8,8]),centroids=f['evidence'][j]['centroids'],temporal=nearby(f['ra'],f['dec'],e['t']),repeats=[int(q.stem) for q in P('index').glob('*.fields') if re.search(r'^'+p.stem+',',q.read_text(),re.M)])
        if len(sides)<2:data["available_peak_stamps"]=len(sides)
        atomic(out,json.dumps(data,indent=1))
        print(utc(),key,data,flush=True)
def dense_check(p):
    f=json.loads(p.read_text())
    file=P('vet')/(p.parent.parent.name+'_'+p.parent.name+'_'+p.stem+'_dense.json')
    if not file.exists():
        t,a,xy,m=read(f['ra'],f['dec'],int(p.parent.parent.name),p.parent.name)
        r,d,u,b=score(t,a)
        m.update(results=r,bins=u.tolist(),apertures=b.tolist())
        atomic(file,json.dumps(m))
def catalog_check(p,group=None):
    f=json.loads(p.read_text())
    for j,e in enumerate(f['events']):
        inspect_event(p,j,group)
def checks(p):
    dense_check(p)
    catalog_check(p)
if __name__=='__main__':
    guard=lock('vet')
    for p in P('ledger').glob('*/*/[0-9]*.json'):
        if (p.parent/'done.json').exists():
            if 'online' in sys.argv:checks(p)
            else:review(p)
