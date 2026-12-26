from audit import *
import pandas as pd
def sector(s):
    visits=pd.read_csv(f'index/{s}.fields')
    mf=pd.read_csv('manifest.csv')
    assert len(visits)==mf.loc[mf.sector==s,'visits'].sum()
    result=[]
    for k in sorted(visits.det.unique()):
        path=P(f'ledger/{s}/{k}')
        if not (path/'done.json').exists():continue
        check_batch(path)
        data=pd.read_csv(path/'fields.csv')
        data['det']=k
        result.append(data[['det','id','state','pos']])
    df=visits.merge(pd.concat(result),how='left',on=['det','id'],validate='one_to_one')
    df['state']=df.state.fillna('queued')
    df['searched']=df.state.isin(['initial','searched'])
    sums=df.groupby('id').agg(visited=('searched','any'),count=('det','size'),open=('state',lambda m:'queued' in m.values),triggers=('pos','sum'))
    assert len(sums)==visits.id.nunique()
    report=dict(sector=s,visits=len(df),galaxies=len(sums),overlaps=int((sums['count']>1).sum()),searched_galaxies=int(sums.visited.sum()),excluded_galaxies=int((~sums.visited&~sums.open).sum()),incomplete_galaxies=int((~sums.visited&sums.open).sum()),triggers=int(sums.triggers.sum()),visits_by_state=df.state.value_counts().to_dict())
    print(report)
    if not sums.open.any():
        atomic(f'ledger/{s}/reconciled.json',json.dumps(report,indent=1))
if __name__=='__main__':
    for p in P('ledger').iterdir():
        if p.is_dir() and any(p.glob('*/done.json')):sector(int(p.name))
