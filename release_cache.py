"""Release only reproducible recurrence cutouts after verifying remote evidence."""
from publish import git
from archive import lock,sha,P,json,utc
from urllib.parse import urlparse,parse_qs
def release():
    guard=lock('source')
    push=lock('push')
    head=git('rev-parse','HEAD')
    assert head==git('ls-remote','origin','refs/heads/survey').split()[0]
    total=0
    for name in git('ls-tree','-r','--name-only',head,'vet/recurrence').splitlines():
        if not name.endswith('.json'):continue
        rec=json.loads(git('show',head+':'+name))
        if not rec.get('sha') or not rec.get('url'):continue
        q=parse_qs(urlparse(rec['url']).query)
        if q.get('x')!=['11'] or q.get('y')!=['11']:continue
        p=P(f"cache/{int(q['sector'][0])}_{float(q['ra'][0])}_{float(q['dec'][0])}_11.zip")
        if p.is_file() and not p.is_symlink() and sha(p.read_bytes())==rec['sha']:
            total+=p.stat().st_size
            print(utc(),head,name,p,rec['sha'],flush=True)
            p.unlink()
    print(utc(),'bytes released',total)
if __name__=='__main__':release()
