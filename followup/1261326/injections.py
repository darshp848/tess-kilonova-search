from scene import *
sites=[(0,0),(1,1),(-8,11),(-5,-12),(-1,-10),(9,-10),(13,-16),(6,1),(-10,2),(6,-5),(10,11),(-12,-10)]
def shape(dt,rise=.45,fade=1.6):
 return np.where(dt<0,np.maximum(0,1+dt/rise),np.exp(-np.maximum(0,dt)/fade))
def fading(t,f,epoch=p):
 dt=t-epoch
 take=(dt>=-3)&(dt<=4)&((dt<=-.75)|(dt>=0))
 # Allow a linear drift in the background.
 m=np.c_[np.ones(len(dt)),dt,shape(dt)]
 return np.linalg.lstsq(m[take],f[take],rcond=None)[0][-1]
def empirical(A):
 a=np.median(A,axis=0)[30:37,11:18].copy()
 y,x=np.mgrid[-3:4,-3:4]
 a=np.maximum(0,a-np.median(a[np.maximum(abs(y),abs(x))==3]))
 a/=a.sum()
 stamp=np.zeros_like(A[0]);stamp[19:26,19:26]=a
 return stamp, (a*x).sum(),(a*y).sum()
def designs(u,sky):
 dt=u-p
 take=(dt>=-3)&(dt<=4)&((dt<=-.75)|(dt>=0))
 m=np.c_[np.ones(len(dt)),dt,shape(dt)]
 point=np.array(read(prefix+'_0_pointing.json')['fit'])[:,1:3]
 return take,dict(linear=m,step=np.c_[m,dt>=0],quadratic=np.c_[m,dt**2],illumination=np.c_[m,sky],pointing=np.c_[m,point])
def go():
 t,f,ok,*_=get('wide');t=t[ok];f=f[ok]
 def preprocess(f):
  return detect.bins(t,f-np.median(f,(1,2))[:,None,None])
 u,A=preprocess(f);A=A.astype(float);pre,before,delta=contrasts(u)
 stamp,sx,sy=empirical(A)
 take,matrices=designs(u,detect.bins(t,np.median(f,(1,2)))[1])
 operators={k:np.linalg.pinv(m[take])[2] for k,m in matrices.items()}
 records=[];rng=np.random.default_rng(1261326)
 for x,y in sites:
  null=model(u,A,cx=x,cy=y)[0]
  for i in range(6 if (x,y) in sites[:2] else 3):
   empirical_test=i%3==0
   dx,dy=(.097,.214) if empirical_test else rng.uniform(-.4,.4,2)
   # Translate the measured asymmetric stellar profile, keeping flux normalized.
   if empirical_test:
    g=shift(stamp,(y+dy-sy,x+dx-sx),order=3).clip(0);g/=g.sum()
   else:g=psf(x+dx,y+dy,[.85,.65,1.05][i%3])
   amplitude=75 if i<3 else 150
   lc=amplitude*shape(t-p)
   raw=f+(lc[:,None,None]*g).astype('f')
   _,B=preprocess(raw)
   inj=model(u,B.astype(float),cx=x,cy=y)[0]
   measured=stat(inj,x,y);base=stat(null,x,y)
   ideal=detect.bins(t,lc)[1]
   resp=measured-base
   opt=stat(inj-null,x,y,g)
   temporal={k:dict(null=op@base[take],injected=op@measured[take],matched_fraction=(op@opt[take])/(op@ideal[take])) for k,op in operators.items()}
   alternatives={}
   if (x,y) in sites[:2] and i<3:
    for style in ['plain','shift','scale']:
     diff=model(u,B.astype(float),style)[0]-model(u,A,style)[0]
     alternatives[style]=delta(stat(diff,x,y,g))/delta(ideal)
   records.append(dict(temporal=temporal,alternatives=alternatives,x=x,y=y,dx=float(dx),dy=float(dy),profile=['empirical','0.65','1.05'][i%3],truth=amplitude,ideal_peak=delta(ideal),null_peak=delta(base),injected_peak=delta(measured),fixed_peak_fraction=delta(resp)/delta(ideal),matched_peak_fraction=delta(opt)/delta(ideal),null_fade=fading(u,base),injected_fade=fading(u,measured),fixed_fade_fraction=fading(u,resp)/fading(u,ideal),matched_fade_fraction=fading(u,opt)/fading(u,ideal)))
  print(x,y,'null',round(delta(base),2),round(fading(u,base),2),'fraction',round(delta(resp)/delta(ideal),3),flush=True)
  write('injections.json',records)
if __name__=='__main__':go()
