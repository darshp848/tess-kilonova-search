from review import *
import traceback,shutil
from dossier import render
groups=[{'Gaia','VSX','ASASSN','AGN','GraceDB'},{'SkyBoT'},{'ZTF'}]
required=set.union(*groups)
def unresolved(p):
    f=json.loads(p.read_text())
    prefix=f'{p.parent.parent.name}_{p.parent.name}_{p.stem}'
    if not P(f'vet/{prefix}_dense.json').exists():return True
    for j in range(len(f['events'])):
        path=P(f'vet/{prefix}_{j}.json')
        if not path.exists():return True
        m=json.loads(path.read_text())
        if required-m['checks'].keys():return True
        for k,v in m['checks'].items():
            if 'unavailable' in v and (k!='SkyBoT' or '503' in v['unavailable'] or 'timed out' in v['unavailable']):return True
    return False
if __name__=='__main__':
    guard=lock('vet')
    last_ztf={}
    while True:
        pending=[]
        for p in sorted(P('ledger').glob('*/*/[0-9]*.json')):
            if not (p.parent/'done.json').exists():continue
            if not P(f'vet/{p.parent.parent.name}_{p.parent.name}_{p.stem}_0.html').exists():
                review(p)
                render(p)
            if unresolved(p):pending.append(p)
        if not pending:break
        for group in [None,*groups]:
            queue=sorted(pending,key=lambda p:last_ztf.get(p,0)) if group=={'ZTF'} else pending
            for p in queue:
                if group=={'ZTF'}:last_ztf[p]=time.monotonic()
                try:
                    if group is None:
                        # Preserve working space for detector staging and lossless cache conversion.
                        # Outstanding cutouts remain in the next pass even when catalog checks succeed.
                        if shutil.disk_usage('.').free<9_000_000_000:
                            print(utc(),'deferring full cadence for disk reserve',p,flush=True)
                            break
                        dense_check(p)
                    else:catalog_check(p,group)
                except Exception:traceback.print_exc()
        if any(unresolved(p) for p in pending):time.sleep(300)
