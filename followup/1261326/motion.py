"""Six hourly stacks. Compare positive constant-flux tracks with stationary fits."""
from scene import *
from scipy.ndimage import laplace

def run():
 t,f,ok,*_=get('wide')
 t,f=t[ok],f[ok]
 groups=np.flatnonzero(abs(t-p)<.125).reshape(6,6)
 h=(t[groups].mean(1)-p)*24
 def reduce(f):
  a=f-np.median(f,(1,2))[:,None,None]
  u,A=detect.bins(t,a)
  r=model(np.r_[u,p+h/24],np.concatenate([A,np.median(a[groups],axis=1)]).astype(float))[0]
  return np.median(A[abs(u-p)>4],0).astype(float),r[-6:]-np.median(r[:-6][contrasts(u)[0]],0)
 ref,D=reduce(f)
 region=R<=6
 b=np.stack([np.ones_like(X),X,Y,*np.gradient(ref),laplace(ref)],-1)[region]
 proj=np.eye(len(b))-b@np.linalg.pinv(b)
 raw=D[:,region]@proj
 synthetic=f.copy()
 for i in groups.ravel():
  synthetic[i]+=75*psf((t[i]-p)*24,.0)
 injected=reduce(synthetic)[1][:,region]@proj
 output={}
 for speed in [0,.25,.5,1,1.5]:
  candidates=[]
  for x,y,k in product(range(-1,2),range(-1,2),range(16 if speed else 1)):
   vx,vy=speed*np.array([np.cos(k*np.pi/8),np.sin(k*np.pi/8)])
   g=np.array([psf(x+vx*j,y+vy*j)[region] for j in h])@proj
   norm=np.sum(g*g)
   candidates.append((x,y,vx,vy,g,norm))
  row={}
  for name,data in [('observed',raw),('injected',injected),('paired',injected-raw)]:
   scores=[]
   for x,y,vx,vy,g,norm in candidates:
    flux=max(0.,np.sum(data*g)/norm)
    scores.append((flux**2*norm/np.sum(data**2),flux,x,y,vx,vy))
   best=max(scores)
   row[name]=dict(zip(['fraction_ss','flux','x','y','vx','vy'],best))
  output[str(speed)]=row
  print(speed,[(k,round(v['fraction_ss'],4),round(v['flux'],1),round(v['vx'],2),round(v['vy'],2)) for k,v in row.items()])
 write('motion.json',dict(hours=h.tolist(),speeds=output))
if __name__=='__main__':run()
