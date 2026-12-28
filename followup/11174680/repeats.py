"""Repeat-sector photometry. No archive calls."""
from baseline import *
from scipy.ndimage import median_filter
def run():
    summary={};series=[]
    for s in [9,36,89,100]:
        t,q,c,ok,w,xy,names=load(s)
        t=t[ok];a=c[ok]
        if s==36:a=a[:,4:13,4:13]
        host=xy-np.rint(xy)
        star=np.array([catalog(w,xy)[-1][k] for k in ('dx','dy')])
        y,x=np.mgrid[-4:5,-4:5]
        ref=np.median(a,0)
        z=a-ref
        sky=np.median(z[:,np.maximum(abs(x),abs(y))>=3],axis=1)
        z-=np.median(z[:,[0,1,7,8],:],axis=1)[:,None,:]
        u,b=bins(t,z)
        f=b[:,3:6,3:6].sum((1,2))
        quiet=abs(bins(t,sky)[1])<50
        template=lambda v:np.exp(-((x-v[0])**2+(y-v[1])**2)/(2*.85**2))/(2*np.pi*.85**2)
        design=np.stack([template(host),template(star),np.ones_like(x),x,y],axis=-1)
        factors=np.linalg.pinv(design.reshape(-1,5))
        coeff=b.reshape(len(b),-1)@factors.T
        result=dict(n=len(t),start=min(t),end=max(t),bins=len(u),quiet=int(sum(quiet)),star_xy=star.tolist(),host_xy=host.tolist())
        for key,signal in [('star',coeff[:,1]),('host',coeff[:,0]),('aperture',f)]:
            v=signal[quiet];i=v.argmax()
            result[key]=dict(mad=mad(v),peak=v[i],peak_time=u[quiet][i],low=v.min(),high=max(signal))
        for i,v in enumerate(u):series.append([s,v,int(quiet[i]),f[i],coeff[i,0],coeff[i,1]])
        if s==9:
            old=read(root/'vet/recurrence/11174680_9.json')
            assert np.allclose(old['flux'],f)
        summary[s]=result
    save('repeats.json',summary)
    with open(out/'repeats.csv','w') as file:
        writer=csv.writer(file,lineterminator='\n')
        writer.writerow(['sector','btjd','quiet','aperture','host_fit','bright_fit'])
        writer.writerows(series)
if __name__=='__main__':run()
