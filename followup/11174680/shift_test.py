"""Fit translation on the outer annulus, evaluate the unseen central pixels."""
from measure import *
from scipy.ndimage import shift
ref=np.median(a[pre],0).astype(float)
def moved(v):
    dx,dy,c=v
    return shift(ref,(dy,dx),order=3,mode='nearest')-ref+c
rows=[]
b,z,c=model(a)
for tag,sel in blocks:
    for method,cube in [('scalar',z),('slope',c)]:
        im=contrast(cube,sel)
        fit=least_squares(lambda v:(im-moved(v))[outer],[0.,0.,0.],bounds=([-.5,-.5,-np.inf],[.5,.5,np.inf]))
        assert fit.success
        predicted=moved(fit.x)
        after=im-predicted
        rows.append([tag,method,*fit.x,im[7,8],predicted[7,8],im[7,7],predicted[7,7],(im*weights(loc)).sum(),(after*weights(loc)).sum(),(after*weights(host)).sum()])
table('shift','window method dx dy offset hot predict_hot left predict_left feature_before feature_after host_after',rows)
