"""Compare other detectors to 2-4 using local photometry on matched native frames."""
from checkpoint import P,atomic,json
from scipy.stats import spearmanr
import numpy as np
def compare(key='38_2-1_2014926_0'):
    v=json.loads(P(f'vet/{key}_native.json').read_text())
    p=np.loadtxt('vet/pre_gap38.csv',delimiter=',',skiprows=1)
    t=np.array(v['time'])
    j=np.argmin(abs(t[:,None]-p[None,:,0]),axis=1)
    good=abs(t-p[j,0])<.002
    assert len(set(j[good]))==good.sum()
    out=dict(target=f'{key}_native.json',comparison='pre_gap38.csv',columns=P('vet/pre_gap38.csv').read_text().splitlines()[0].split(',')[1:])
    windows=[('all',good),('last_bin',good&(t>=2346.25))]
    if key.startswith('38_4-4'):
        windows.extend([('previous',good&(t>=2345.75)&(t<2346)),('peak',good&(t>=2346)&(t<2346.25)),('early',good&(t<2346))])
    for label,z in windows:
        assert z.sum()>=5
        out[label]=dict(count=int(z.sum()),start=float(t[z].min()),end=float(t[z].max()),rank_correlation=[float(spearmanr(np.array(v['local']['relative'])[z],x[z]).statistic) for x in p[j,1:].T])
    atomic('vet/'+key.split('_')[2]+'.json',json.dumps(out,indent=1))
    return out
if __name__=='__main__':compare()
