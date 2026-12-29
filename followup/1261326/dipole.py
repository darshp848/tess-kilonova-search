"""Sensitivity to local redistribution of the extended scene."""
from injections import *
from scipy.ndimage import laplace
def run():
 t,f,ok,*_=get('wide');t=t[ok];f=f[ok]
 def process(f):
  u,A=detect.bins(t,f-np.median(f,axis=(1,2))[:,None,None])
  return u,A,model(u,A.astype(float))[0]
 u,A,v=process(f);ref=np.median(A[abs(u-p)>4],axis=0).astype(float)
 pre,before,delta=contrasts(u)
 # Joint plane, gradient and PSF fit with no free scaling of the entire galaxy.
 basis=np.stack([np.ones_like(X),X,Y,*np.gradient(ref),laplace(ref)],axis=-1)
 region=R<=4
 records=[]
 for x,y in [(0,0),(.097,.214),(1,1),(0,-1),(-1,-1)]:
  for s in [.65,.85,1.05]:
   g=psf(x,y,s);design=np.c_[basis[region],g[region]]
   operator=np.linalg.pinv(design)[-1]
   result=v[:,region]@operator
   vals=stat(v,x,y,g)
   inj=None
   if s==.85:
    truth=75*shape(t-p)
    _,_,b=process(f+(truth[:,None,None]*g).astype('f'))
    transmitted=(b-v)[:,region]@operator
    inj=delta(transmitted)/delta(detect.bins(t,truth)[1])
   row=dict(x=x,y=y,sigma=s,peak=delta(result),fade=fading(u,result),original=delta(vals),transmission=inj,earlier=result[u==2281.875][0]-np.median(result[pre]),series=np.round(result,2).tolist())
   records.append(row)
   if s==.85:print(x,y,list(np.round([row[k] for k in ('peak','fade','original','transmission','earlier')],2)))
 write('dipole.json',records)
if __name__=='__main__':run()
