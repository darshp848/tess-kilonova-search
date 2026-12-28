"""Compare each repeat maximum against local time coverage and distinct repeat stamps."""
from checkpoint import P,json,atomic
from collections import defaultdict
from bisect import bisect_left,bisect_right
import csv,io

def refresh():
    seen={}
    groups=defaultdict(list)
    for r in csv.DictReader(P('vet/repeat_summary.csv').open()):
        file=r['evidence']
        if r['state']!='measured' or file in seen:continue
        m=json.loads((P('vet')/file).read_text())
        t=m['bins']
        u=m['epoch']
        assert u==float(r['peak_btjd']) and u in t and all(a<b for a,b in zip(t,t[1:]))
        i=t.index(u)
        before=round((u-t[i-1])*4)-1 if i else None
        after=round((t[i+1]-u)*4)-1 if i<len(t)-1 else None
        assert all(x is None or x>=0 for x in (before,after))
        groups[m['sector']].append(u)
        seen[file]=(m['sector'],u,before,after,r['centered_peak_over_scatter'])
    for g in groups.values():g.sort()
    out=io.StringIO()
    w=csv.writer(out,lineterminator='\n')
    w.writerow(['evidence','sector','peak_btjd','missing_bins_before','missing_bins_after','other_maxima_within_quarter_day','other_cutouts','centered_peak_over_scatter'])
    for file,(s,u,b,a,z) in seen.items():
        g=groups[s]
        w.writerow([file,s,u,b,a,bisect_right(g,u+.25)-bisect_left(g,u-.25)-1,len(g)-1,z])
    atomic('vet/repeat_context.csv',out.getvalue())
    print(len(seen))
if __name__=='__main__':refresh()
