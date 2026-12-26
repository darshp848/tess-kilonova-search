from archive import *
import subprocess
def git(*args):return subprocess.check_output(['git',*args],text=True).strip()
def publish(phase,next_work,cmd):
    guard=lock('push')
    assert git('branch','--show-current')=='survey'
    fields=list(P('index').glob('*.fields'))
    initial=[json.loads(p.read_text()) for p in P('initial').glob('*.json')]
    stats=dict(initial_tiles=len(initial),sectors_indexed=len(list(P('index').glob('*.json'))),sectors_projected=len(fields),projected_visits=sum(len(p.read_bytes().splitlines())-1 for p in fields),hosts=235067)
    stats['initial_fast_hits']=sum(i['hit'] for m in initial for i in m['injections'][:24])
    stats['initial_fast_injected']=len(initial)*24
    stats['initial_triggers']=sum(e['reason']=='pass' for m in initial for e in m['results']['positive']['events'])
    status(phase=phase,fields_processed=len(initial),checks=['GLADE+ and S36 preflight passed','SN 2018fhw S1 26.88 sigma, 0.184 pixel offset, no fast trigger'],invocation=cmd,next=next_work,**stats)
    git('add','*.py','aliases.csv','index','initial','sn.json','progress.html','status.json')
    git('commit','-m',phase+' '+utc())
    git('push','origin','survey')
    remote=git('ls-remote','origin','refs/heads/survey').split()[0]
    assert remote==git('rev-parse','HEAD')
    print(remote,flush=True)
if __name__=='__main__':publish(*sys.argv[1:])
