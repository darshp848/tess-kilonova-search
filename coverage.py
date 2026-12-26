from project import *
def overlap():
    blind=set().union(*(range(a,b+1) for a,b in [(1,6),(9,16),(20,32),(40,42),(45,53),(60,60),(65,70),(72,79),(91,98),(103,109)]))
    south=set([*range(1,7),*range(9,13),*range(27,31),67,68,69,96])
    north=set([*range(14,27),*range(40,49)])
    assert (len(blind),len(south),len(north))==(69,18,22)
    rows=[]
    total=set()
    for s in sorted(order):
        path=P(f'index/{s}.fields')
        if not path.exists():continue
        df=pd.read_csv(f'cache/map{s}.csv.gz')
        ids=set(df.id)
        rows.append([s,len(df),len(ids),len(ids&total),int(df.dev.sum()),len(ids) if s in blind else 0,len(ids) if s in south else 0,df[(df.d>=3)&(df.dec>=-20)].id.nunique() if s in north else 0])
        total.update(ids)
    atomic('overlap.csv',pd.DataFrame(rows,columns='sector visits unique previous_sector dev blind69_possible south18_possible north22_possible'.split()).to_csv(index=False))
    return len(total)
if __name__=='__main__':
    guard=lock('project')
    a=pd.read_csv('cache/catalog.csv.gz')
    for s in order:
        if P(f'index/{s}.json').exists() and not P(f'index/{s}.fields').exists():project(s,a)
    print(overlap())
