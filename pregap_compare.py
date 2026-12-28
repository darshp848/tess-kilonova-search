"""Compare detector 2-1 and 2-4 local photometry on matched native frames."""
from checkpoint import P,atomic,json
from scipy.stats import spearmanr
import numpy as np
def compare():
    v=json.loads(P('vet/38_2-1_2014926_0_native.json').read_text())
    p=np.loadtxt('vet/pre_gap38.csv',delimiter=',',skiprows=1)
    t=np.array(v['time'])
    j=np.argmin(abs(t[:,None]-p[None,:,0]),axis=1)
    good=abs(t-p[j,0])<.002
    assert len(set(j[good]))==good.sum()
    out=dict(target='38_2-1_2014926_0_native.json',comparison='pre_gap38.csv',columns=P('vet/pre_gap38.csv').read_text().splitlines()[0].split(',')[1:])
    for label,z in [('all',good),('last_bin',good&(t>=2346.25))]:
        out[label]=dict(count=int(z.sum()),start=float(t[z].min()),end=float(t[z].max()),rank_correlation=[float(spearmanr(np.array(v['local']['relative'])[z],x[z]).statistic) for x in p[j,1:].T])
    atomic('vet/2014926.json',json.dumps(out,indent=1))
if __name__=='__main__':compare()
