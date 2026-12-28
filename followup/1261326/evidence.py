from pathlib import Path as P
import json,hashlib,csv,datetime,subprocess
base='effc30c7b7174c2440b7bdc7e65d49673acba518'
root=P(__file__).resolve().parents[2]
out=P(__file__).resolve().parent
def read(p):return json.loads((root/p).read_text())
def write(name,a):
 p=out/name;q=p.with_suffix('.tmp');q.write_text(json.dumps(a,indent=2,allow_nan=False)+'\n');q.replace(p)
def sha(b):return hashlib.sha256(b).hexdigest()
def utc():return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')
prefix='vet/36_1-1_1261326'
d=read('ledger/36/1-1/1261326.json')
e=d['events'][0];dense=read(prefix+'_dense.json');rec=read('vet/recurrence/1261326_9.json')
if __name__=='__main__':
 assert (d['id'],d['ra'],d['dec'],e['t'])==(1261326,167.876877,-18.289417,2294.875)
 assert read(prefix+'_0_compact.json')['dense_sha']==dense['sha256']
 paths=[*root.glob(prefix+'*'),root/'vet/individual.html',root/'vet/recurrence/1261326_9.json',root/'ledger/36/1-1/1261326.json',root/'ledger/36/1-1/frames.csv',root/'detect.py']
 hashes={}
 for p in paths:
  k=str(p.relative_to(root));b=p.read_bytes()
  assert b==subprocess.check_output(['git','show',base+':'+k],cwd=root)
  hashes[k]=sha(b)
 write('inputs.json',hashes)
 write('status.json',dict(utc=utc(),base=base,target=d['id'],ra=d['ra'],dec=d['dec'],event0=e,dense_rows=dense['good'],sector9_rows=rec['good'],source_sha=dense['sha256'],phase='Saved ledger and dense photometry read. Pinned files verified. Raw download hash not yet independently checked.',next='Reproduce score, test spatial and temporal common modes and injected source recovery.'))
