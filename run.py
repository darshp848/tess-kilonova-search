from batch import *
from publish import publish
import os,subprocess,traceback
from coverage import overlap
from audit import check_batch
from manifest import freeze
cmd='OPENBLAS_NUM_THREADS=1 .venv/bin/python run.py >>scratch/run.log 2>&1'
def active(name):
    try:
        guard=lock(name)
        guard.close()
        return False
    except BlockingIOError:return True
def start(name,*args):
    with open(f'scratch/{name}.log','a') as log:
        return subprocess.Popen([sys.executable,'-u',name+'.py',*map(str,args)],stdout=log,stderr=log)
def audit():
    rows=[]
    for p in sorted(P('ledger').glob('*/*/done.json')):
        rows.append(json.loads(p.read_text()))
    atomic('batches.csv',pd.DataFrame(rows).to_csv(index=False))
def legacy_checkpoint(phase,work):
    audit()
    for delay in (0,10,30,90):
        time.sleep(delay)
        try:
            publish(phase,work,cmd)
            return time.monotonic()
        except Exception:traceback.print_exc()
    print(utc(),"Remote unavailable, local checkpoint retained for retry",flush=True)
    return time.monotonic()-240
def main():
    guard=lock('run')
    if os.environ.get("ASTRA_OUTBOX") == "1":
        from acquisition.outbox import Outbox
        with Outbox() as box:
            return coordinate(box)
    if P("scratch/checkpoints.json").exists():
        state = json.loads(P("scratch/checkpoints.json").read_text())
        if state["queue"] or state.get("intent"):
            raise RuntimeError("pending checkpoints require ASTRA_OUTBOX=1")
    return coordinate(None)

def coordinate(box):
    def checkpoint(phase, work, batch=None):
        if box is None:
            return legacy_checkpoint(phase, work)
        from publish import prepare
        from acquisition.outbox import git
        audit()
        box.checkpoint(phase, lambda: prepare(phase, work, "ASTRA_OUTBOX=1 " + cmd, git), batch)
        return time.monotonic()

    P('ledger').mkdir(exist_ok=True)
    if not P('cache/catalog.csv.gz').exists():catalog()
    a=pd.read_csv('cache/catalog.csv.gz')
    if not active('inventory') and any(not P(f'index/{s}.json').exists() for s in order):start('inventory')
    last=0
    attempt = box.attempts() if box else {}
    if box:
        box.tick("resuming")
        if box.state.get("intent"):
            item = box.state["intent"]
            checkpoint(item["phase"], "Resume interrupted local checkpoint", item["batch"])
    def due():
        return box.due() if box else time.monotonic()-last>=420

    current=None
    last_inv=time.monotonic()
    while True:
        if box:
            box.tick(f"detector {current}" if current else "selecting detector")
            if box.due() and not (box.state["queue"] and box.state["queue"][-1]["phase"] == "Detector queues exhausted"):
                last=checkpoint("Detector queue active", "Continue detector queue")
        if not active('inventory') and time.monotonic()-last_inv>1800 and len(list(P('index').glob('*.json')))<len(order):
            last_inv=time.monotonic()
            start('inventory')
        updated=False
        for s in order:
            if P(f'index/{s}.json').exists() and (not P(f'index/{s}.fields').exists() or not P(f'cache/map{s}.csv.gz').exists()):
                if not P(f'cache/map{s}.csv.gz').exists() and not all(P('cache/'+r['name']+'.hdr').exists() for r in json.loads(P(f'index/{s}.json').read_text())['detectors'].values() if r['count']):
                    if active('inventory') or active('stage'):continue
                    inventory(s)
                project(s,a)
                updated=True
        if updated:overlap()
        if len(list(P('index').glob('*.fields')))==len(order) and not P('manifest.csv').exists():
            freeze()
            last=checkpoint('All sector projections frozen','Continue science and resolve any uncovered fields')
        if current is None:
            for s in order:
                if not P(f'cache/map{s}.csv.gz').exists():continue
                m=pd.read_csv(f'cache/map{s}.csv.gz')
                for k in m.det.unique():
                    if not P(f'ledger/{s}/{k}/done.json').exists() and attempt.get((s,k),0)<time.monotonic():
                        current=(s,k)
                        break
                if current:break
            if current is None:
                if active('inventory') or attempt:
                    time.sleep(15)
                    continue
                if box and box.state["queue"] and box.state["queue"][-1]["phase"] == "Detector queues exhausted":
                    return box.finish()
                checkpoint('Detector queues exhausted','Reconcile coverage, outstanding errors, vetting and reports')
                if box:box.finish()
                return
        s,k=current
        root=P(f'cache/{s}_{k}')
        if (root/'ready').exists():
            if not active('analyze'):
                print(utc(),'analyzing',current,flush=True)
                if box:box.tick(f"analyzing {s} {k}")
                with lock('analyze'):analyze(s,k)
                check_batch(P(f'ledger/{s}/{k}'))
                last=checkpoint(f'Sector {s} detector {k} analyzed','Review triggers and advance detector queue',f'{s}/{k}')
                attempt.pop(current,None)
                current=None
                if box is None and time.monotonic()-last<60:
                    for p in root.glob("*.fits.npy"):p.unlink()
                continue
        elif not active('stage'):
            if shutil.disk_usage('.').free<4000000000:raise RuntimeError('disk reserve')
            if not P(f'cache/s{s}').exists() and not active('inventory'):listing(s)
            proc=start('stage',s,k)
            while proc.poll() is None:
                if box:box.tick(f"staging {s} {k}")
                if not active("inventory") and time.monotonic()-last_inv>1800 and len(list(P("index").glob("*.json")))<len(order):
                    last_inv=time.monotonic()
                    start("inventory")
                if due():
                    last=checkpoint(f'Staging sector {s} detector {k}','Continue frame checks then analyze')
                time.sleep(5)
            if proc.returncode:
                if box:box.defer(s,k)
                attempt[current]=time.monotonic()+1800
                with open('failures.txt','a') as f:print(utc(),s,k,P('scratch/stage.log').read_text()[-800:],file=f)
                last=checkpoint('Detector acquisition deferred','Retry after backoff while processing other detectors')
                current=None
            continue
        if due():
            last=checkpoint(f'Staging sector {s} detector {k}','Continue frame checks then analyze')
        time.sleep(5)
if __name__=='__main__':main()
