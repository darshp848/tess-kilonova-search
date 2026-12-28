"""Reproduce a stored repeat check and isolate the effect of the sky model."""
import repeats
from checkpoint import P,json,atomic
from archive import lock
from unittest.mock import patch
import tempfile,sys

def compare(m,s):
    file=P(f"vet/recurrence/{m['id']}_{s}.json")
    if not file.exists():return
    a=json.loads(file.read_text())
    if 'uniform_sky_flux' in a or 'peak' not in a:return
    path=P(f"cache/{s}_{m['ra']}_{m['dec']}_11.zip")
    if not path.exists() or repeats.sha(path.read_bytes())!=a['sha']:return
    with tempfile.TemporaryDirectory(dir='scratch') as tmp:
        (P(tmp)/file.parent).mkdir(parents=True)
        with patch.object(repeats,'P',side_effect=lambda name:P(tmp)/name):
            repeats.check(m,s)
        b=json.loads((P(tmp)/file).read_text())
    flux=b.pop('uniform_sky_flux')
    assert b==a and len(flux)==len(b['bins'])
    b.update(uniform_sky_flux=flux)
    atomic(file,json.dumps(b))
if __name__=='__main__':
    guard=lock('source')
    for arg in sys.argv[1:]:
        m=json.loads(P(arg).read_text())
        for file in sorted(P('vet/recurrence').glob(str(m['id'])+'_*.json')):
            compare(m,int(file.stem.split('_')[1]))
