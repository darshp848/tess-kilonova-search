"""Report science timestamps separately from the checkpoint clock."""
from checkpoint import P,datetime
import re
def health(done):
    latest=max(done,key=lambda r:r['utc'],default=None)
    state={'last_analysis':latest,'retry_policy':'Incomplete detector ranges resume from checked frames. Continue other detectors during backoff.'}
    path=P('failures.txt')
    if path.exists():
        matches=re.findall(r'^(\d{4}-\S+) (\d+) (\d-\d) ',path.read_text(),re.M)
        if matches:
            utc,s,k=matches[-1]
            state['last_deferral']={'sector':int(s),'det':k,'utc':utc,'eligible_again_utc':(datetime.datetime.fromisoformat(utc)+datetime.timedelta(minutes=30)).isoformat()}
    for name in ['run','stage']:
        p=P('scratch/'+name+'.log')
        if not p.exists():continue
        with p.open('rb') as f:
            f.seek(max(0,p.stat().st_size-131072))
            trail=f.read().decode(errors='replace')
        if name=='run':
            commits=re.findall(r'^[0-9a-f]{40}$',trail,re.M)
            if commits:state['previous_verified_push']=commits[-1]
        else:
            stamps=re.findall(r'^(\d{4}-\S+) (\d+) (\d-\d) (\d+) tess\d+',trail,re.M)
            if stamps:
                t,s,k,i=stamps[-1]
                state['last_logged_frame']={'utc':t,'sector':int(s),'det':k,'sample_index':int(i)}
    journal=P('scratch/checkpoint-health.json')
    if journal.exists():
        from checkpoint import json
        j=json.loads(journal.read_text())
        if j.get('verified'):state['previous_verified_push']=j['verified']
        state['delivery_at_prepare']={key:j[key] for key in ('utc','pending','overdue','error','failures','activity','mode')}
        if j['retry_at']:state['next_git_retry_utc']=datetime.datetime.fromtimestamp(j['retry_at'],datetime.timezone.utc).isoformat(timespec='seconds')
    return state
