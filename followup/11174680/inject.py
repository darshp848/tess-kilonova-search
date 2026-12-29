"""Paired finite-difference transfer in observed frames. This is not candidate recovery."""
from measure import *
def processed(cube):
    images={}
    for style in ('slope','nearest','outer'):
        _,z,v=model(cube,style)
        images[style]=v
    images['raw']=z
    d=np.zeros_like(a)
    d[g]=correct(cube[g])
    images['frozen']=d
    core=(abs(x)<=3)&(abs(y)<=3)
    predictors=d[:,core&~ap].astype(float)
    train=g&(abs(t-p)>4)
    f=d[:,ap].sum(1)
    reg=f-predictors@np.linalg.lstsq(predictors[train],f[train],rcond=.001)[0]
    return images,reg
def empirical(pos):
    from scipy.ndimage import shift
    with fits.open(path(36)) as hd:
        patch=np.median(hd[1].data['FLUX'][pre,10:17,14:21],axis=0)
    grid=np.maximum(*map(abs,np.mgrid[-3:4,-3:4]))
    motif=np.zeros((17,17))
    motif[5:12,5:12]=np.where(grid<3,np.maximum(patch-np.median(patch[grid==3]),0),0)
    cen=np.array([(motif*axis).sum()/motif.sum() for axis in (x,y)])
    k=np.maximum(shift(motif,(pos-cen)[::-1],order=3),0)
    return k/k.sum()
def run():
    rows=[]
    original,base_reg=processed(a)
    assert abs(contrast(base_reg)-vet('_morphology')['resid'][0])<.001
    for name,pos in [('host',host),('feature',loc),('bright',star)]:
        for width in [.65,.85,1.05,"field"]:
            # Integrated Gaussian within each TESS pixel, not the fitted center-sampled template
            from scipy.special import ndtr
            def axis(u):return ndtr((u+.5)/width)-ndtr((u-.5)/width)
            kernel=empirical(pos) if width=="field" else axis(x-pos[0])*axis(y-pos[1])
            for amplitude in [20,80]:
                dt=t-p
                light=amplitude*np.where(dt<0,np.maximum(0,1+dt/.55),np.exp(-np.maximum(0,dt)/2))
                added=light[:,None,None]*kernel
                mock,reg=processed(a+added.astype('f'))
                for window,mask in [blocks[0],blocks[3]]:
                    truth=contrast(added,mask)
                    for style,v in mock.items():
                        null=contrast(original[style],mask)
                        after=contrast(v,mask)
                        for label in ['none','bright','pair','row','joint']:
                            wt=weights(pos,mask=label,joint=(label=='joint' and name!='bright'))
                            inputflux=np.sum(truth*wt)
                            measured=np.sum((after-null)*wt)
                            rows.append([name,width,amplitude,window,style,label,np.sum(null*wt),inputflux,measured,measured/inputflux])
                    inp=truth[ap].sum()
                    delta=contrast(reg,mask)-contrast(base_reg,mask)
                    rows.append([name,width,amplitude,window,'project_regression','aperture',contrast(base_reg,mask),inp,delta,delta/inp])
                print(name,width,amplitude,flush=True)
    table('transfer','position width amplitude window method mask null_flux input_flux measured_increment throughput',rows)
if __name__=='__main__':run()
