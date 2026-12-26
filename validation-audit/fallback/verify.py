"""Run from repository root after generating the pilots."""
from pathlib import Path
import numpy as np
import pandas as pd
from math import sqrt
out=Path(__file__).parent
def load(name): return pd.read_csv(out/(name+'.csv'))
def check(df,kind,num,found,alerts):
    g=df[df.kind==kind]
    assert (len(g),g.hit.sum(),g.alert.sum())==(num,found,alerts)
    assert not (g.hit & ~g.alert).any()

def interval(h,n):
    z=1.96
    c=(h+z*z/2)/(n+z*z)
    w=z*sqrt(h*(n-h)/n+z*z/4)/(n+z*z)
    return f'{h}/{n} {h/n:.1%} ({max(0,c-w):.1%}–{min(1,c+w):.1%})'

a,b,h=map(load,['transits','motion','nearby'])
for df,col in [(a,'file'),(b,'id')]:
    assert not set(df[df.split=='dev'][col])&set(df[df.split=='test'][col])
    assert not df.duplicated([col,'kind','j']).any()
a=a[a.split=='test']
b=b[b.split=='test']
for args in [('original',2,0,0),('planet',96,32,41),('gap',48,12,14),
             ('blocks',48,0,0),('single',32,0,0),('binary',32,0,32),('inverted',32,0,0)]:
    check(a,*args)
for args in [('moving',414,294,332),('gap',207,0,8),('slow',69,0,10),
             ('fast',69,0,8),('noise',115,0,14),('cosmic',115,0,47),
             ('stationary',115,0,13),('dipole',115,0,18)]:
    check(b,*args)
assert not (a.hit & (a.observed<3)).any()
assert not (b.hit & ((b.visible<4)|b.prior_match)).any()
assert b[b.kind=='gap'].geometric_match.sum()==1
assert (a[a.kind=='planet'].groupby('depth').hit.sum().tolist()==[0,5,27])
assert (b[b.kind=='moving'].groupby('peak_sigma').hit.sum().tolist()==[37,127,130])
for v in [(32,96),(12,48),(0,112),(32,32),(294,414),(92,460),(83,149),(14,24)]:
    print(interval(*v))
assert h.id.is_unique and len(h)==11183
assert (h['T']<16).all() and (h.n_sectors>0).sum()==10928
assert (h.searched>0).sum()==947 and h.searched.sum()==1270
assert h.n_sectors.sum()==58183 and h.support.sum()==98462
assert (h.edge_blind+h.middle_blind==h.blind_bins).all()
assert (h.support+h.blind_bins<=h.span_bins).all()
assert h.blind_bins.sum()==13715
inj=pd.read_csv(out.parent/'injections.csv')
bright=inj[(inj.kind=='fast')&(inj.mag<16)&inj.id.isin(h.id)]
assert bright.groupby('regime').hit.agg(['sum','size']).values.tolist()==[[83,149],[14,24]]
print('All pilot checks passed')
