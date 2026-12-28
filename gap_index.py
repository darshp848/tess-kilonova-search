"""Reconcile the gap sensitivity table with all completed detector replays."""
from checkpoint import P,atomic,json
import csv
from gap_test import test
from cluster_review import compare
def refresh():
    page=P('vet/gap_review.html')
    head,rest=page.read_text().split('<table>',1)
    tail=rest.split('</table>',1)[1]
    rows=[]
    for receipt in sorted(P('ledger').glob('*/*/done.json')):
        root=receipt.parent
        n=json.loads(receipt.read_text())['positive']
        if not n:continue
        base=root.parent.name+'_'+root.name
        file=P('vet/'+base+'_gap_test.csv')
        if not file.exists():test(root)
        if not P('vet/'+base+'_cluster.csv').exists():compare(root)
        data=list(csv.DictReader(file.open()))
        assert len(set(d['key'] for d in data))==len(data)==n
        hit=[d for d in data if d['at_omitted']=='True']
        count=lambda a:sum(d['matched']=='True' for d in a)
        rows.append(f'<tr><td><a href="{file.name}">{base.replace("_"," · ")}</a><td>{len(hit)}<td>{count(hit)}<td>{count(data)} / {n}')
    atomic(page,head+'<table><tr><th>Sector and detector<th>Peaking in bin<th>Of those, still passing<th>All still passing\n'+'\n'.join(rows)+'</table>'+tail)
if __name__=='__main__':refresh()
