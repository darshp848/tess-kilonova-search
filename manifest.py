from project import *
def freeze():
    rows=[]
    a=pd.read_csv('cache/catalog.csv.gz',low_memory=False)
    hits=pd.Series(0,index=a.id)
    for s in sorted(order):
        p=P(f'index/{s}.fields')
        j=P(f'index/{s}.json')
        if not p.exists() or not j.exists():
            raise RuntimeError(f'Awaiting sector {s}')
        f=pd.read_csv(p)
        meta=json.loads(j.read_text())
        assert meta['sector']==s and not f.duplicated(['det','id']).any()
        assert f.id.isin(a.id).all()
        hits.loc[f.id.unique()]+=1
        for k,v in meta['detectors'].items():
            d=f[f.det==k]
            assert v['count'] or not len(d)
            rows.append(dict(sector=s,det=k,ffis=v['count'],visits=len(d),development=int(d.dev.sum()),mapping=sha(p.read_bytes()),index=sha(j.read_bytes())))
    c=a[['id','ra','dec','d','flag','B','mass']].copy()
    c['n_sectors']=c.id.map(hits)
    assert len(c)==235067 and not c.n_sectors.isna().any()
    table=pd.DataFrame(rows)
    assert len(table)==len(order)*16
    for path,data in [('hosts.csv',c),('manifest.csv',table)]:
        body=data.to_csv(index=False)
        if P(path).exists():assert P(path).read_text()==body
        else:atomic(path,body)
    print('Total visits',table.visits.sum(),'galaxy-sectors',hits.sum(),'distinct hosts',int((hits>0).sum()))
if __name__=='__main__':freeze()
