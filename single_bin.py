"""Reconcile single-bin and native checks from detector 37 3-1."""
import csv,numpy as np
from scipy.stats import spearmanr
from checkpoint import P,json,atomic
def report():
    root=P('vet')
    rows=[]
    for row in csv.DictReader((root/'37_3-1_cluster.csv').open()):
        key=row['event']
        p=float(row['btjd'])
        assert p==2320.125
        path=key+'_profile_fixed.csv'
        t,_,s,v=np.loadtxt(root/path,delimiter=',',skiprows=1).T
        near=abs(t-p)<.125
        assert near.sum()==1
        other=(abs(t-p)>3)&(s>=.8*s[near][0])
        active=(t>=p-.125)&(t<p+3)
        rho=spearmanr(s[active],v[active]).statistic
        meta=json.loads((root/(key+'_profiles.json')).read_text())
        rows.append(f'<tr><td><a href="individual.html#{key}">{key.split("_")[2]}</a></td><td>{row["dense"]}</td><td>{meta["n_peak"]}</td><td><a href="{path}">{v[near][0]:.1f}</a></td><td>{max(v[other]):.1f}</td><td>{rho:.2f}</td></tr>')
    assert len(rows)==19
    atomic(root/'single_bin.html','''<!doctype html><meta charset=utf-8><title>Sector 37 · detector 3-1</title>
<style>body{font:17px/1.55 system-ui;color:#18384a;max-width:820px;margin:5vh auto}a{color:#00645f}td,th{padding:.4em;text-align:right;border-bottom:1px solid #ccd}</style>
<h1>One sampled exposure, 19 positive triggers</h1>
<p>All 19 positives peak at BTJD 2320.125. None survives removing this bin. In the full-cadence analysis, 14 pass within 1.5 pixels and 0.75 day, one passes only at a different position and four lack a nearby pass in time. These tests reuse the original exposure. Two host IDs, 1209421 and 1262823, share the same measurements.</p>
<p>Native counts refer to the peak bin only. The fitted amplitudes in electrons per second use the <a href="sky_profiles.html">quadratic background model</a> at the search aperture. The peak column uses the single sampled exposure. The comparison maximum uses seven other exposures more than three days away at sky levels of at least 80% of the peak sky. The last column gives the Spearman correlation between amplitude and sky through three days after the peak. These selected diagnostics cannot establish an independent detection.</p>
<table><tr><th>Host</th><th>Dense</th><th>Native count</th><th>Peak</th><th>Other max</th><th>Sky correlation</th></tr>'''+''.join(rows)+'''</table><p><a href="37_3-1_cluster.csv">Peer tests</a> · <a href="37_3-1_gap_test.csv">Gap tests</a> · <a href="sector37_control.html">Sector comparison</a></p>''')
if __name__=='__main__':report()
