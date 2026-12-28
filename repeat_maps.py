"""Compare native difference maps for separate events in the same field."""
from checkpoint import P,json,atomic
import csv,io,itertools,numpy as np

def update():
    buf=io.StringIO()
    writer=csv.writer(buf,lineterminator='\n')
    writer.writerow(['field','event_a','event_b','btjd_a','btjd_b','days','whole_corr','center_corr','outer_corr','delta_a','delta_b'])
    y,x=np.mgrid[-8:9,-8:9]
    core=np.maximum(abs(x),abs(y))<=3
    for f in sorted(P('vet').glob('*_dense.json')):
        key=f.stem.removesuffix('_dense')
        s,d,k=key.split('_')
        m=json.loads(P(f'ledger/{s}/{d}/{k}.json').read_text())
        for i,j in itertools.combinations(range(len(m['events'])),2):
            prefix='' if s=='33' else s+'_'+d+'_'
            a,b=[P('vet')/(prefix+('' if n==0 else str(n)+'_')+k+'_morphology.json') for n in [i,j]]
            if not a.exists() or not b.exists():continue
            z,w=[np.array(json.loads(p.read_text())['delta']) for p in (a,b)]
            assert z.shape==w.shape==(17,17)
            t,u=[m['events'][n]['t'] for n in [i,j]]
            vals=[round(float(np.corrcoef(z[mask],w[mask])[0,1]),6) for mask in [np.ones_like(core),core,~core]]
            writer.writerow([key,i,j,t,u,abs(t-u),*vals,a.name,b.name])
    atomic('vet/repeat_maps.csv',buf.getvalue())
if __name__=='__main__':update()
