"""Update cached pixel diagnostics and list available unassessed cases for inspection."""
from compact_test import compact
from peak_checks import follow
from cluster_review import compare
from archive import P,json,lock
from case_notes import notes
import csv,sys
def inspect(root,known):
    base=f'{root.parent.name}_{root.name}'
    for p in sorted(root.glob('[0-9]*.json')):
        key=base+'_'+p.stem
        if not P(f'vet/{key}_dense.json').exists():continue
        if not P(f'vet/{key}_0_diagnostics.json').exists():continue
        follow(p)
        compact(p)
    compare(root)
    list_cached(base,known)

def list_cached(base,known):
    file=P('vet/'+base+'_cluster.csv')
    if not file.exists():return
    for row in csv.DictReader(file.open()):
        key=row['event']
        if key in known or row['dense']=='pending':continue
        _,_,uid,j=key.split('_')
        path=P('vet/'+base+'_'+('' if j=='0' else j+'_')+uid+'_morphology.json')
        if not path.exists():continue
        m=json.loads(path.read_text())
        test=P('vet/'+key+'_compact.json')
        if not test.exists():continue
        fits=json.loads(test.read_text())['fits']
        fit=max([f['fraction'] for f in fits if f['flux']>0] or [0])
        print(key,row['dense'][0],row['offset_z'],row['peer_abs_corr'],row['local_flux'],round(m['rho'],2),round(m['resid'][0]/max(.001,m['resid'][1]),1),str(m['star']).replace(' ',''),str(m['pos']).replace(' ',''),round(100*fit,1),flush=True)
if __name__=='__main__':
    guard=lock('follow')
    known=notes()
    for arg in sys.argv[1:]:inspect(P(arg),known)
