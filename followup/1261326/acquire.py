from evidence import *
import requests,time,fcntl,email.utils
cache=root/'cache';cache.mkdir(exist_ok=True)
def fetch(name,url):
 p=cache/name
 if p.exists():return p
 with (cache/'1261326.lock').open('a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX)
  gate=cache/'1261326.gate'
  for i in range(3):
   if gate.exists():time.sleep(max(0,float(gate.read_text())-time.time()))
   delay=15*3**i
   try:
    r=requests.get(url,timeout=(12,90))
    print(utc(),name,r.status_code,len(r.content),flush=True)
    h=r.headers.get('Retry-After')
    if h:
     try:delay=max(delay,int(h) if h.isdigit() else email.utils.parsedate_to_datetime(h).timestamp()-time.time())
     except (ValueError,TypeError):pass
    if r.status_code not in (429,500,502,503,504) and r.status_code>=400:raise ValueError(r.status_code)
    r.raise_for_status()
    if not r.content:raise requests.RequestException('empty body')
    gate.write_text(str(time.time()+4))
    tmp=p.with_suffix('.tmp');tmp.write_bytes(r.content);tmp.replace(p)
    return p
   except requests.RequestException as exc:
    gate.write_text(str(time.time()+delay))
    with (out/'failed.log.txt').open('a') as f:print(utc(),url,str(exc),delay,file=f)
    if i==2:raise
if __name__=='__main__':
 p=fetch('36.zip',dense['url']);print('archive',sha(p.read_bytes()),dense['sha256'])
