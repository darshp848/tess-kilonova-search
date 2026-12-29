"""Independent, relative ZTF comparison centered at the TESS positions."""
from baseline import *
from scipy.ndimage import map_coordinates
from scipy.signal import fftconvolve
from astropy.table import Table
bright=[161.98414102573,-17.20855298512]
positions={'host':[bulk['ra'],bulk['dec']],'feature':read('metrics.json')['positions']['rise']['radec'],
           'return':read('metrics.json')['positions']['return']['radec'],'star':bright}
Y,X=np.mgrid[-52:53,-52:53]
def frames(band,other=None):
    pair=[r for r in read('optical.json') if r['band']==band]
    if other is not None:pair[1]=other
    arrays=[];kernels=[];norm=[];seeing=[]
    for m in pair:
        file=cache/(m['day']+'.fits')
        assert sha(file.read_bytes())==m['sha']
        a,h=fits.getdata(file,header=True)
        w=WCS(h)
        if not arrays:
            origin=w.all_world2pix([positions['host']],0)[0]
            grid=w.all_pix2world(np.column_stack([X.ravel(),Y.ravel()])+origin,0)
            xy={k:w.all_world2pix([v],0)[0]-origin for k,v in positions.items()}
        pix=w.all_world2pix(grid,0)
        im=map_coordinates(a.astype(float),pix.T[::-1],order=3).reshape(X.shape)
        im-=np.nanmedian(im)
        u,v=np.rint(xy['star']).astype(int)
        kernel=im[v+45:v+60,u+45:u+60].copy()
        d=np.hypot(X-u,Y-v)
        kernel-=np.median(im[(d>7)&(d<10)])
        kernel[np.hypot(*np.mgrid[-7:8,-7:8])>6.5]=0
        norm.append(kernel.sum())
        kernels.append(kernel/kernel.sum())
        arrays.append(im/kernel.sum())
        seeing.append(h['SEEING'])
    post=fftconvolve(arrays[0],kernels[1],mode='same')
    before=fftconvolve(arrays[1],kernels[0],mode='same')
    return xy,post,before,kernels,norm,seeing
def measure(band):
    xy,post,before,kernels,norm,seeing=frames(band)
    z=post-before
    def ap(center,img):
        u,v=center;d=np.hypot(X-u,Y-v)
        return (img[d<4.5]-np.median(img[(d>=7)&(d<10)])).sum()
    # Empirical throughput at the measured stellar PSF
    cross=fftconvolve(*kernels,mode='full')
    u,v=np.unravel_index(cross.argmax(),cross.shape)
    inj=np.zeros_like(z)
    inj[52-u:81-u,52-v:81-v]=cross
    fraction=ap((0,0),inj)
    off=[(i,j) for i in range(-40,41,10) for j in range(-40,41,10)
         if min(np.linalg.norm(np.array([i,j])-k) for k in xy.values())>10]
    control=np.array([ap(pt,z) for pt in off])
    ref=np.median(control)
    scatter=mad(control)
    r=dict(seeing=seeing,star_counts=norm,ap_fraction=fraction,controls=len(off),control_median=ref,scatter=scatter,photometry={})
    for key,pos in xy.items():
        r['photometry'][key]=dict(xy=pos.tolist(),post=ap(pos,post),before=ap(pos,before),delta_star_units=(ap(pos,z)-ref)/fraction,
            score=(ap(pos,z)-ref)/scatter)
    r['control_range']=[min(control),max(control)]
    return r
if __name__=='__main__':
    save('independent.json',{band:measure(band) for band in ['zg','zr']})
