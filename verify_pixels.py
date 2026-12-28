"""Recompute all full-cadence results from reduced local cache before rotation."""
from pixel_cache import P,restore,location,json
from calibration import score
from archive import lock,utc
import sys

def verify(pending=False):
    guard=lock('verify-pixels')
    n=0
    for path in sorted(P('vet').glob('*_dense.json')):
        s,d,k=path.stem.removesuffix('_dense').split('_')
        m=json.loads(P(f'ledger/{s}/{d}/{k}.json').read_text())
        args=m['ra'],m['dec'],int(s)
        if not location(*args).exists():continue
        # Every rotation requires a verified original and a bit-identical reduced file.
        # Replays of previously rotated data remain available in default mode.
        if pending and not P(f'cache/{s}_{args[0]}_{args[1]}_21.zip').is_file():continue
        t,a,xy,h=restore(*args)
        r,_,u,b=score(t,a)
        v=json.loads(path.read_text())
        assert v['sha256']==h['sha256'] and json.loads(json.dumps(r))==v['results'] and u.tolist()==v['bins'] and b.tolist()==v['apertures'],str(path)
        n+=1
        print(utc(),n,path,h['sha256'],flush=True)
if __name__=='__main__':verify('--pending' in sys.argv)
