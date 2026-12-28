"""Replay cached native events under four corner substitutions. No network access."""
from corner_check import check,P,json,atomic
from pixel_cache import location
from archive import lock,utc
import csv,io,sys,traceback
from collections import Counter

def summarize():
    buf=io.StringIO()
    w=csv.writer(buf,lineterminator='\n')
    w.writerow(['event','btjd','original','upper_right','upper_left','lower_right','lower_left','source'])
    for path in sorted(P('vet').glob('*_corners.json')):
        key=path.stem.removesuffix('_corners')
        s,d,k=key.split('_')
        data=json.loads(path.read_text())
        assert data['sha']==json.loads(P(f'vet/{key}_dense.json').read_text())['sha256']
        assert [r['region'] for r in data['runs']]==['original','upper_right','upper_left','lower_right','lower_left']
        events=json.loads(P(f'ledger/{s}/{d}/{k}.json').read_text())['events']
        for j,e in enumerate(events):
            w.writerow([f'{key}_{j}',e['t'],*[round(r['peak_minus_pre'][j],5) for r in data['runs']],path.name])
    atomic('vet/corner_survey.csv',buf.getvalue())

def run():
    guard=lock('corner-survey')
    counts=Counter()
    paths=sorted(P('vet').glob('*_dense.json'))
    for i,path in enumerate(paths):
        key=path.stem.removesuffix('_dense')
        if P(f'vet/{key}_corners.json').exists():
            counts['existing']+=1
            continue
        s,d,k=key.split('_')
        m=json.loads(P(f'ledger/{s}/{d}/{k}.json').read_text())
        if not (P(f"cache/{s}_{m['ra']}_{m['dec']}_21.zip").is_file() or location(m['ra'],m['dec'],int(s)).is_file()):
            print(utc(),'unavailable',key)
            counts['unavailable']+=1
            continue
        print(utc(),i+1,len(paths),key,flush=True)
        try:
            check(key)
            counts['computed']+=1
        except Exception:
            counts['failed']+=1
            traceback.print_exc()
        if i%100==99:summarize()
    summarize()
    print(utc(),counts)
    if counts['failed']:raise RuntimeError('See failed replay details in log')
if __name__=='__main__':
    if '--summary' in sys.argv:summarize()
    else:run()
