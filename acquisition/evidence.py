"""Reconstruct deferral groups from pinned Git blobs, independent of the live tree."""
import collections
import csv
import datetime
import re
import subprocess
from pathlib import Path


def git(*args):
    return subprocess.check_output(['git', *args], text=True)


base=Path('acquisition/base.sha').read_text().strip()
log=git('show',base+':failures.txt')
urls=re.findall(r'^requests.exceptions.HTTPError: 503 .*?url: (\S+)',log,re.M)
events=re.findall(r'^(2026-\S+) (\d+) (\d-\d) ',log,re.M)
print('events, 503, distinct URLs',len(events),len(urls),len(set(urls)))
print('sectors',collections.Counter(e[1] for e in events))
groups=collections.defaultdict(list)
for line in git('log','--reverse','--format=%H %s',base,'--','status.json').splitlines():
    if ' Detector acquisition deferred ' in line:
        commit, *_, stamp=line.split()
        blob=git('rev-parse',commit+':failures.txt').strip()
        groups[blob].append(datetime.datetime.fromisoformat(stamp))
print('groups by commits',collections.Counter(map(len,groups.values())))
print('intragroup seconds',sum((g[-1]-g[0]).total_seconds() for g in groups.values()))
print('gaps',collections.Counter((b-a).total_seconds() for g in groups.values() for a,b in zip(g,g[1:])))
print('deferred commits',sum(map(len,groups.values())))
for file,key in [('batches.csv','frames'),('ranges.csv','samples')]:
    rows=list(csv.DictReader(git('show',base+':'+file).splitlines()))
    print(file,len(rows),sum(int(row[key]) for row in rows))

# Compare immutable objects even if the remote survey advances.
adoption = '6000c6927d34a123039395ac7dd628ec17662943'
audit = 'f98f79319b1486c6fbd3aef5906c60c90184771f'
for path in ('archive.py', 'stage.py', 'run.py', 'acquisition/transfer.py',
             'acquisition/outbox.py', 'acquisition/test_transfer.py',
             'acquisition/test_outbox.py', 'acquisition/bench.py',
             'acquisition/interruption.py', 'test_detect.py'):
    assert git('rev-parse', audit+':'+path) == git('rev-parse','HEAD:'+path), path
print('matching acquisition sources and tests at', audit)
print(git('diff','HEAD',audit,'--','publish.py'))
before = git('show', adoption+':failures.txt')
after = git('show', audit+':failures.txt')
assert after.startswith(before)
added = after[len(before):]
print('new 503s and transfer traces', added.count('HTTPError: 503'), added.count('acquisition/transfer.py'))
for rev in (adoption, audit):
    batches = list(csv.DictReader(git('show',rev+':batches.csv').splitlines()))
    print(rev, len(batches), sum(int(row['frames']) for row in batches))
    print('latest', sorted((row['utc'],row['sector'],row['det']) for row in batches)[-4:])
