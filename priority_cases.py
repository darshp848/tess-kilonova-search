"""Bounded review of specified outliers using the shared archive slots and frozen scoring."""
from review import dense_check,P,lock,utc
from peak_checks import follow
from compact_test import compact
import shutil,sys,traceback,time
if __name__=='__main__':
    guard=lock('follow')
    for key in dict.fromkeys(sys.argv[1:]):
        if shutil.disk_usage('.').free<9_000_000_000:break
        s,d,k=key.split('_')[:3]
        p=P(f'ledger/{s}/{d}/{k}.json')
        assert (p.parent/'done.json').exists()
        try:
            dense_check(p)
            follow(p)
            compact(p)
            print(utc(),key,'checked',flush=True)
        except Exception:
            traceback.print_exc()
            time.sleep(180)
