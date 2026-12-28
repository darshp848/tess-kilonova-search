"""Offline comparisons against stored series. Run from repository root."""
import sys,json
from pathlib import Path
import pandas as pd
import numpy as np
sys.path.insert(0,str(Path.cwd()))
from detect import scan
out=Path('validation-audit')
def read(path):return json.loads(Path(path).read_text())
r=pd.read_csv(out/'triggers.csv')
logs=[]
extra=[]
for a in r.drop_duplicates(['sector','det','id']).itertuples():
    key=f'{a.sector}_{a.det}_{a.id}'
    d=read(f'vet/{key}_dense.json')
    u=np.array(d['bins'])
    v=np.array(d['apertures'])
    for mode,t,b,offset in [('positive',u,v[:,:9],0),('negative',u,-v[:,:9],0),
                             ('reverse',-u[::-1],v[::-1,:9],0),('displaced',u,v[:,9:],5)]:
        found=scan(t,b,offset)
        prior=d['results'][mode]
        if mode=="positive":
            for q in found["events"]:
                epochs=r.loc[(r.sector==a.sector)&(r.det==a.det)&(r.id==a.id),"btjd"]
                if q["reason"]=="pass" and min(abs(epochs-q["t"]))>.75:
                    extra.append(dict(source=key,**q))
        def sig(z):return [(q['t'],q['dx'],q['dy'],q['reason']) for q in z['events']]
        assert prior['trials']==found['trials'] and sig(prior)==sig(found),key
        logs.append([key,mode,found['trials'],len(found['events']),sum(q['reason']=='pass' for q in found['events'])])
l=pd.DataFrame(logs,columns=['source','mode','trials','maxima','passes'])
l.to_csv(out/'dense.csv',index=False)
print(l.groupby('mode').sum(numeric_only=True))
checks=pd.read_csv('vet/checks.csv')
rows=[]
for (s,k),g in r.groupby(['sector','det']):
    root=Path(f'ledger/{s}/{k}')
    events=pd.read_csv(root/'events.csv')
    frames=pd.read_csv(root/'frames.csv')
    t=frames.t[frames.q==0].values
    end=t[np.argmax(np.diff(t))+1]
    for a in g.itertuples():
        key=f'{s}_{k}_{a.id}_{a.event}'
        d=read(f'vet/{key}_diagnostics.json')
        q=events[abs(events.t.abs()-a.btjd)<=.5]
        assert q.id.nunique()==d['nearby_threshold_fields']
        assert abs(a.btjd-end-d['after_gap_days'])<1e-6
        c=checks[checks.data==key+'.json'].iloc[0]
        cent=d['centroids']
        drift=np.linalg.norm(np.subtract(*cent)) if all(v is not None for v in cent) else np.nan
        reason=('check displacement' if a.shift>1.5 else 'inspect central excess' if a.peak_radius<=3 and a.dense=='pass'
             else 'test cadence loss' if a.peak_radius<=3 else 'check field residual')
        rows.append(dict(key=key,priority=reason,delay=a.btjd-end,threshold_fields=q.id.nunique(),
            drift=drift,grb=len(d['temporal']['grb']),gwtc=len(d['temporal']['gwtc']),
            swift_missing=d['temporal']['swift_missing_times'],ztf=c.ZTF,skybot=c.SkyBoT,
            repeats=c.other_sectors,**a._asdict()))
z=pd.DataFrame(rows).sort_values('Index').drop(columns='Index')
z.to_csv(out/'review.csv',index=False,float_format='%.9g')
print(z.priority.value_counts(),z.drift.describe(),(z.grb>0).sum(),z.gwtc.sum())
print('near gap',sum(abs(z.delay)<=.5),sum((z.delay>=0)&(z.delay<=1.5)))
print(z.groupby('sector').controls.describe())
print('drift >1',sum(z.drift>1))
print(extra)
pd.DataFrame(extra).to_csv(out/'additional.csv',index=False)
# Rebuild the embedded review index without changing the report narrative.
from html import escape
rows=[]
for a in z.itertuples():
    def val(x):return '—' if pd.isna(x) else f'{x:.2f}'
    cells=[f'<a href="../vet/{a.review}">{a.key}</a>',a.btjd,val(a.sn),a.dense,val(a.dense_sn),
           val(a.shift),a.controls,val(a.peak_radius),val(a.drift),a.priority,escape(a.state)]
    rows.append('<tr>'+''.join(f'<td>{x}</td>' for x in cells)+'</tr>')
p=out/'report.html'
html=p.read_text()
start='<!--rows-->'
end='<!--endrows-->'
assert html.count(start)==html.count(end)==1
html=html.split(start)[0]+start+'\n'+'\n'.join(rows)+'\n'+end+html.split(end)[1]
import re
for link in re.findall('href="([^"]+)"',html):
    path,_,anchor=link.partition('#')
    if path:assert (out/path).is_file(),path
    if anchor:assert 'id="'+anchor+'"' in ((out/path).read_text() if path else html),link
assert len(rows)==152 and len(extra)==5
tmp=out/'report.tmp'
tmp.write_text(html)
tmp.replace(p)
