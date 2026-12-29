"""Offline only. Use --recompute for the cached pixel products."""
import sys, tempfile, runpy, contextlib, io, base64
import evidence as ev
from evidence import *
for name in ['inputs','peer_hashes']:
 files=json.loads((out/(name+'.json')).read_text())
 for k,h in files.items():assert sha((root/k).read_bytes())==h,k
 print(name,len(files))
def load(name):return json.loads((out/(name+'.json')).read_text())
a=load('assessment');r=load('robust');m=load('motion')['speeds'];w=load('replay')
assert w['bulk']['pass_list']==[e] and w['dense']['n']==3290
assert all(w[k]['max_abs_error']==0 for k in ['dense','bulk'])
assert len(load('injections'))==42 and a['peer_count']==81 and a['wide_overlap_max']==0
assert max(m,key=lambda k:m[k]['observed']['fraction_ss'])=='0'
assert m['1']['paired']['vx']==1 and 73<m['1']['paired']['flux']<76
assert all(load('external')[k]['flag']=='# Flag: -1' for k in ('sky0','sky-0.45','sky0.45'))
if '--recompute' in sys.argv:
 for name,h in [('36',w['current_zip']),('9',r['sector9']['new_sha']),('wide',a['wide_zip'])]:
  assert sha((root/'cache'/(name+'.zip')).read_bytes())==h
 with tempfile.TemporaryDirectory() as tmp:
  ev.out=P(tmp)
  for script in ['replay','assess','signature','injections','robust','stability','dipole','motion']:
   with contextlib.redirect_stdout(io.StringIO()):runpy.run_path(str(out/(script+'.py')),run_name='__main__')
   print('ran',script,flush=True)
  files=list(P(tmp).glob('*.json'))
  assert len(files)==10,len(files)
  for f in files:assert json.loads(f.read_text())==json.loads((out/f.name).read_text()),f.name
  print('reproduced',len(files),'JSON products')
if '--report' in sys.argv:
 html=(out/'report.html').read_text()
 for name in ['time.svg','stamps.svg']:
  assert base64.b64encode((out/name).read_bytes()).decode() in html
 assert load('status')['report_sha256']==sha(html.encode())
 for k,h in load('checksums').items():assert sha((out/k).read_bytes())==h,k
print('OK')
