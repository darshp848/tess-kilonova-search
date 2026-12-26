"""Generate per-event review diagnostics only from already staged data."""
from morphology import test,P,json,np
from pointing import assess
from neighbors import neighbors
from ztf import summarize
from archive import lock
import sys,io,contextlib
def follow(p):
    m=json.loads(p.read_text())
    prefix=f'{p.parent.parent.name}_{p.parent.name}_'
    key=prefix+p.stem
    dense=P(f'vet/{key}_dense.json')
    if not dense.exists():return
    with contextlib.redirect_stdout(io.StringIO()):
        if not P(f'vet/{key}_neighbors.json').exists():neighbors(p)
        if not P(f'vet/{key}_0_pointing.json').exists():assess(p)
        for j in range(len(m['events'])):
            file=P(f'vet/{key}_{j}.json')
            if file.exists() and not file.with_suffix('.ztf.json').exists():summarize(file)
            if not P(f"vet/{prefix}{str(j)+'_' if j else ''}{p.stem}_morphology.json").exists():test(p,j)
def report(p):
    m=json.loads(p.read_text())
    prefix=f'{p.parent.parent.name}_{p.parent.name}_'
    key=prefix+p.stem
    def read(path,default={}):
        q=P(f'vet/{path}.json')
        return json.loads(q.read_text()) if q.exists() else default
    dense=read(key+'_dense')
    neighbors=read(key+'_neighbors',[])
    repeats=[json.loads(f.read_text()) for f in P('vet/recurrence').glob(p.stem+'_*.json')]
    for j,e in enumerate(m['events']):
        event=key+'_'+str(j)
        v=read(event)
        diag=read(event+'_diagnostics')
        a=read(f"{prefix}{str(j)+'_' if j else ''}{p.stem}_morphology")
        z=read(event+'.ztf')
        near=min([abs(i['closest_days']) for i in z.get('streams',[])],default=None)
        print(p.stem,e['t'],'near',diag['nearby_threshold_fields'],'extrema',np.rint(diag['local_extrema']).astype(int).tolist(),'repeats',len(repeats),len(diag['repeats'])-1,'dense',[(r['t'],round(r['sn'],1),r['dx'],r['dy']) for r in dense['results']['positive']['events'] if r['reason']=='pass'] if dense else '?')
        if a:print('  star',a['star'],'±',a['pos'],a['neg'],'rho',round(a['rho'],2),'raw,resid',np.round(a['raw']+a['resid'],2).tolist())
        if v:print('  M',round(v['uncorrected_absolute_mag'],1),'ztf',near,'catalog',[(k,x.get('count')) for k,x in v['checks'].items() if x.get('count') or 'unavailable' in x],'vars',[(n['info'],n['dx'],n['dy']) for n in neighbors if n['catalog']=='VSX' or float(n['info'])<12.5])
        if diag['temporal']['gwtc'] or any(float(r['separation_deg'])<15 for r in diag['temporal']['grb']):print('  temporal',diag['temporal'])
if __name__=='__main__':
    guard=lock('follow')
    for p in sorted(P(sys.argv[1]).glob('[0-9]*.json')):
        follow(p)
        report(p)
