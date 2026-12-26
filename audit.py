from archive import *
import csv
from collections import Counter
def check_batch(p):
    summary=json.loads((p/'done.json').read_text())
    def read(name):return list(csv.DictReader((p/name).read_text().splitlines()))
    fields=read('fields.csv')
    events=read('events.csv')
    frames=read('frames.csv')
    manifest=[r for r in csv.DictReader(P(f'index/{p.parent.name}.fields').read_text().splitlines()) if r['det']==p.name]
    assert [x['id'] for x in fields]==[x['id'] for x in manifest]
    states=Counter(x['state'] for x in fields)
    assert all(states[k]==summary[k] for k in ['searched','edge','development','initial','coverage'])
    assert len(frames)==summary['frames']==len({x['name'] for x in frames})
    assert sum(int(x['q'])==0 for x in frames)==summary['good_frames']
    assert all(float(x['t'])<float(y['t']) for x,y in zip(frames,frames[1:]))
    assert all(len(x['sha'])==len(x['pixels'])==64 for x in frames)
    for mode,col in zip(['positive','negative','reverse','displaced'],['pos','neg','rev','disp']):
        hits=Counter(x['id'] for x in events if x['reason']=='pass' and x['mode']==mode)
        assert sum(hits.values())==summary[mode]
        assert all(hits[x['id']]==int(x[col]) for x in fields)
    for col in ['trials','reverse_trials']:assert sum(int(x[col]) for x in fields)==summary[col]
    for e in events:
        if e['mode']=='positive' and e['reason']=='pass':
            data=json.loads((p/(e['id']+'.json')).read_text())
            assert len(data['events'])==len(data['evidence'])
    if summary['searched']:assert len(json.loads((p/'blind.json').read_text())['trials'])==32
    return summary
if __name__=='__main__':
    for p in P('ledger').glob('*/*/done.json'):print(check_batch(p.parent))
