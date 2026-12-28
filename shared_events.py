"""Count identical sampled aperture series without merging ambiguous hosts."""
from checkpoint import P,json,atomic
from collections import defaultdict
import hashlib,csv,io,math
def refresh():
    groups=defaultdict(list)
    total=0
    for p in sorted(P('ledger').glob('*/*/[0-9]*.json')):
        if not (p.parent/'done.json').exists():continue
        m=json.loads(p.read_text())
        h=hashlib.sha256(json.dumps([m['bins'],m['apertures']],separators=(',',':')).encode()).hexdigest()
        s,d=p.parent.parent.name,p.parent.name
        for i,e in enumerate(m['events']):
            total+=1
            groups[s,d,h,e['t'],e['dx'],e['dy']].append((f'{s}_{d}_{p.stem}_{i}',m['ra'],m['dec'],m['distance']))
    buf=io.StringIO()
    w=csv.writer(buf,lineterminator='\n')
    w.writerow(['event','btjd','dx','dy','series_sha256','coincident_entries','ra','dec','distance_mpc','arcsec_from_first'])
    for (s,d,h,t,x,y),items in groups.items():
        if len(items)<2:continue
        _,a,b,_=items[0]
        for k,ra,dec,dist in items:
            r=math.sin(math.radians(dec-b)/2)**2+math.cos(math.radians(b))*math.cos(math.radians(dec))*math.sin(math.radians(ra-a)/2)**2
            w.writerow([k,t,x,y,h,len(items),ra,dec,dist,round(7200*math.degrees(math.asin(math.sqrt(r))),3)])
    atomic('vet/shared_events.csv',buf.getvalue())
    print(total,len(groups),sum(len(g)>1 for g in groups.values()))
if __name__=='__main__':refresh()
