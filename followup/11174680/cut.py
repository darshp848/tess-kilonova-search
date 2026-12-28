"""One small target at a time. No survey imports or worker."""
from pathlib import Path as P
import datetime,hashlib,json,zipfile,time,email.utils,fcntl
import requests
root=P(__file__).resolve().parents[2]
out=P(__file__).resolve().parent
cache=root/'cache'
cache.mkdir(exist_ok=True)
def read(p):return json.loads(P(p).read_text())
def sha(b):return hashlib.sha256(b).hexdigest()
def save(name,d):
    p=out/name
    tmp=p.with_suffix('.tmp')
    tmp.write_text(json.dumps(d,indent=1,allow_nan=False,default=lambda x:x.item())+'\n')
    tmp.replace(p)
def utc():return datetime.datetime.now(datetime.timezone.utc).isoformat()
prefix=root/'vet/36_1-1_11174680'
def vet(t):return read(str(prefix)+t+'.json')
dense=vet('_dense')
def path(s):return cache/f'target{s}.zip'
def fetch(s):
    n=21 if s==36 else 11
    url=f'https://mast.stsci.edu/tesscut/api/v0.1/astrocut?ra=161.981832&dec=-17.215711&x={n}&y={n}&sector={s}'
    if s==36:assert url==dense['url']
    p=path(s)
    if p.exists():return
    with open(cache/'request.lock','w') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        for attempt in range(3):
            delay=8*2**attempt
            try:
                r=requests.get(url,timeout=(10,90))
                val=r.headers.get('Retry-After')
                if val:delay=max(delay,int(val) if val.isdigit() else email.utils.parsedate_to_datetime(val).timestamp()-time.time())
                r.raise_for_status()
                tmp=p.with_suffix('.tmp')
                tmp.write_bytes(r.content)
                with zipfile.ZipFile(tmp) as z:
                    assert z.testzip() is None
                    name,=[v for v in z.namelist() if v.endswith('.fits')]
                    d=dict(url=url,utc=utc(),sha256=sha(r.content),member=name,fits_sha256=sha(z.read(name)),bytes=len(r.content))
                tmp.replace(p)
                save(f'product{s}.json',d)
                print(d,flush=True)
                return
            except Exception as exc:
                with open(out/'attempts.txt','a') as f:print(utc(),url,repr(exc)[:180],file=f)
                if attempt==2 or isinstance(exc,requests.HTTPError) and exc.response.status_code in (400,403,404):raise
                time.sleep(delay)
if __name__=='__main__':fetch(36)
