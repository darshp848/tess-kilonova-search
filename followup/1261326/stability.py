from injections import *
def run():
 t,f,ok,*_=get('wide');t=t[ok];f=f[ok]
 hit=np.flatnonzero(abs(t-p)<.125);assert len(hit)==36
 g=psf(.097,.214,.85)
 def stack(f):
  a=f-np.median(f,(1,2))[:,None,None]
  u,A=detect.bins(t,a)
  groups=hit.reshape(6,6)
  return np.r_[u,t[groups].mean(1)],np.concatenate([A,np.median(a[groups],axis=1)]).astype(float)
 tt,A=stack(f);u=tt[:-6];pre,before,delta=contrasts(u)
 _,B=stack(f+(75*shape(t-p)[:,None,None]*g).astype('f'))
 results=[]
 for omit in [None,(-8,11),(-5,-12),(-1,-10),(9,-10),(13,-16)]:
  raw=model(tt,A,omit=omit)[0]
  inj=model(tt,B,omit=omit)[0]
  y=stat(raw,0,0,g);diff=stat(inj-raw,0,0,g)
  ideal=detect.bins(t,75*shape(t-p))[1]
  results.append(dict(omit=omit,peak=delta(y[:-6]),fade=fading(u,y[:-6]),recovered=delta(diff[:-6])/delta(ideal),hourly=y[-6:].tolist(),hourly_delta=diff[-6:].tolist()))
  if omit is None:
   a=raw[-6:]-np.median(raw[:-6][pre],axis=0)
   grid=[]
   for x,y0 in product(range(-3,4),repeat=2):
    grid.append((x,y0,stat(a,x,y0)))
   peaks=[max([(float(z[i]),x,y0) for x,y0,z in grid]) for i in range(6)]
 print([(r['omit'],round(r['peak'],1),round(r['fade'],1),round(r['recovered'],2)) for r in results]);print(peaks)
 write('stability.json',dict(hourly_times=tt[-6:].tolist(),peaks=peaks,leave_one=results))
if __name__=='__main__':run()
