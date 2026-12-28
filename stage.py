from project import *
def samples(s,k):
    names,digest=listing(s)
    assert digest==json.loads(P(f'index/{s}.json').read_text())['script_sha']
    groups={}
    for n in names:
        if n[24:27]!=k:continue
        stamp=datetime.datetime.strptime(n[4:17],'%Y%j%H%M%S')
        delta=(stamp.hour%2)*3600+stamp.minute*60+stamp.second
        groups.setdefault((stamp.date(),stamp.hour//2),[]).append((abs(delta-3600),n))
    return [min(v)[1] for v in groups.values()]
def positions(s,k):
    m=pd.read_csv(f'cache/map{s}.csv.gz')
    m=m[m.det==k].copy()
    m['ix']=np.rint(m.x).astype(int)
    m['iy']=np.rint(m.y).astype(int)
    m['edge']=~(m.ix.between(52,2083)&m.iy.between(8,2039))
    return m.reset_index(drop=True)
def extract(n,m,root,b):
    out=root/(n+'.npy')
    rec=root/(n+'.json')
    h,start=header(b)
    assert h['NAXIS1']==2136 and h['NAXIS2']==2078 and h['BITPIX']==-32 and str(h['CAMERA'])==n[24] and str(h['CCD'])==n[26]
    a=np.frombuffer(b,dtype='>f4',count=2136*2078,offset=start).reshape(2078,2136)
    y,x=np.mgrid[-8:9,-8:9]
    v=m[~m.edge]
    stamps=a[v.iy.values[:,None,None]+y,v.ix.values[:,None,None]+x].astype('f')
    buf=io.BytesIO()
    np.save(buf,stamps)
    save(out,buf.getvalue())
    atomic(rec,json.dumps(dict(name=n,t=(h['TSTART']+h['TSTOP'])/2,q=h['DQUALITY'],sha=sha(b),pixels=sha(buf.getvalue()),sky=float(np.nanmedian(a[:2048:16,44:2092:16])))))
def stage(s,k):
    root=P(f'cache/{s}_{k}')
    root.mkdir(exist_ok=True)
    m=positions(s,k)
    names=samples(s,k)
    assert len(names)>0
    print(utc(),s,k,len(m),len(names),flush=True)
    from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
    from contextlib import closing
    from acquisition.transfer import Transfers
    schedule=pd.read_csv("ranges.csv")
    row=schedule[(schedule.sector==s)&(schedule.det==k)].iloc[0]
    assert row.samples==len(names) and sha(("\n".join(names)+"\n").encode())==row.names_sha256

    def need(n):
        p = root / (n + ".npy")
        rec = root / (n + ".json")
        try:
            r = json.loads(rec.read_text())
            return not (isinstance(r, dict) and r.get("name") == n and
                        {"t", "q", "sha", "sky"} <= r.keys() and
                        sha(p.read_bytes()) == r.get("pixels"))
        except (FileNotFoundError, ValueError):
            return True

    queue = iter([(j, n) for j, n in enumerate(names) if need(n)])
    parallel = 2 if P("manifest.csv").exists() else 1
    with closing(Transfers()) as transfers, ThreadPoolExecutor(max_workers=parallel) as pool:
        pending = {}
        failure = None
        while True:
            while failure is None and len(pending) < parallel:
                try:
                    j, n = next(queue)
                except StopIteration:
                    break
                pending[pool.submit(transfers.fetch, url(n))] = (j, n)
            if not pending:
                break
            completed, _ = wait(pending, return_when=FIRST_COMPLETED)
            for task in completed:
                j, n = pending.pop(task)
                try:
                    extract(n, m, root, task.result())
                except Exception as error:
                    # Drain already issued siblings, but do not extend a failing batch.
                    if failure is None:
                        failure = error
                    print(utc(), n, repr(error), flush=True)
                else:
                    if j % 10 == 0:
                        print(utc(), s, k, j, n, flush=True)
            completed.clear()
            del task
        if failure is not None:
            raise failure
    atomic(root/'ready',json.dumps(names))
if __name__=='__main__':
    guard=lock('stage')
    stage(int(sys.argv[1]),sys.argv[2])
