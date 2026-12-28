"""Apply release_cache policy only to new repeat cutouts with durable verified records."""
from archive import P,lock,sha,json,utc
from acquisition.outbox import git
from urllib.parse import urlparse,parse_qs
from datetime import datetime
import sys
def release(write=False):
    guard=lock('source')
    journal=json.loads(P('scratch/checkpoints.json').read_text())
    tip=journal['verified']
    before='2dcd4dc7c4e6024c9a7be269d1e96cef4ab70d21'
    git('merge-base','--is-ancestor',before,tip)
    git('merge-base','--is-ancestor',tip,'HEAD')
    start=datetime.fromisoformat(json.loads(git('show',before+':status.json'))['pause_utc']).timestamp()
    old=set(git('ls-tree','-r','--name-only',before,'vet/recurrence').splitlines())
    total=count=0
    for name in git('ls-tree','-r','--name-only',tip,'vet/recurrence').splitlines():
        if name in old or not name.endswith('.json'):continue
        rec=json.loads(git('show',tip+':'+name))
        if not all(k in rec for k in ('sha','url','stamp','bins','flux','sector','gid','peak','mad')):continue
        if rec!=json.loads(P(name).read_text()) or len(rec['bins'])!=len(rec['flux']):continue
        url=urlparse(rec['url'])
        q=parse_qs(url.query)
        if url.hostname!='mast.stsci.edu' or q.get('x')!=['11'] or q.get('y')!=['11']:continue
        if int(q['sector'][0])!=rec['sector']:continue
        p=P(f"cache/{rec['sector']}_{float(q['ra'][0])}_{float(q['dec'][0])}_11.zip")
        if p.is_symlink() or not p.is_file() or p.stat().st_mtime<=start:continue
        if sha(p.read_bytes())!=rec['sha']:continue
        count+=1
        total+=p.stat().st_size
        if write:
            print(utc(),tip,name,p,rec['sha'],flush=True)
            p.unlink()
    print(utc(),tip,count,total,'released' if write else 'eligible',flush=True)
if __name__=='__main__':release(sys.argv[1:]==['--release'])
