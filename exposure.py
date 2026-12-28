"""Audit sampled quarter-day coverage. Occupancy does not imply continuous integration."""
from checkpoint import P,json,atomic
from archive import sha
from collections import Counter,defaultdict
import csv,math
def coverage():
    manifest=list(csv.DictReader(P('manifest.csv').open()))
    sector_states=defaultdict(Counter)
    host_bins={}
    sector_counts=Counter()
    pairs=visits=raw_bins=union_bins=0
    for s in sorted({int(x['sector']) for x in manifest}):
        rows=[r for r in manifest if int(r['sector'])==s]
        assert len(rows)==16
        index=P(f'index/{s}.fields')
        assert {sha(index.read_bytes())}=={r['mapping'] for r in rows}
        assert {sha(P(f'index/{s}.json').read_bytes())}=={r['index'] for r in rows}
        known=defaultdict(list)
        for r in csv.DictReader(index.open()):known[r['det']].append(int(r['id']))
        bins={}
        for r in rows:
            det=r['det']
            root=P(f'ledger/{s}/{det}')
            hosts=known[det]
            assert len(hosts)==int(r['visits'])
            if not (root/'done.json').exists():
                sector_states[s]['pending']+=len(hosts)
                continue
            frames=[math.floor(float(x['t'])*4) for x in csv.DictReader((root/'frames.csv').open()) if int(x['q'])==0]
            cache={}
            fields=list(csv.DictReader((root/'fields.csv').open()))
            assert hosts==[int(x['id']) for x in fields]
            for item in fields:
                state=item['state']
                sector_states[s][state]+=1
                uid=int(item['id'])
                if state=='initial':
                    f=json.loads(P(f'initial/{uid}.json').read_text())
                    assert f['sector']==s and f['det']==det
                    from urllib.parse import urlparse,parse_qs
                    from calibration import read
                    q=parse_qs(urlparse(f['url']).query)
                    ra,dec=float(q['ra'][0]),float(q['dec'][0])
                    assert P(f'cache/{s}_{ra}_{dec}_21.zip').exists()
                    t,_,_,meta=read(ra,dec,s)
                    assert meta['sha256']==f['sha256'] and meta['good']==f['good']
                    b={math.floor(v*4) for v in t}
                    assert len(b)==f['bins']
                    occ=sum(1<<i for i in b)
                elif state=='searched':
                    mask=item['valid_bits']
                    if mask not in cache:
                        valid=frames
                        if mask!='*':
                            bits=bytes.fromhex(mask)
                            valid=[v for i,v in enumerate(frames) if bits[i//8]&(128>>(i%8))]
                        cache[mask]=(len(valid),sum(1<<i for i in set(valid)))
                    good,occ=cache[mask]
                    assert int(item['good'])==good and int(item['bins'])==occ.bit_count()
                else:continue
                visits+=1
                raw_bins+=occ.bit_count()
                bins[uid]=bins.get(uid,0)|occ
        pairs+=len(bins)
        union_bins+=sum(x.bit_count() for x in bins.values())
        sector_counts.update(bins.keys())
        for uid,occ in bins.items():host_bins[uid]=host_bins.get(uid,0)|occ
    assert sum(sum(c.values()) for c in sector_states.values())==sum(int(r['visits']) for r in manifest)
    counts=dict(detectors=len(list(P('ledger').glob('*/*/done.json'))),manifest_sha256=sha(P('manifest.csv').read_bytes()),searched_visits=visits,galaxy_sectors=pairs,distinct_catalog_hosts=len(host_bins),hosts_in_multiple_sectors=sum(n>1 for n in sector_counts.values()),visit_bins=raw_bins,galaxy_sector_bins=union_bins,unique_host_bins=sum(x.bit_count() for x in host_bins.values()),unit='Distinct (catalog host, floor(4 × BTJD)) with at least one selected sample. Neither continuous exposure nor detection efficiency. Shared pixels for different host IDs are not independent.',sector_visit_states=sector_states)
    atomic('ledger/occupancy.json',json.dumps(counts,indent=1)+'\n')
    print({k:v for k,v in counts.items() if k not in ('unit','sector_visit_states')})
if __name__=='__main__':coverage()
