"""Refresh the local review indexes from completed detector receipts only."""
from checkpoint import P,atomic,json
import re,csv
from gap_index import refresh
from shared_events import refresh as shared
from control_times import report
from repeat_summary import refresh as repeats
from triage_index import render
from peak_coincidence import refresh as coincidences
from archive import lock
def update():
    guard=lock('review-index')
    receipts=list(P('ledger').glob('*/*/done.json'))
    total=sum(json.loads(p.read_text())['positive'] for p in receipts)
    refresh()
    coincidences()
    shared()
    report()
    repeats()
    from repeat_context import refresh as repeat_context
    repeat_context()
    from repeat_visits import update as repeat_visits
    repeat_visits()
    render()
    a=list(csv.DictReader(open('vet/shared_events.csv')))
    groups=len(set((r['series_sha256'],r['btjd'],r['dx'],r['dy'],*r['event'].split('_')[:2]) for r in a))
    table=list(csv.DictReader(open('vet/control_times.csv')))
    assert total==sum(int(r['positive']) for r in table)
    assert set(receipts)==set(P('ledger').glob('*/*/done.json'))
    p=P('vet/gap_review.html')
    page=p.read_text()
    page=re.sub('At [^<.]+positive entries share these measurements',f'At {len(receipts)} detectors, {len(a):,} entries in {groups:,} groups among {total:,} positive entries share these measurements',page)
    def counts(s,t):
        z=next(r for r in table if r['sector']==s and r['btjd']==t)
        return [z[k] for k in ('positive','negative','reverse','displaced')]
    first=counts('36','2293.875')
    second=counts('37','2320.125')
    page=re.sub('At [0-9]+ completed detectors the',f'At {len(receipts)} completed detectors the',page)
    page=re.sub('shows [0-9]+ positive, [0-9]+ negative, [0-9]+ reversed and [0-9]+ displaced passes','shows {} positive, {} negative, {} reversed and {} displaced passes'.format(*first),page)
    page=re.sub('these counts are [0-9]+, [0-9]+, [0-9]+ and [0-9]+','these counts are {}, {}, {} and {}'.format(*second),page)
    atomic(p,page)
if __name__=='__main__':update()
