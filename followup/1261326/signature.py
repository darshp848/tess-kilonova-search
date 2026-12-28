from scene import *
t,f,ok,*_=get();z=detect.correct(f[ok,2:-2,2:-2]);u,images=detect.bins(t[ok],z)
ref=np.median(images[(u>2284)&(u<2291)],axis=0)
early=images[u==2281.875][0]-ref
current=images[u==p][0]-ref
y,x=np.mgrid[-8:9,-8:9];radius=np.maximum(abs(x),abs(y))
def corr(i,j,mask):return float(np.corrcoef(i[mask],j[mask])[0,1])
regions={'core':radius<=2,'outer':radius>2,'all':radius<=8}
sig={k:corr(early,current,q) for k,q in regions.items()}
sig['durations']=[float(np.ptp(t[ok][(t[ok]>p-.125)&(t[ok]<p+.125)]))]
sig['earlier_center']=float(early[8,8]);sig['current_center']=float(current[8,8])
sig['baseline']='Median corrected stamp over 2284 < bin < 2291'
sig['times']=[2281.875,p]
sig['stamp0']=np.round(early,3).tolist();sig['stamp1']=np.round(current,3).tolist()
write('signature.json',sig)
print({k:v for k,v in sig.items() if not k.startswith('stamp')})
