"""Verify preserved pixel inputs before rotating post-resume staging data."""
from archive import P,lock,json,sha,utc
from acquisition.outbox import git
from pixel_cache import location,restore
from calibration import read
import numpy as np,hashlib,sys,shutil
from datetime import datetime

def blobs(tip):
    return {line.split('\t')[1]:line.split()[2] for line in git('ls-tree','-r',tip,'vet','ledger').splitlines()}

def same(path,tree):
    p=P(path)
    if not p.is_file() or str(p) not in tree:return False
    body=p.read_bytes()
    return hashlib.sha1(f'blob {len(body)}\0'.encode()+body).hexdigest()==tree[str(p)]

def prepare(key,tree,old,since,write=False):
    s,d,k=key.split('_')
    path=P(f'ledger/{s}/{d}/{k}.json')
    file=P(f'vet/{key}_dense.json')
    if str(file) in old or str(path) in old or not same(file,tree) or not same(path,tree):return 0
    if not all(same(f'vet/{key}_{name}.json',tree) for name in ['geometry','motion']):return 0
    m=json.loads(path.read_text())
    meta=json.loads(file.read_text())
    if "member" in meta:return 0
    r,dec=m['ra'],m['dec']
    src=P(f'cache/{s}_{r}_{dec}_21.zip')
    if src.is_symlink() or not src.is_file() or src.stat().st_mtime<=since:return 0
    for j in range(len(m['events'])):
        ev=f'vet/{key}_{j}'
        for suffix in ['_pointing.json','_diagnostics.json','_compact.json','.html']:
            if not same(ev+suffix,tree):return 0
        morph=f"vet/{s}_{d}_{str(j)+'_' if j else ''}{k}_morphology.json"
        if not same(morph,tree):return 0
        case=ev+'.json'
        if case not in tree or not json.loads(git('show',tip+':'+case)).get('assessment'):return 0
    geometry=json.loads(P(f'vet/{key}_geometry.json').read_text())
    if geometry['sha256']!=meta['sha256'] or sha(src.read_bytes())!=meta['sha256']:return 0
    args=r,dec,int(s)
    dst=location(*args)
    if dst.is_symlink():return 0
    if shutil.disk_usage('.').free<1_000_000_000:raise RuntimeError('insufficient temporary space')
    t,a,xy,h=read(*args)
    assert h['sha256']==meta['sha256'] and h['good']==meta['good']
    if not dst.exists():
        tmp=dst.with_suffix('.tmp.npz')
        np.savez_compressed(tmp,time=t,pixels=a,offset=xy,meta=json.dumps(h))
        tmp.replace(dst)
    u,b,off,stored=restore(*args)
    assert stored==h and all(v.dtype==w.dtype and v.tobytes()==w.tobytes() for v,w in ((t,u),(a,b),(xy,off)))
    delta=src.stat().st_size-dst.stat().st_size
    if write and delta>0:
        assert file in verified and verified[file]==h['sha256']
        assert sha(src.read_bytes())==stored['sha256']
        print(utc(),tip,key,src,stored['sha256'],dst,sha(dst.read_bytes()),delta,flush=True)
        src.unlink()
    return delta

if __name__=='__main__':
    guard=lock('follow')
    motion=lock('native-motion')
    before='2dcd4dc7c4e6024c9a7be269d1e96cef4ab70d21'
    tip=json.loads(P('scratch/checkpoints.json').read_text())['verified']
    git('merge-base','--is-ancestor',before,tip)
    git('merge-base','--is-ancestor',tip,'HEAD')
    since=datetime.fromisoformat(json.loads(git('show',before+':status.json'))['pause_utc']).timestamp()
    tree,old=blobs(tip),blobs(before)
    verified={}
    if '--rotate' in sys.argv:
        log=P('scratch/verify-pixels-next.log' if '--next' in sys.argv else 'scratch/verify-pixels.log')
        for line in log.read_text().splitlines():
            date,n,file,digest=line.split()
            verified[P(file)]=digest
        assert verified
    keys=[arg for arg in sys.argv[1:] if not arg.startswith('--')]
    print(utc(),tip,sum(prepare(key,tree,old,since,'--rotate' in sys.argv) for key in keys),flush=True)
