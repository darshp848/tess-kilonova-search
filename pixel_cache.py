"""Keep lossless analysis inputs from newly staged full cadence reviews."""
from checkpoint import P,json
import numpy as np

def location(ra,dec,s):
    return P(f'cache/{s}_{ra}_{dec}_accepted.npz')

def restore(ra,dec,s):
    with np.load(location(ra,dec,s),allow_pickle=False) as data:
        t,a,xy=data['time'],data['pixels'],data['offset']
        m=json.loads(str(data['meta']))
        assert m['sector']==s and a.shape==(m['good'],17,17) and len(t)==m['good']
        assert np.all(np.diff(t)>0) and np.isfinite(a).all()
        return t,a,xy,m
