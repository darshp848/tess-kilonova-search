"""Post-selection sensitivity diagnostic. Exclude the bin following the longest sampled gap."""
from detect import np,scan
from checkpoint import P,json,atomic
import csv,io,sys,collections
def test(root):
    good=np.array([float(f['t']) for f in csv.DictReader((root/'frames.csv').open()) if int(f['q'])==0])
    i=int(np.argmax(np.diff(good)))+1
    omitted=(np.floor(good[i]*4)+.5)/4
    rows=[]
    prefix=root.parent.name+'_'+root.name
    for p in sorted(root.glob('[0-9]*.json')):
        f=json.loads(p.read_text())
        t=np.array(f['bins'])
        b=np.array(f['apertures'])[:,:9]
        mask=t!=omitted
        def passes(u,x):return [e for e in scan(u,x)['events'] if e['reason']=='pass']
        before=passes(t,b)
        assert [(e['t'],e['dx'],e['dy']) for e in before]==[(e['t'],e['dx'],e['dy']) for e in f['events']]
        after=passes(t[mask],b[mask]) if mask.sum()>=24 else []
        for j,e in enumerate(f['events']):
            hits=[a for a in after if abs(a['t']-e['t'])<=.75 and np.hypot(a['dx']-e['dx'],a['dy']-e['dy'])<=1.5]
            rows.append(dict(key=prefix+'_'+p.stem+'_'+str(j),peak=e['t'],omitted=omitted,gap_days=round(good[i]-good[i-1],6),samples_in_bin=int((np.floor(good*4)==np.floor(good[i]*4)).sum()),at_omitted=e['t']==omitted,matched=bool(hits),matched_btjd=hits[0]['t'] if hits else ''))
    if rows:
        buf=io.StringIO()
        w=csv.DictWriter(buf,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
        atomic('vet/'+prefix+'_gap_test.csv',buf.getvalue())
        print(prefix,omitted,len(rows),collections.Counter((r['at_omitted'],r['matched']) for r in rows))
if __name__=='__main__':
    for arg in sys.argv[1:]:test(P(arg))
