"""Audit new detector ledgers, perform follow-up on new triggers, and stop if coordinator exits."""
from run import active,lock,start,time,P
from audit import check_batch
from review import review
from dossier import render
from ztf import summarize
import json
def main():
    guard=lock('track')
    seen=set()
    job=None
    pending=False
    while True:
        for f in sorted(P('ledger').glob('*/*/done.json')):
            if f in seen:continue
            stats=check_batch(f.parent)
            for p in f.parent.glob('[0-9]*.json'):
                review(p)
                render(p)
                if not P(f'vet/{p.parent.parent.name}_{p.parent.name}_{p.stem}_dense.json').exists():pending=True
            print(stats,flush=True)
            seen.add(f)
        if pending and not active("vet"):
            job=start("retry_review")
            pending=False
        if job is not None and job.poll() is not None:
            for path in P('vet').glob('*_[0-9].json'):summarize(path)
            job=None
        if not active('run') and not pending:break
        time.sleep(30)
if __name__=='__main__':main()
