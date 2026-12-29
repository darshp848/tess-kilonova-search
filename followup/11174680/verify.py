"""Offline checks. No FITS or scientific packages required unless replaying upstream."""
from pathlib import Path
import json,csv,hashlib,zipfile,sys,re,base64
here=Path(__file__).resolve().parent
root=here.parents[1]
def read(p):return json.loads((here/p).read_text())
def rows(p):
    with (here/p).open() as f:return list(csv.DictReader(f))
def digest(b):return hashlib.sha256(b).hexdigest()
s=read('status.json')
assert s['id']==11174680 and s['event']['t']==2293.875
for name,h in s['inputs'].items():assert digest((root/name).read_bytes())==h,name
r=read('replay.json')
assert r['matched']==277 and r['bulk_delta']==r['max_abs_difference']==0
for name,sn in [('raw_bulk',9.132716),('raw_dense',14.929466)]:
    q,=r[name]
    assert (q['t'],q['dx'],q['dy'])==(2293.875,-1,-1) and abs(q['sn']-sn)<.00001
m=read('metrics.json')
assert m['peers']['threshold']==657 and m['peers']['ctrl_ids']==92
assert len(rows('frames.csv'))==1048 and len(rows('controls.csv'))==288
assert [v['n'] for v in m['windows'].values()]==[29,14,36,72,144,1004]
assert all(read('sensitivity.json')[k]['reduction']>.99 for k in ('slope','nearest','outer'))
assert float(rows('shift.csv')[0]['predict_hot'])<4
trial=rows('transfer.csv')
keys=['position','width','amplitude','window','method','mask']
assert len(trial)==len({tuple(a[k] for k in keys) for a in trial})==1248
for a in trial:
    assert abs(float(a['measured_increment'])/float(a['input_flux'])-float(a['throughput']))<1e-7
def through(method,mask,positions):
    return [float(a['throughput']) for a in trial if a['position'] in positions and a['window']=='rise' and a['method']==method and a['mask']==mask]
z=through('slope','none',['host','feature'])
assert len(z)==16 and .99<min(z)<.991 and 1.024<max(z)<1.025
assert .504<min(through('project_regression','aperture',['host']))<.505
assert [v['quiet'] for v in read('repeats.json').values()]==[84,83,107,86]
scores=[float(a['score']) for a in rows('optical_checks.csv') if a['position']=='host' and float(a['radius'])==4.5]
assert len(scores)==6 and 4.76<scores[0]<4.78 and 2.37<scores[1]<2.39 and max(scores[2:])<1.61
assert all(abs(v['photometry']['feature']['score'])<.5 for v in read('independent.json').values())
html=(here/'report.html').read_text()
images=re.findall('src="([^"]+)"',html)
assert len(images)==3 and '11174680' in html and s['base'] in html
for img,name in zip(images,['sequence','stamps','optical']):
    assert img.startswith('data:image/png;base64,') and base64.b64decode(img.split(',')[1],validate=True)==(here/(name+'.png')).read_bytes()
if '--cache' in sys.argv:
    for n in [36,9,89,100]:
        f=root/f'cache/target{n}.zip'
        d=read(f'product{n}.json')
        assert digest(f.read_bytes())==d['sha256']
        with zipfile.ZipFile(f) as zp:assert digest(zp.read(d['member']))==d['fits_sha256']
    for v in read('optical.json')+read('references.json'):
        assert digest((root/'cache'/(v['day']+'.fits')).read_bytes())==v['sha']
    assert digest((root/'cache/ztf').read_bytes())==read('ztf.json')['sha']
    print('Verified four TESS archives and members, six ZTF images and catalog')
print('Verified 11174680 event 0, pinned evidence, masks and transfer, repeat visits, optical comparisons and three inline figures')
