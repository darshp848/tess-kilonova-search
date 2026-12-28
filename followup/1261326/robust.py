from injections import *
from assess import contrast
def repeat():
 with fits.open(root/'cache/9.zip') as hd:
  a=hd[1].data
  x,y=np.rint(WCS(hd[2].header).all_world2pix([[d['ra'],d['dec']]],0)[0]).astype(int)
  f=a['FLUX'][:,y-4:y+5,x-4:x+5].astype('f')
  t=a['TIME'].astype(float);good=(a['QUALITY']==0)&np.isfinite(t)&np.isfinite(f).all((1,2))
  f=f[good];f-=np.median(f,axis=0)
  f-=np.median(f[:,[0,1,7,8],:],axis=1)[:,None,:]
  u,B=detect.bins(t[good],f)
  v=B[:,3:6,3:6].sum((1,2))
  assert np.array_equal(u,rec['bins']) and np.array_equal(v,rec['flux'])
  return dict(url=rec['url'],old_sha=rec['sha'],new_sha=sha((root/'cache/9.zip').read_bytes()),n=len(f),bins=len(v),peak=rec['peak'],mad=rec['mad'],min=float(v.min()),median=float(np.median(v)),max=float(v.max()))
def counterpart(u,c):
 first=(u>=2281.625)&(u<=2285.625)
 x=c[:,8];z=c[:,17]
 m,b=np.polyfit(z[first],x[first],1)
 pred=m*z+b
 slopes=[np.polyfit(z[first&(u!=q)],x[first&(u!=q)],1)[0] for q in u[first]]
 pre,before,delta=contrasts(u)
 return dict(n=int(first.sum()),slope=m,leave_one=[min(slopes),max(slopes)],intercept=b,correlation=np.corrcoef(x[first],z[first])[0,1],excess=delta(x),predicted=delta(pred),residual=delta(x-pred),residual_fade=fading(u,x-pred),quiet_mad=mad((x-pred)[abs(u-p)>4]),series=contrast(x-pred))
def run():
 u,A,sky=cube();v,b=model(u,A);pre,before,delta=contrasts(u)
 s=stat(v,.097,.214,psf(.097,.214))
 dt=u-p;take=(dt>=-3)&(dt<=4)&((dt<=-.75)|(dt>=0))
 # Moving-block residual resampling about the fitted model, never across a gap.
 def fit(vals,kind):
  m=np.c_[np.ones(len(dt)),dt,shape(dt)]
  if kind=='step':m=np.c_[m,dt>=0]
  if kind=='quadratic':m=np.c_[m,dt**2]
  if kind=='illumination':m=np.c_[m,sky/1000]
  if kind=='pointing':m=np.c_[m,np.array(read(prefix+'_0_pointing.json')['fit'])[:,1:3]]
  design=m[take];q=vals[take]
  pin=np.linalg.pinv(design)
  beta=pin@q;res=q-design@beta
  rng=np.random.default_rng(2294875)
  tt=u[take];blocks=np.cumsum(np.r_[True,(np.diff(tt)>.26)|(np.arange(1,len(tt))%3==0)])
  w=rng.choice([-1.,1.],(4000,blocks.max()+1))[:,blocks]
  boot=beta[2]+(w*res)@pin[2]
  leave=[np.linalg.lstsq(design[blocks!=i],q[blocks!=i],rcond=None)[0][2] for i in np.unique(blocks)]
  nuisance=np.delete(design,2,axis=1)
  template=design[:,2]
  vif=np.var(template)/np.var(template-nuisance@np.linalg.lstsq(nuisance,template,rcond=None)[0])
  return dict(vif=vif,amplitude=beta[2],wild=contrast(np.percentile(boot,[2.5,97.5])),drop_block=contrast([min(leave),max(leave)]))
 fits={k:fit(s,k) for k in ['linear','step','quadratic','illumination','pointing']}
 t,f,ok,*_=get()
 t=t[ok];a=f[ok,2:-2,2:-2];c=np.array(dense['apertures'])
 check=counterpart(u,c);check['filtered_injections']=[]
 for x,y in [(0,0),(1,1)]:
  for sig in [.65,.85,1.05]:
   stamp=psf(x+.097,y+.214,sig)[14:31,14:31]
   lc=75*shape(t-p)
   _,_,ui,bi=detect.score(t,a+(lc[:,None,None]*stamp).astype('f'))
   assert np.array_equal(u,ui)
   gain=delta((bi[:,8]-c[:,8])-check['slope']*(bi[:,17]-c[:,17]))
   ideal=delta(detect.bins(t,lc)[1])*stamp[8:11,8:11].sum()
   check['filtered_injections'].append(dict(x=x,y=y,width=sig,gain=gain,ideal=ideal,transmission=gain/ideal))
 earlier=(u>=2281.625)&(u<=2282.625)
 late=(u>=p)&(u<=p+1)
 print(check);print(fits)
 # True sky position, alternate extraction with empirical star profile.
 g,cx,cy=empirical(A)
 eg=shift(g,(.214-cy,.097-cx),order=3).clip(0);eg/=eg.sum()
 emp=stat(v,0,0,eg)
 result=dict(sector9=repeat(),transfer=check,host_models=fits,empirical_host=dict(peak=delta(emp),fade=fading(u,emp)),earlier=contrast(s[earlier]),event=contrast(s[late]))
 write('robust.json',result)
if __name__=='__main__':run()
