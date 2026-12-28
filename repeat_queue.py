"""Prioritize repeat photometry of open fields, one source worker with shared TESS slots."""
from repeats import check,lock,utc,P,json,time
import shutil,sys
def pending():
    seen=set()
    priority={'5083','11582694','1262522','1164866','11730539','1326579'}
    for p in sorted(P('vet').glob('*_diagnostics.json')):
        key=p.stem.removesuffix('_diagnostics')
        bits=key.split('_')
        if len(bits)!=4:continue
        sector,det,uid,j=bits
        if uid=='8901961':continue
        q=P(f'ledger/{sector}/{det}/{uid}.json')
        if not q.exists():continue
        src=json.loads(q.read_text())
        for i,s in enumerate(sorted(set(json.loads(p.read_text())['repeats'])-{int(sector)})):
            path=P(f'vet/recurrence/{uid}_{s}.json')
            if path.exists() or (uid,s) in seen:continue
            seen.add((uid,s))
            yield (i,uid not in priority,uid,s,src)
if __name__=='__main__':
    guard=lock('source')
    for _,_,uid,s,m in sorted(pending()):
        if sys.argv[1:] and uid not in sys.argv[1:]:continue
        if shutil.disk_usage('.').free<9_000_000_000:break
        try:check(m,s)
        except Exception as exc:
            print(utc(),uid,s,repr(exc),flush=True)
            time.sleep(180)
