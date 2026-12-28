from evidence import *
import time,sys
def git(*a):return subprocess.check_output(['git',*a],text=True,cwd=root,timeout=60).strip()
if __name__=='__main__':
 assert git('branch','--show-current')=='vet-1261326' and git('remote','get-url','--push','origin')=='https://github.com/darshp848/tess-kilonova-search.git'
 r=read('followup/1261326/status.json');r.update(utc=utc(),phase=sys.argv[1],next=sys.argv[2])
 write('status.json',r)
 git('add','followup/1261326')
 assert all(p.startswith('followup/1261326/') for p in git('diff','--cached','--name-only',base).splitlines())
 git('commit','-m',sys.argv[1])
 target=git('rev-parse','HEAD');ref='refs/heads/vet-1261326'
 for delay in (0,10,30):
  time.sleep(delay)
  try:
   if git('ls-remote','origin',ref).split()[0]!=target:git('push','origin',target+':'+ref)
   if git('ls-remote','origin',ref).split()[0]==target:print('verified',target);break
  except subprocess.SubprocessError as exc:print(type(exc).__name__)
 else:raise RuntimeError('pending push')
