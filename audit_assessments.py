"""Reconcile frozen passes, review links and native matching for a committed survey snapshot."""
from checkpoint import P,json,atomic
from collections import Counter
import posixpath,csv,io,math,re,subprocess,sys

def audit(ref):
    tip=subprocess.check_output(['git','rev-parse','--verify',ref+'^{commit}'],text=True).strip()
    tree=subprocess.check_output(['git','ls-tree','-r','--format=%(path)%x09%(objectname)',tip,'vet','ledger','status.json','batches.csv'],text=True)
    blobs=dict(line.split('\t') for line in tree.splitlines())
    del tree
    proc=subprocess.Popen(['git','cat-file','--batch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    def read(path):
        proc.stdin.write(f'{blobs[posixpath.normpath(path)]}\n'.encode())
        proc.stdin.flush()
        header=proc.stdout.readline().split()
        assert header[1]==b'blob',path
        data=proc.stdout.read(int(header[-1]))
        assert proc.stdout.read(1)==b'\n'
        return data.decode()
    def rows(path):return csv.DictReader(io.StringIO(read(path)))
    status=json.loads(read('status.json'))
    batches=list(rows('batches.csv'))
    expected=Counter()
    for b in batches:
        s,d=b['sector'],b['det']
        n=0
        for r in rows(f'ledger/{s}/{d}/events.csv'):
            if r['mode']=='positive' and r['reason']=='pass':
                expected[s,d,r['id'],float(r['t']),int(r['dx']),int(r['dy'])]+=1
                n+=1
        assert n==int(b['positive'])
    ids=Counter(re.findall('id="([^"]+)"',read('vet/individual.html')))
    result=io.StringIO()
    w=csv.writer(result,lineterminator='\n')
    w.writerow(['event','btjd','assessment','match','accepted','sha256'])
    unique=set()
    counts=Counter()
    for r in rows('vet/checks.csv'):
        s,d,k,j=(r[x] for x in ['sector','det','id','event'])
        key='_'.join((s,d,k,j))
        assert key not in unique
        unique.add(key)
        e=json.loads(read(f'ledger/{s}/{d}/{k}.json'))['events'][int(j)]
        assert e['t']==float(r['btjd'])
        item=s,d,k,e['t'],e['dx'],e['dy']
        assert expected[item]==1,(item,expected[item])
        del expected[item]
        if not r['review']:continue
        m=json.loads(read('vet/'+key+'.json'))
        assert m['assessment']==r['review'],key
        if r['review'].startswith('individual.html#'):
            assert r['review']=='individual.html#'+key and ids[key]==1,key
            compact=json.loads(read('vet/'+key+'_compact.json'))
        else:
            read('vet/'+r['review'].split('#')[0])
            compact=None
        full=json.loads(read(f'vet/{s}_{d}_{k}_dense.json'))
        assert full['det']==d and int(full['sector'])==int(s)
        if compact:assert compact['dense_sha']==full['sha256']
        hits=[v for v in full['results']['positive']['events'] if v['reason']=='pass' and abs(v['t']-e['t'])<=.75]
        assert r['dense']==('nearby pass' if hits else 'no nearby pass'),key
        label='none' if not hits else 'matched' if any(math.hypot(v['dx']-e['dx'],v['dy']-e['dy'])<=1.5 for v in hits) else 'offset'
        counts[label]+=1
        w.writerow([key,e['t'],r['review'],label,full['good'],full['sha256']])
    proc.stdin.close()
    assert proc.wait()==0 and not expected
    assert len(unique)==status['followup']['bulk_events']
    assert sum(counts.values())==status['followup']['with_assessment']
    print(tip,len(unique),counts)
    atomic('vet/review_audit.csv',result.getvalue())
    atomic('vet/review_audit.json',json.dumps(dict(commit=tip,detectors=len(batches),total=len(unique),pending=len(unique)-sum(counts.values()),reviewed=sum(counts.values()),native=counts),indent=1))
if __name__=='__main__':audit(sys.argv[1])
