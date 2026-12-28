"""Compare mode counts in the same detector by approximate catalog brightness and position."""
from checkpoint import P,atomic
import pandas as pd,numpy as np,sys
def review(s,d,epoch):
    root=P('ledger')/str(s)/d
    assert (root/'done.json').exists()
    a=pd.read_csv(root/'fields.csv').query('state=="searched"')[['id']]
    coord=pd.read_csv(f'index/{s}.fields')
    a=a.merge(coord[coord.det==d],on='id',validate='one_to_one',how='left')
    a=a.merge(pd.read_csv('hosts.csv',usecols=['id','B','d']),on='id',validate='one_to_one',how='left')
    a['proxy']=a.B+5*np.log10(a.d)+25
    a['bin']=pd.qcut(a.proxy,4,labels=False,duplicates='drop').fillna(-1).astype(int)
    a['area']=2*(a.y>=1024).astype(int)+(a.x>=1068).astype(int)
    e=pd.read_csv(root/'events.csv')
    e=e[(e.reason=='pass')&(e.t.abs()==epoch)]
    modes=['positive','negative','reverse','displaced']
    for mode in modes:
        ids=e.loc[e['mode']==mode,'id']
        assert ids.is_unique and ids.isin(a.id).all()
        a[mode]=a.id.isin(ids).astype(int)
    offsets=e[['id','mode','dx','dy','sn']].merge(a[['id','area','bin']],on='id',validate='many_to_one')
    atomic(f'vet/{s}_{d}_{epoch}_offsets.csv',offsets.to_csv(index=False))
    rows=[]
    for name in ['bin','area']:
        for k,g in a.groupby(name):
            rows.append(dict(group=name,level=k,fields=len(g),min_proxy=g.proxy.min(),max_proxy=g.proxy.max(),**g[modes].sum().to_dict()))
    tab=pd.DataFrame(rows)
    atomic(f'vet/{s}_{d}_{epoch}_controls.csv',tab.to_csv(index=False))
    print(tab.round(2).to_string(index=False))
if __name__=='__main__':review(int(sys.argv[1]),sys.argv[2],float(sys.argv[3]))
