from archive import *
import subprocess
def git(*args):return subprocess.check_output(['git',*args],text=True).strip()
def publish(phase,next_work,cmd):
    guard=lock('push')
    assert git('branch','--show-current')=='survey'
    prepare(phase,next_work,cmd)
    git('commit','-m',phase+' '+utc())
    git('push','origin','survey')
    remote=git('ls-remote','origin','refs/heads/survey').split()[0]
    assert remote==git('rev-parse','HEAD')
    print(remote,flush=True)

def prepare(phase,next_work,cmd,git=git):
    fields=list(P('index').glob('*.fields'))
    initial=[json.loads(p.read_text()) for p in P('initial').glob('*.json')]
    stats=dict(initial_tiles=len(initial),sectors_indexed=len(list(P('index').glob('*.json'))),sectors_projected=len(fields),projected_visits=sum(len(p.read_bytes().splitlines())-1 for p in fields),hosts=235067)
    stats['initial_fast_hits']=sum(i['hit'] for m in initial for i in m['injections'][:24])
    stats['initial_fast_injected']=len(initial)*24
    stats['initial_triggers']=sum(e['reason']=='pass' for m in initial for e in m['results']['positive']['events'])
    done=[json.loads(p.read_text()) for p in P("ledger").glob("*/*/done.json")]
    from health import health
    stats["health"]=health(done)
    stats["bulk"]={key:sum(x[key] for x in done) for key in ["searched","edge","coverage","development","positive","reverse","negative","displaced","trials","reverse_trials"]}
    stats["detectors_complete"]=len(done)
    stats["staged_frames"]={p.name:len(list(p.glob("*.fits.json"))) for p in P("cache").glob("*_*") if p.is_dir() and not (p/"ready").exists()}
    from vet_status import collect
    stats["followup"]=collect()
    from validation import summarize
    summarize()
    if done:stats["provisional"]="Superseded by complete ranges for detector 33 4-3" if P("ledger/33/4-3/done.json").exists() else json.loads(P("partial/33/4-3/provisional.json").read_text())
    stats["error_log"]=P("failures.txt").read_text()[-500:] if P("failures.txt").exists() else ""
    status(phase=phase,fields_processed=len(initial)+stats['bulk']['searched'],checks=['GLADE+ and S36 preflight passed','SN 2018fhw S1 26.88 sigma, 0.184 pixel offset, no fast trigger'],invocation=cmd,next=next_work,**stats)
    git('add','*.py','aliases.csv','index','initial','sn.json','notes.html','overlap.csv','ledger','batches.csv','progress.html','status.json')
    if P("manifest.csv").exists():git("add","manifest.csv","hosts.csv")
    git("add","validation.csv","initial_controls.json","vet")
    if P('failures.txt').exists():git('add','failures.txt')
if __name__=='__main__':publish(*sys.argv[1:])
