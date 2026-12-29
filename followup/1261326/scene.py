from replay import *
from scipy.ndimage import shift
from scipy.stats import spearmanr
from itertools import product
Y,X=np.mgrid[-22:23,-22:23];R=np.maximum(abs(X),abs(Y))
mad=detect.mad
def cube():
 t,f,ok,c,xy=get('wide');a=get()
 assert np.array_equal(f[:,12:-12,12:-12],a[1]) and np.array_equal(t,a[0]) and np.array_equal(ok,a[2])
 t=t[ok];f=f[ok];sky=np.median(f,axis=(1,2));u,A=detect.bins(t,f-sky[:,None,None])
 return u,A.astype(float),detect.bins(t,sky)[1]
def contrasts(u):
 pre=(u>=p-3)&(u<=p-.75)
 before=(u>=p-3)&(u<2293)
 def delta(v):return v[u==p][0]-np.median(v[pre],0)
 return pre,before,delta
def model(u,A,style='kernel',cx=0,cy=0,omit=None):
 # Build the reference far from the event. Separate additive illumination and PSF changes.
 ref=np.median(A[abs(u-p)>4],axis=0)
 D=A-ref
 y,x=Y/20,X/20
 design=[np.ones_like(x),x,y,x*x,y*y,x*y]
 if style=='kernel':
  for i,j in product(range(-2,3),repeat=2):
   design.append(np.roll(ref,(i,j),axis=(0,1)))
 elif style=='shift':
  design.extend(np.gradient(ref))
 elif style=='scale':
  design.extend([*np.gradient(ref),ref])
 mask=(R<=20)&(np.maximum(abs(X-cx),abs(Y-cy))>5)
 if omit is not None:mask &= np.maximum(abs(X-omit[0]),abs(Y-omit[1]))>4
 B=np.stack(design,axis=-1)
 W=1/np.sqrt(1+np.maximum(ref,0)/90)
 mat=B[mask]*W[mask,None]
 inv=np.linalg.pinv(mat,rcond=1e-6)
 z=D[:,mask]*W[mask]
 beta=z@inv.T
 for _ in range(3):
  v=z-beta@mat.T;lim=np.maximum(.4,3.5*mad(v,1))[:,None]
  beta+=np.clip(v,-lim,lim)@inv.T
 return D-(beta@B.reshape(-1,len(design)).T).reshape(D.shape),beta
def psf(x=0,y=0,s=.85):
 g=np.exp(-.5*((X-x)**2+(Y-y)**2)/s**2)
 return g/g.sum()
def stat(v,x,y,g=None):
 # Local plane projected out. All weights are fixed before fitting the time series.
 if g is None:g=psf(x,y)
 sel=np.maximum(abs(X-round(x)),abs(Y-round(y)))<=4
 B=np.stack([np.ones_like(X),X,Y],-1)[sel];w=g[sel];w=w-B@np.linalg.lstsq(B,w,rcond=None)[0]
 return v[:,sel]@w/(w@w)
def aperture(v,x,y,n=1):return v[:,np.maximum(abs(X-x),abs(Y-y))<=n].sum(1)
def basic():
 u,A,sky=cube();pre,before,delta=contrasts(u)
 print('pre',u[pre])
 for style in ('plain','shift','scale','kernel'):
  v,b=model(u,A,style)
  print(style,'ap00 ap11 ap61 box5 box7 PSF0 PSF11 off')
  print(np.round([delta(a) for a in [aperture(v,0,0),aperture(v,1,1),aperture(v,6,1),aperture(v,0,0,2),aperture(v,0,0,3),stat(v,0,0),stat(v,1,1),stat(v,6,1)]],1))
  print(np.round(delta(v)[20:25,20:25],1))
 if True:
  print('t sky a00 a11 a61 s00 s11 krnl')
  for j in np.where((u>2291)&(u<2298)|(u<2283))[0]:
   print(u[j],round(sky[j]),*np.round([a[j] for a in [aperture(v,0,0),aperture(v,1,1),aperture(v,6,1),stat(v,0,0),stat(v,1,1),b[:,6:].sum(1)]],1))
if __name__=='__main__':basic()
