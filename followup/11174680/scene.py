from baseline import *
from scipy.ndimage import laplace
from scipy.stats import spearmanr
t,q,a,g,w,xy,names=load(36)
y,x=np.mgrid[-8:9,-8:9]
host=xy-np.rint(xy)
star=np.array([catalog(w,xy)[-1][k] for k in ('dx','dy')])
pair=(y==-1)&((x==0)|(x==-1))
ap=(abs(x+1)<=1)&(abs(y+1)<=1)
outer=(np.maximum(abs(x),abs(y))>=4)&(np.maximum(abs(x),abs(y))<=7)
pre=g&(t>=p-3)&(t<=p-.75)
peak=g&(abs(t-p)<.125)
rise=g&(t<2281.3)
fall=g&(t>2281.5)&(t<2282.8)
test=g&(t>2293)&(t<2296)
blocks=[('rise',peak),('next',g&(t>=2294)&(t<2294.25)),('return',g&(t>=2294.75)&(t<2295)),('day1',g&(t>=2295)&(t<2295.5)),('day2',g&(t>=2295.875)&(t<2296.875)),('late',g&(t>=2296.875)&(t<2303.875))]
def model(cube,style='slope'):
    ref=np.median(cube[pre],0)
    raw=cube.astype(float)-ref
    b=np.median(raw[:,outer],1)
    z=raw-b[:,None,None]
    corrected=z.copy()
    for train,evalmask in [(rise,t<2294.3),(fall,t>=2294.3)]:
        un=np.where(evalmask)[0]
        scale=b[train]
        if style=='slope':
            slope=np.tensordot(scale,z[train],axes=1)/sum(scale**2)
            prediction=b[un,None,None]*slope
        elif style=='nearest':
            idx=np.where(train&(b>50))[0]
            nearest=idx[np.argsort(abs(b[un,None]-b[idx]),axis=1)[:,:7]]
            prediction=b[un,None,None]*np.median(z[nearest]/b[nearest,None,None],axis=1)
        elif style=='outer':
            # Unregularized component coefficients constrained by outer pixels only
            bank=z[rise|fall].reshape(-1,289)
            templates=np.linalg.svd(bank,full_matrices=False)[2][:3].reshape(-1,17,17)
            prediction=((z[un][:,outer]@np.linalg.pinv(templates[:,outer]))@templates.reshape(-1,289)).reshape(-1,17,17)
        else:raise ValueError
        corrected[un]-=prediction
    return b,z,corrected
def psf(pos,width=.85):
    m=np.exp(-((x-pos[0])**2+(y-pos[1])**2)/(2*width**2))
    return m/m.sum()
def weights(pos,width=.85,mask='none',center=(0,0),joint=False):
    use=(abs(x-center[0])<=3)&(abs(y-center[1])<=3)
    if mask=='bright':use&=~((x==0)&(y==1))
    if mask=='pair':use&=~pair
    if mask=='row':use&=(y!=-1)
    if mask=='hottest':use&=~((x==0)&(y==-1))
    basis=[psf(pos,width),np.ones_like(x),x,y]
    if joint:basis.append(psf(star,width))
    wt=np.zeros_like(x,dtype=float)
    wt[use]=np.linalg.pinv(np.array(basis)[:,use].T)[0]
    return wt
def contrast(z,k=peak):
    return np.median(z[k],0)-np.median(z[pre],0)
def flux(z,wt):return np.tensordot(z,wt,axes=2)
def centers(im):
    use=(abs(x)<=2)&(abs(y)<=2)
    a=np.where(use,np.maximum(0,im),0)
    return np.array([np.sum(m*a)/a.sum() for m in (x,y)])
if __name__=='__main__':
    for style in ('slope','nearest','outer'):
        b,z,c=model(a,style)
        for l,j in blocks:
            stamp=contrast(c,j)
            if l=='rise':print(style,stamp[5:12,5:12].round(1))
            print(l,j.sum(),np.median(b[j]).round(1),np.round([stamp[7,8],stamp[7,7],stamp[9,8],stamp[ap].sum(),*[(stamp*weights(pos)).sum() for pos in (host,(-.3,-1),star)]],2))
    print('uncorrected',contrast(z)[5:12,5:12].round(1))
    for l,j in blocks:
        print(l,centers(contrast(z,j)),contrast(z,j)[7,7:9])
