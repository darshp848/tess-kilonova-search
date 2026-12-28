"""Recheck recurrence coverage of the frozen pause cohort."""
from repeats import P,json,check,lock,utc,time,atomic
import csv,io,shutil,sys
def refresh():
    out=io.StringIO()
    w=csv.writer(out,lineterminator='\n')
    w.writerow(['event','sector','status','peak','binned_mad','evidence'])
    pending={}
    for r in csv.DictReader(open('vet/original121.csv')):
        k=r['event']
        s,det,uid,j=k.split('_')
        for q in sorted(json.load(open('vet/'+k+'_diagnostics.json'))['repeats']):
            if q==int(s):continue
            path=P('vet/recurrence')/(uid+'_'+str(q)+'.json')
            m=json.loads(path.read_text()) if path.exists() else {}
            w.writerow([k,q,m.get('state','measured' if 'peak' in m else 'pending'),m.get('peak',''),m.get('mad',''),str(path.relative_to('vet')) if m else ''])
            if not m:pending[uid,q]=P('ledger')/s/det/(uid+'.json')
    atomic('vet/original_repeats.csv',out.getvalue())
    print(utc(),len(pending),'outstanding host-sector cutouts',flush=True)
    return pending
if __name__=='__main__':
    guard=lock('source')
    queue=refresh()
    if '--fetch' in sys.argv:
        for i,((uid,q),p) in enumerate(queue.items()):
            if shutil.disk_usage('.').free<9_000_000_000:break
            try:check(json.loads(p.read_text()),q)
            except Exception as exc:
                print(utc(),uid,q,repr(exc),flush=True)
                time.sleep(180)
            if i%8==7:refresh()
        refresh()
