"""Post-selection recurrence near a TESS orbit, including the three null modes."""
from checkpoint import P,json,atomic
import itertools,csv,io
from collections import Counter,defaultdict

def report(s):
    table=io.StringIO()
    writer=csv.writer(table,lineterminator='\n')
    writer.writerow(['field','mode','first','second','days','same_aperture','first_sn','second_sn'])
    counts=Counter()
    groups=defaultdict(list)
    for p in sorted(P(f'ledger/{s}').glob('*/done.json')):
        m=json.loads(p.read_text())
        check=Counter()
        for r in csv.DictReader((p.parent/'events.csv').open()):
            if r['reason']!='pass':continue
            mode=r['mode']
            t=float(r['t'])*(-1 if mode=='reverse' else 1)
            check[mode]+=1
            groups[f"{s}_{p.parent.name}_{r['id']}",mode].append((t,r['dx'],r['dy'],r['sn']))
        for mode in ('positive','negative','reverse','displaced'):assert check[mode]==m[mode]
    for (k,mode),events in sorted(groups.items()):
        counts[mode,'events']+=len(events)
        for a,b in itertools.combinations(sorted(events),2):
            same=a[1:3]==b[1:3]
            sep=b[0]-a[0]
            counts[mode,'pairs']+=1
            if 13<=sep<=14:
                counts[mode,'orbit']+=1
                counts[mode,'same']+=same
                counts[mode,'epochs',a[0],b[0]]+=1
            writer.writerow([k,mode,a[0],b[0],sep,same,a[3],b[3]])
    atomic(f'vet/{s}_orbit_pairs.csv',table.getvalue())
    rows=[]
    for mode in ('positive','negative','reverse','displaced'):
        times=[(v,k[2:]) for k,v in counts.items() if k[:2]==(mode,'epochs')]
        peak=max(times,default=(0,()))
        v=[counts[mode,key] for key in ('events','pairs','orbit','same')]
        print(mode,v,peak)
        rows.append('<tr><td>'+mode+''.join(f'<td>{i:,}' for i in v)+f'<td>{peak[1]} × {peak[0]}')
    if s==37:
        assert counts['positive','orbit']==18
        atomic('vet/37_orbit_pairs.html',"""<!doctype html><meta charset=utf-8><title>Repeated peaks in sector 37</title>
<style>body{max-width:56rem;margin:4rem auto;font:17px/1.5 system-ui;color:#18384a}th,td{padding:.5rem;border-bottom:1px solid #cde;text-align:right}</style>
<h1>Repeated peaks in sector 37</h1>
<p>Eight catalog fields on several detectors have peaks at both BTJD 2308.625 and 2321.875. Two more have peaks at 2309.375 and 2322.875. The repeated timing in different fields suggests an effect tied to observing conditions. It does not establish the origin of any single peak.</p>
<p>Each row counts all passing events and all pairs of passes in the same detector and catalog field. The 13 to 14 day interval was examined after screening because it spans a TESS orbit. The same-aperture count applies to pairs in that interval. Reversed times are restored to observing dates.</p>
<table><tr><th>Mode<th>Passes<th>All pairs<th>13–14 days<th>Same aperture<th>Most frequent dates in interval"""+''.join(rows)+"""</table>
<p>The first and last peaks near <a href="7150195.html">7150195</a> show remarkably similar residuals. At <a href="37_4-2_8096406_0.html">8096406</a> the same dates give a correlation of 0.98 in the central region but the sampled centroids differ by 1.99 pixels. At <a href="37_4-2_1188265_0.html">1188265</a> the outer pixels alone correlate at 0.98. The similarity extends well outside the aperture.</p>
<p>Events that share a field or pixels are dependent. Controls have different temporal selection effects, so pair counts cannot be used directly as false positive probabilities.</p>
<a href="37_orbit_pairs.csv">All four modes</a> · <a href="37_pairs.csv">Positive positions</a> · <a href="repeat_maps.csv">Native image comparisons</a> · <a href="../ledger/37/summary.html">Sector summary</a>""")
if __name__=='__main__':report(37)
