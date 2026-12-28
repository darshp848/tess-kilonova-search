"""Compare the paused cohort with any committed follow-up snapshot."""
from checkpoint import P,json,atomic
import csv,io,subprocess,math,collections,sys
BASE='2dcd4dc7c4e6024c9a7be269d1e96cef4ab70d21'
def verify(ref):
    sha=subprocess.check_output(['git','rev-parse','--verify',ref+'^{commit}'],text=True).strip()
    subprocess.run(['git','merge-base','--is-ancestor',BASE,sha],check=True)
    proc=subprocess.Popen(['git','cat-file','--batch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    def read(name,rev=sha):
        proc.stdin.write(f'{rev}:{name}\n'.encode())
        proc.stdin.flush()
        size=int(proc.stdout.readline().split()[-1])
        data=proc.stdout.read(size)
        assert proc.stdout.read(1)==b'\n'
        return data.decode()
    def rows(rev):
        result={}
        for row in csv.DictReader(io.StringIO(read('vet/checks.csv',rev))):
            key='_'.join(row[k] for k in ['sector','det','id','event'])
            assert key not in result
            result[key]=row
        return result
    old=rows(BASE)
    cohort={k for k,v in old.items() if not v['review']}
    assert len(old)==151 and len(cohort)==121
    new=rows(sha)
    html=read('vet/individual.html')
    metrics={r['event']:r for d in ['1-1','2-3'] for r in csv.DictReader(io.StringIO(read('vet/36_'+d+'_cluster.csv')))}
    assert set(metrics)==cohort
    audit=[]
    for key in sorted(cohort):
        r=new[key]
        assert r['review']=='individual.html#'+key and html.count('id="'+key+'"')==1
        assert json.loads(read('vet/'+key+'.json'))['assessment']==r['review']
        s,d,u,j=key.split('_')
        path=f'ledger/{s}/{d}/{u}.json'
        source=read(path)
        assert source==read(path,BASE)
        e=json.loads(source)['events'][int(j)]
        assert float(r['btjd'])==float(old[key]['btjd'])==e['t']
        full=json.loads(read('vet/'+key.rsplit('_',1)[0]+'_dense.json'))
        assert full['det']==d and int(full['sector'])==int(s)
        compact=json.loads(read('vet/'+key+'_compact.json'))
        assert compact['dense_sha']==full['sha256']
        hits=[v for v in full['results']['positive']['events'] if v['reason']=='pass' and abs(v['t']-e['t'])<=.75]
        assert r['dense']==('nearby pass' if hits else 'no nearby pass')
        dist=min((math.hypot(v['dx']-e['dx'],v['dy']-e['dy']) for v in hits),default=None)
        outcome='none' if dist is None else 'matched' if dist<=1.5 else 'offset'
        assert outcome==metrics[key]['dense']
        audit.append(dict(event=key,btjd=e['t'],review=r['review'],dense=r['dense'],distance_px=dist,outcome=outcome,cutout_sha256=full['sha256']))
    proc.stdin.close()
    assert proc.wait()==0
    print(sha,len(audit),collections.Counter(r['outcome'] for r in audit))
    buf=io.StringIO()
    w=csv.DictWriter(buf,fieldnames=audit[0],lineterminator='\n')
    w.writeheader()
    w.writerows(audit)
    atomic('vet/original121.csv',buf.getvalue())
if __name__=='__main__':verify(sys.argv[1])
