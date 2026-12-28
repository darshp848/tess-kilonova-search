from injections import *
from field import url

def contrast(z):return np.round(z,3).tolist()
def assess():
 t,f,ok,c,xy=get();u,A,sky=cube()
 pre,before,delta=contrasts(u)
 b=np.array(dense['apertures'])
 assert np.array_equal(u,dense['bins'])
 corr=detect.correct(f[ok,2:-2,2:-2])
 _,images=detect.bins(t[ok],corr)
 frames=list(csv.DictReader((root/'ledger/36/1-1/frames.csv').open()))
 ts=np.array([float(a['t']) for a in frames if int(a['q'])==0])
 sk=np.array([float(a['sky']) for a in frames if int(a['q'])==0])
 bu,ds=detect.bins(ts,sk);assert np.array_equal(u,bu)
 target=b[:,8]-np.median(b[pre,8]);off=b[:,17]-np.median(b[pre,17])
 local=(u>=p-3)&(u<=p+4)
 files=sorted((root/'ledger/36/1-1').glob('[0-9]*.json'))
 peers=[];hashes={}
 for path in files:
  a=json.loads(path.read_text());hashes[str(path.relative_to(root))]=sha(path.read_bytes())
  if a['id']==1261326:continue
  v=np.array(a['apertures'])[:,13];assert np.array_equal(u,a['bins'])
  peers.append((v-np.median(v))/mad(v))
 common=np.median(np.abs(peers),axis=0)
 def cor(a,b):return float(np.corrcoef(a[local],b[local])[0,1])
 det=next(r for r in csv.DictReader((root/'vet/36_1-1_cluster.csv').open()) if '1261326' in r['event'])
 print(det)
 subset=[(i,j) for i,j in product((-5,0,5),repeat=2)]
 offsets=[]
 for i,j in subset:
  z=corr[:,8+j:11+j,8+i:11+i].sum((1,2))
  _,z=detect.bins(t[ok],z)
  offsets.append(dict(dx=i+1,dy=j+1,peak=float(delta(z)),z=float(delta(z)/mad(z)),corr=cor(z,target),fade=fading(u,z)))
 pointing=read(prefix+'_0_pointing.json')
 point=np.array(pointing['fit'])
 coefs={}
 v,coef=model(u,A)
 for style in ['plain','shift','scale','kernel']:
  im,beta=model(u,A,style)
  a=aperture(im,1,1)
  coefs[style]=dict(trigger=delta(a),center3=delta(aperture(im,0,0)),center5=delta(aperture(im,0,0,2)),center7=delta(aperture(im,0,0,3)),host=delta(stat(im,0,0)),host_fade=fading(u,stat(im,0,0)),offset=delta(stat(im,1,1)),stamp=contrast(delta(im)[16:29,16:29]))
 print({k:{a:round(b,2) for a,b in z.items() if a!='stamp'} for k,z in coefs.items()})
 # Sky and position model sensitivity. Fit a separate residual amplitude for each assumed position.
 fits=[]
 quiet=(abs(u-p)>4)
 def placebo(vals):
  return np.array([fading(u,vals,q) for q in u if q>u.min()+3 and q<u.max()-4 and abs(q-p)>5 and sum((u>=q-3)&(u<=q-.75))>=5])
 for x,y in [(0,0),(.097,.214),(1,1),(-1,0),(0,1),(1,0),(0,-1),(-1,1),(-1,-1),(1,-1)]:
  for s in [.65,.85,1.05]:
   vals=stat(v,x,y,psf(x,y,s))
   null=placebo(vals)
   fits.append(dict(x=x,y=y,width=s,peak=delta(vals),shifted_pre=float(vals[u==p][0]-np.median(vals[before])),fade=fading(u,vals),phase_mad=mad(null),phase_range=contrast(np.percentile(null,[5,50,95])),n=len(null)))
 print(fits[1:9:3])
 # Negative and positive results are retained for all fixed controls.
 matched=[]
 for x,y in sites:
  im=model(u,A,cx=x,cy=y)[0]
  vals=stat(im,x,y)
  matched.append(dict(x=x,y=y,ref=float(np.median(A[:,22+y,22+x])),peak=delta(vals),fade=fading(u,vals),noise=mad(vals[quiet])))
 print('spatial',mad(np.array([r['fade'] for r in matched[2:]])))
 missing=np.diff(t[ok]);gaps=[list(z) for z in zip(t[ok][:-1][missing>.08],t[ok][1:][missing>.08])]
 print('gaps',gaps)
 data=dict(wide_url=url,wide_zip=sha((root/'cache/wide.zip').read_bytes()),wide_overlap_max=0,good_gaps=gaps,detector=det,peer_count=len(peers),local_sky_corr=cor(ds,sky),peer_corr=cor(abs(target),common),displaced_corr=cor(target,off),offsets=offsets,models=coefs,pointing=pointing['peak_minus_pre'],fits=fits,matched=matched)
 series=dict(u=u,raw=target,displaced=off,ap_center=b[:,4]-np.median(b[pre,4]),detector=ds,common=common,sky=sky,host=stat(v,0,0),host_xy=stat(v,.097,.214,psf(.097,.214)),trigger=stat(v,1,1),kernel_ap=aperture(v,1,1),grad_y=point[:,1],grad_x=point[:,2],scale=coef[:,6:].sum(1),width=point[:,3],core=images[:,8,8],opposite=images[:,7,8])
 write('series.json',{k:contrast(z) for k,z in series.items()})
 write('assessment.json',data);write('peer_hashes.json',hashes)
if __name__=='__main__':assess()
