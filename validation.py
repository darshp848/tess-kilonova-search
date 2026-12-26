from checkpoint import *
import math,collections
def summarize():
    groups=collections.defaultdict(list)
    modes=collections.Counter()
    def add(kind,inj,bg):
        for e in inj:
            for group in ('all',f"T{int(e['mag'])}",'near_gap' if e['gap']>.125 else 'sampled',f'background_{bg}'):
                groups[(kind,e['kind'],group)].append(e)
    for p in P('initial').glob('*.json'):
        m=json.loads(p.read_text())
        add('tile',m['injections'],m['id'])
        for key,v in m['results'].items():
            modes[key+'_trials']+=v['trials']
            modes[key+'_events']+=sum(e['reason']=='pass' for e in v['events'])
    for p in P('ledger').glob('*/*/done.json'):
        f=p.parent/'blind.json'
        if f.exists():
            b=json.loads(f.read_text())
            add('bulk',b['trials'],math.floor(math.log10(max(1,b['median']))))
    rows=['regime,kind,stratum,N,prior,hits,low95,high95']
    for key,v in sorted(groups.items()):
        n=len(v)
        h=sum(e['hit'] for e in v)
        prior=sum(e['prior'] for e in v)
        z=1.959964
        c=(h+z*z/2)/(n+z*z)
        d=z*math.sqrt(h*(n-h)/n+z*z/4)/(n+z*z)
        rows.append(','.join(key)+f',{n},{prior},{h},{max(0,c-d):.5f},{min(1,c+d):.5f}')
    atomic('validation.csv','\n'.join(rows)+'\n')
    atomic('initial_controls.json',json.dumps(modes,indent=1))
if __name__=='__main__':summarize()
