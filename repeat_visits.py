"""Reconcile other-sector opportunities with actual detector searches and supplementary photometry."""
from checkpoint import atomic,P
import csv,io
from collections import defaultdict,Counter

def update():
    pairs={}
    events=defaultdict(set)
    for r in csv.DictReader(open('vet/repeat_summary.csv')):
        s,d,k,j=r['event'].split('_')
        key=(k,r['repeat_sector'])
        assert s!=key[1]
        assert pairs.setdefault(key,r['state'])==r['state']
        events[key].add(r['event'])
    opportunities=defaultdict(list)
    done={(r['sector'],r['det']) for r in csv.DictReader(open('batches.csv'))}
    for f in sorted(P('index').glob('*.fields')):
        s=f.stem
        for r in csv.DictReader(f.open()):
            key=(r['id'],s)
            if key in pairs:opportunities[key].append(r['det'])
    fields={}
    for s,d in sorted(done):
        for r in csv.DictReader(open(f'ledger/{s}/{d}/fields.csv')):
            key=(r['id'],s)
            if key not in pairs:continue
            assert d in opportunities[key]
            fields[key,d]=r
    counts=Counter()
    tab=io.StringIO()
    w=csv.writer(tab,lineterminator='\n')
    w.writerow(['id','sector','origin_events','state','supplement','detector_states','searched_bins_by_detector','positive','negative','reverse','displaced'])
    for key,supp in sorted(pairs.items()):
        k,s=key
        states=[]
        hits=Counter()
        bins=[]
        for d in sorted(opportunities[key]):
            r=fields[key,d] if (s,d) in done else {'state':'pending'}
            states.append(d+'='+r['state'])
            if r['state']=='searched':
                bins.append(d+'='+r['bins'])
                for col in ('pos','neg','rev','disp'):hits[col]+=int(r[col])
        state=('positive' if hits['pos'] else 'searched') if bins else ('pending' if any(x.endswith('=pending') for x in states) else 'excluded' if states else 'outside index')
        counts[state]+=1
        if supp=='measured':counts['measured']+=1
        if supp=='measured' and bins:counts['both']+=1
        w.writerow([k,s,' '.join(sorted(events[key])),state,supp,' '.join(states),' '.join(bins),*[hits[col] if bins else '' for col in ('pos','neg','rev','disp')]])
    atomic('vet/repeat_visits.csv',tab.getvalue())
    n=counts['searched']+counts['positive']
    atomic('vet/repeat_visits.html',f"""<!doctype html><meta charset=utf-8><title>Other sectors for triggered hosts</title>
<style>body{{max-width:48rem;margin:4rem auto;font:18px/1.6 system-ui;color:#18324a}}</style>
<h1>Other sectors for triggered hosts</h1>
<p>Through {len(done):,} completed detectors, {n:,} of {len(pairs):,} distinct other host and sector combinations have a frozen search. Of these, {counts['positive']:,} contain a positive trigger and {counts['searched']:,} have no passing positive. A repeated catalog ID can correspond to different pixels. <a href="cross_positions.csv">Position comparison</a></p>
<p>{counts['pending']:,} combinations await a detector search, {counts['excluded']:,} have only excluded or separately handled visits, and {counts['outside index']:,} have no mapped detector. The table gives each detector state. Blank control and trigger counts indicate that no bulk search has been recorded.</p>
<p>Supplementary full cadence photometry exists for {counts['measured']:,} combinations, including {counts['both']:,} also searched by the survey. These maxima are a different measurement and do not add independent exposure. A host triggered in multiple sectors can appear in both directions. Counts here describe follow-up opportunities only.</p>
<a href="repeat_visits.csv">Host and sector ledger</a> · <a href="repeat_summary.csv">Supplementary measurements by trigger</a> · <a href="repeat_context.csv">Timing checks</a>""")
    print(len(pairs),counts)
if __name__=='__main__':update()
