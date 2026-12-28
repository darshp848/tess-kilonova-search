from evidence import *
import sys, zipfile
sys.path.insert(0,str(root))
import detect
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from astropy.time import Time
p=e['t']
def get(name='36'):
 with fits.open(root/f'cache/{name}.zip') as h:
  a=h[1].data
  xy=WCS(h[2].header).celestial.all_world2pix([[d['ra'],d['dec']]],0)[0]
  x,y=np.rint(xy).astype(int)
  assert x==y==a['FLUX'].shape[1]//2 and h[0].header['SECTOR']==36 and h[0].header['CAMERA']==h[0].header['CCD']==1
  f=a['FLUX'].astype('f')
  t=a['TIME'].astype(float)
  ok=(a['QUALITY']==0)&np.isfinite(f).all((1,2))&np.isfinite(t)
  assert np.all(np.diff(t)>0)
  return t,f,ok,a['TIMECORR'].astype(float),xy
def compare(t,f,z):
 result,diff,u,b=detect.score(t,f)
 assert np.array_equal(u,z['bins'])
 delta=float(np.max(abs(b-np.array(z['apertures']))))
 print('pass',detect.passed(result),'max error',delta)
 assert delta<.002
 return dict(pass_list=detect.passed(result),n=len(t),bins=len(u),max_abs_error=delta,apertures=int(b.size),cube_sha=sha(f.tobytes()))
if __name__=='__main__':
 t,f,ok,c,xy=get()
 a=f[:,2:-2,2:-2]
 with (root/'ledger/36/1-1/frames.csv').open() as file:frames=list(csv.DictReader(file))
 ix=np.array([np.argmin(abs(t-float(r['t']))) for r in frames])
 assert np.max(abs(t[ix]-np.array([float(r['t']) for r in frames])))<.00001
 assert np.array_equal(ok[ix],[int(r['q'])==0 for r in frames])
 ix=ix[ok[ix]]
 m=compare(t[ix],a[ix],d)
 n=compare(t[ok],a[ok],dense)
 z=root/'cache/36.zip'
 with zipfile.ZipFile(z) as q: unpacked=sha(q.read(q.namelist()[0]))
 r=dict(expected_zip=dense['sha256'],current_zip=sha(z.read_bytes()),fits=unpacked,xy=xy.tolist(),bulk=m,dense=n,utc_peak=Time(2457000+p-np.interp(p,t,c),format='jd',scale='tdb').utc.isot)
 write('replay.json',r);print(r)
