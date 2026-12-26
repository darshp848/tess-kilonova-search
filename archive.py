from checkpoint import *
import hashlib,re,requests,time,fcntl,email.utils
def lock(name):
    f=open('scratch/'+name+'.lock','a')
    fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
    return f
def sha(b):return hashlib.sha256(b).hexdigest()
def connection_slot(url):
    from urllib.parse import urlparse
    host=urlparse(url).hostname
    key="tess" if host in ("stpubdata.s3.amazonaws.com","mast.stsci.edu","archive.stsci.edu") else host
    while True:
        for i in range(2):
            try:return lock(f"fetch-{key}-{i}")
            except BlockingIOError:pass
        time.sleep(.2)
def get(url,limit=50000000,span=None):
    # Slow queries should not hold the whole catalog queue through four timeouts.
    irsa=url.startswith('https://irsa.ipac.caltech.edu/cgi-bin/ZTF/')
    attempts=1 if irsa else 4
    for i in range(attempts):
        delay=5*3**i
        try:
            with connection_slot(url), requests.get(url,headers={'Range':f'bytes=0-{span-1}'} if span else {},timeout=(15,300 if irsa else 120),stream=True) as r:
                a=r.headers.get('Retry-After')
                if a:delay=max(delay,int(a) if a.isdigit() else email.utils.parsedate_to_datetime(a).timestamp()-time.time())
                r.raise_for_status()
                b=bytearray()
                for c in r.iter_content(131072):
                    b.extend(c)
                    if len(b)>limit:raise ValueError('size limit')
                if span and (len(b)!=span or not r.headers.get('Content-Range','').startswith(f'bytes 0-{span-1}/')):raise ValueError('range mismatch')
                return bytes(b)
        except Exception as e:
            print(utc(),url,repr(e),flush=True)
            if i==attempts-1:
                if irsa and delay>5:time.sleep(delay)
                raise
            time.sleep(delay)
def save(p,b):
    t=P(str(p)+'.part')
    t.write_bytes(b)
    t.replace(p)
def cut(ra,dec,s,n):
    u=f'https://mast.stsci.edu/tesscut/api/v0.1/astrocut?ra={ra}&dec={dec}&x={n}&y={n}&sector={s}'
    p=P(f'cache/{s}_{ra}_{dec}_{n}.zip')
    if not p.exists():save(p,get(u,300000000))
    return p,u
if __name__=='__main__':
    guard=lock('sn')
    print(cut(64.525621,-63.615744,1,21))
