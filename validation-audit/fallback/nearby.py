"""Account for every host in the brightness scenario, using only pinned ledgers."""
from pathlib import Path
import json
import pandas as pd
import numpy as np
OUT=Path(__file__).parent
h=pd.read_csv('hosts.csv').set_index('id')
h['T']=9+5*np.log10(h.d)
h=h[h['T']<16].copy()
h['searched']=0
h['edges']=0
h['tile']=0
h['bulk_visits']=0
h['occupied']=0
h['support']=0
h['span_bins']=0
h['blind_bins']=0
h['edge_blind']=0
h['middle_blind']=0
h['triggers']=0
h['longest_gap']=0.
used=set()
for p in sorted(Path('ledger').glob('*/*/done.json')):
    a=json.loads(p.read_text())
    f=pd.read_csv(p.parent/'fields.csv')
    f=f[f.id.isin(h.index)]
    frames=pd.read_csv(p.parent/'frames.csv',float_precision='round_trip')
    t=frames.t[frames.q==0].to_numpy()
    u=np.unique(np.floor(4*t).astype(int))
    grid=np.arange(u.min(),u.max()+1)
    diff=u[None,:]-u[:,None]
    def count(l,r): return ((diff>=l)&(diff<=r)).sum(1)
    feasible=(count(-12,-3)>=3)&(count(-4,-1)>=1)&(count(4,8)>=2)&(count(8,40)>=2)&(np.abs(diff)==1).any(1)
    # Hypothetical true epoch at each quarter-day center. Even nearest
    # time-eligible peak must lie within three bins for a truth match.
    blind=np.min(abs(grid[:,None]-u[feasible]),axis=1)>3
    edge=(grid<u[feasible].min())|(grid>u[feasible].max())
    for r in f.itertuples():
        if r.state=='edge':
            h.at[r.id,'edges']+=1
            continue
        assert r.state in ('initial','searched')
        key=(r.id,a['sector'])
        assert key not in used
        used.add(key)
        h.at[r.id,'searched']+=1
        if r.state=='initial':
            h.at[r.id,'tile']+=1
            continue
        assert r.valid_bits=='*' and len(u)==r.bins
        for name,x in [('bulk_visits',1),('occupied',len(u)),('support',feasible.sum()),
                       ('span_bins',len(grid)),('blind_bins',blind.sum()),('edge_blind',(blind&edge).sum()),
                       ('middle_blind',(blind&~edge).sum()),('triggers',r.pos)]:
            h.at[r.id,name]+=x
        h.at[r.id,'longest_gap']=max(h.at[r.id,'longest_gap'],np.diff(t).max())
h['remaining']=h.n_sectors-h.searched
h['state']=np.select([h.n_sectors==0,h.searched>0,h.edges>0],
                     ['no footprint','searched','edge without search'],default='unvisited')
assert (h.remaining>=0).all()
h.reset_index().to_csv(OUT/'nearby.csv',index=False,float_format='%.10g')
print(h.groupby('state').agg({'searched':['size','sum'],'n_sectors':'sum','edges':'sum'}))
print(h[h.searched>0].iloc[:,8:].sum(numeric_only=True))
print('complete',sum((h.searched>0)&(h.remaining==0)), 'repeated',sum(h.searched>1))
print('max gap',h.longest_gap.max())
print(h[h.searched>0].groupby(pd.cut(h[h.searched>0]['T'],[-100,14,15,16],right=False),observed=True).support.agg(['size','sum']))
print(h[h.triggers>0].index)
print(h[h.searched>0].flag.value_counts())
