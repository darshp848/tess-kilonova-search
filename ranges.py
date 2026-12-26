from inventory import *
def ranges():
    rows=[]
    for s in order:
        names,digest=listing(s)
        idx=json.loads(P(f'index/{s}.json').read_text())
        assert digest==idx['script_sha']
        groups={}
        for n in names:
            k=n[24:27]
            delta=(int(n[11:13])%2)*3600+int(n[13:15])*60+int(n[15:17])
            key=(k,n[4:11],int(n[11:13])//2)
            val=(abs(delta-3600),n)
            if key not in groups or groups[key]>val:groups[key]=val
        for k in sorted(idx['detectors']):
            ns=sorted(v[1] for key,v in groups.items() if key[0]==k)
            assert ns
            rows.append((s,k,len(ns),ns[0],ns[-1],sha(('\n'.join(ns)+'\n').encode())))
        print(utc(),s,len(groups),flush=True)
    import csv
    b=io.StringIO()
    w=csv.writer(b,lineterminator='\n')
    w.writerow(['sector','det','samples','first','last','names_sha256'])
    w.writerows(rows)
    atomic('ranges.csv',b.getvalue())
    print(len(rows),sum(v[2] for v in rows))
if __name__=='__main__':ranges()
