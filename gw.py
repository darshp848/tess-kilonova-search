from archive import *
if __name__=='__main__':
    guard=lock('gw')
    u='https://gwosc.org/api/v2/event-versions?format=json'
    events=[]
    while u:
        assert u.startswith('https://gwosc.org/api/v2/event-versions?')
        p=P('cache/gw'+str(len(events)))
        if not p.exists():save(p,get(u))
        d=json.loads(p.read_bytes())
        events.extend(d['results'])
        u=d['next']
        print(len(events),flush=True)
    assert len(events)==d['results_count']==len(set(e['shortName'] for e in events))
    atomic('cache/gwtc.json',json.dumps(events))
