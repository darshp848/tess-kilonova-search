"""Run from repository root with Python, numpy, scipy, pandas. No network."""
from pathlib import Path
import json,sys,hashlib
import numpy as np
import pandas as pd
out=Path('validation-audit')
sys.path.insert(0,str(Path.cwd()))
from detect import scan
import test_detect
for name in dir(test_detect):
    if name.startswith('test_'): getattr(test_detect,name)()

def read(p): return json.loads(Path(p).read_text())
def save(df,name): df.to_csv(out/(name+'.csv'),index=False,float_format='%.12g')
def support(u):
    d=u[None,:]-u[:,None]
    def n(a,b): return ((d>=a)&(d<=b)).sum(1)
    base=n(-3,-.75)>=3
    ok=base&(n(-1,-.25)>0)&((abs(d)==.25).any(1))&(n(1,2)>=2)&(n(2,10)>=2)
    return base.sum()*9,u[ok]

mf=pd.read_csv('manifest.csv')
hosts=pd.read_csv('hosts.csv').set_index('id')
seen=set()
for s,g in mf.groupby('sector'):
    p=Path(f'index/{s}.fields')
    assert hashlib.sha256(p.read_bytes()).hexdigest()==g.mapping.iloc[0] and len(g.mapping.unique())==1
    m=pd.read_csv(p)
    assert not m.duplicated(['det','id']).any()
    assert m.groupby('det').size().reindex(g.det,fill_value=0).tolist()==g.visits.tolist()
    seen.update(m.id)
assert seen==set(hosts.index[hosts.n_sectors>0])
print(len(seen),mf.visits.sum(),hosts.n_sectors.sum(),mf.development.sum())
fields=[];events=[];inj=[];live=set();usable=set();timing={};tot=[]
def add(r,i,b,trials):
    assert [e['kind'] for e in trials]==['fast']*24+['slow','flare']*4
    inj.extend(dict(**e,regime=r,id=i,bg=b,field=str(p.parent) if r=='bulk' else str(p)) for e in trials)
for p in sorted(Path('ledger').glob('*/*/done.json')):
    root=p.parent
    a=read(p);s=a['sector'];k=a['det']
    f=pd.read_csv(root/'fields.csv',dtype={'valid_bits':str})
    m=pd.read_csv(f'index/{s}.fields').query('det==@k')
    assert list(f.id)==list(m.id)
    t=pd.read_csv(root/'frames.csv')
    assert (np.diff(t.t)>0).all() and len(t)==a['frames']
    t=t.t[t.q==0].values
    assert len(t)==a['good_frames']
    e=pd.read_csv(root/'events.csv')
    for mode,col in zip(['positive','negative','reverse','displaced'],['pos','neg','rev','disp']):
        count=e[(e['mode']==mode)&(e.reason=='pass')].groupby('id').size()
        assert count.sum()==a[mode] and (count.reindex(f.id,fill_value=0).values==f[col]).all()
    events.append(e.assign(sector=s,det=k))
    f=f[f.state=='searched'].copy()
    b=read(root/'blind.json')
    assert b['id']==f.id.iloc[0]
    add('bulk',b['id'],int(np.log10(max(1,b['median']))),b['trials'])
    for mask,g in f.groupby('valid_bits'):
        v=t if mask=='*' else t[np.unpackbits(np.frombuffer(bytes.fromhex(mask),dtype='u1'))[:len(t)]>0]
        u=(np.unique(np.floor(v*4))+.5)/4
        n,w=support(u)
        assert (g.good==len(v)).all() and (g.bins==len(u)).all() and (g.trials==n).all() and (g.reverse_trials==support(-u[::-1])[0]).all()
        f.loc[g.index,'eligible']=len(w)
        for i in g.id:
            timing[s,k,i]=u
            live.update((i,p) for p in u)
            usable.update((i,p) for p in w)
    fields.append(f.assign(sector=s,det=k))
    tot.append(a)
F=pd.concat(fields);E=pd.concat(events);A=pd.DataFrame(tot)
print(A.groupby('sector').sum(numeric_only=True).to_string())
print('bulk',len(live)/4,len(usable)/4,F.eligible.sum()*9,F.id.nunique(),len(F.drop_duplicates(['sector','id'])))
I=[]
for p in sorted(Path('initial').glob('*.json')):
    a=read(p);I.append(a['id'])
    add('tile',a['id'],a['id'],a['injections'])
    assert all(not r['events'] for r in a['results'].values()) or all(not any(e['reason']=='pass' for e in r['events']) for r in a['results'].values())
H=hosts.loc[sorted(set(F.id)|set(I))]
print('unique',len(H),H.d.describe(),H.flag.value_counts())
for M in [-15,-16,-17]:
    mag=M+25+5*np.log10(H.d)
    print(M,[(mag<x).sum() for x in [16,17,18]],pd.cut(mag,[-100,14,15,16,17,18,100],right=False).value_counts(sort=False).tolist())
print(pd.crosstab(E['mode'],E.reason).to_string())
P=E[E.reason=='pass'].copy()
P['epoch']=P.t.abs()
print(P.groupby('mode').agg({'id':'nunique','epoch':'nunique','sn':['median','max']}))
print(pd.crosstab(P.sector,P['mode']))
for x in [6,7,8,10,15]:
    print(x,P[P.sn>=x].groupby('mode').size().to_dict())
J=pd.DataFrame(inj)
for row in pd.read_csv('validation.csv').itertuples():
    g=J[(J.regime==row.regime)&(J.kind==row.kind)]
    z=row.stratum
    if z.startswith('T'): g=g[g.mag.astype(int)==int(z[1:])]
    elif z.startswith('background'): g=g[g.bg==int(z.split('_')[1])]
    elif z!='all': g=g[(g.gap>.125)==(z=='near_gap')]
    assert (len(g),g.prior.sum(),g.hit.sum())==(row.N,row.prior,row.hits)
B=J[(J.kind=='fast')&(J.regime=='bulk')].copy()
print(J[J.hit&(J.kind!='fast')])
print(pd.crosstab(B.mag.astype(int),B.hit))
print('faint hits',B[B.hit].mag.max())
rates=B.groupby('id').hit.agg(['sum','size']).values
draw=rates[np.random.default_rng(42).integers(len(rates),size=(20000,len(rates)))].sum(1)
print(len(rates),np.quantile(draw[:,0]/draw[:,1],[.025,.975]),B.groupby('field').hit.mean().describe())
for key in ['rise','fade','width','gap','bg']:
    print(B.groupby(B[key] if key=='bg' else B[key]>dict(rise=.5,fade=2,width=.85,gap=.125)[key]).hit.agg(['sum','size']))
save(J,'injections')
save(P,'passes')
# Replay persisted apertures and independently measure the limiting cuts.
def metrics(u,f,p):
    d=u-p
    def scale(x): return np.median(abs(x-np.median(x)))*1.4826
    err=max(.01,scale(f),scale(np.diff(f)[np.diff(u)==.25])/np.sqrt(2))
    z=f-np.median(f[(d>=-3)&(d<=-.75)])
    amp=z[d==0][0]
    early=z[(d>=1)&(d<=2)]
    late=z[(d>=2)&(d<=10)]
    assert amp==max(z[abs(d)<=.5]) and max(z[abs(d)==.25])>3*err
    assert min(z[(d>=-1)&(d<0)])<=.4*amp and min(len(early),len(late))>=2
    assert np.median(early)>=.15*amp and np.median(late)<=.5*amp and min(late)<=.3*amp
    return amp/err,np.median(early)/amp,np.median(late)/amp,len(late)
checks=pd.read_csv('vet/checks.csv')
rows=[]
for r in checks.itertuples():
    key=f'{r.sector}_{r.det}_{r.id}'
    root=Path(f'ledger/{r.sector}/{r.det}')
    a=read(root/f'{r.id}.json')
    u=np.array(a['bins']);b=np.array(a['apertures'])
    assert np.array_equal(u,timing[r.sector,r.det,r.id])
    e=a['events'][r.event];p=e['t']
    assert p==r.btjd
    j=4+e['dx']+3*e['dy']
    sn,early,late,n=metrics(u,b[:,j],p)
    assert abs(sn-e['sn'])<.001 and sn>=6
    assert any(q['reason']=='pass' and q['t']==p for q in scan(u,b[:,:9])['events'])
    dense=read(f'vet/{key}_dense.json')
    v=np.array(dense['bins']);c=np.array(dense['apertures'])
    found=scan(v,c[:,:9])['events']
    near=[q for q in found if abs(q['t']-p)<=.75]
    hit=[q for q in near if q['reason']=='pass']
    assert bool(hit)==(r.dense=='nearby pass')
    best=max(hit or near,key=lambda q:q['sn'],default={})
    xy=pd.read_csv(f'index/{r.sector}.fields').query('id==@r.id and det==@r.det')[['x','y']].values[0]
    def off(q,pos): return np.array([q['dx'],q['dy']])-(pos-np.rint(pos))
    shift=min((np.linalg.norm(off(e,xy)-off(q,np.array(dense['xy']))) for q in hit),default=np.nan)
    ctrl=P[(P.sector==r.sector)&(P.det==r.det)&(P['mode']!='positive')&((P.epoch-p).abs()<=.5)]
    stamps=a['evidence'][r.event]['stamps']
    delta=np.mean(np.array([v for v in stamps[1:3] if v is not None]),0)-np.array(stamps[0])
    y,x=np.unravel_index(delta.argmax(),delta.shape)
    rows.append(dict(event=r.event,halves=sum(v is not None for v in stamps[1:3]),dt=best.get("t",np.nan)-p,dx=e["dx"],dy=e["dy"],id=r.id,sector=r.sector,det=r.det,btjd=p,sn=sn,early=early,late=late,
        late_bins=n,dense=best.get('reason','below/local'),dense_sn=best.get('sn'),shift=shift,
        controls=ctrl[ctrl.id!=r.id].id.nunique(),peak_radius=np.hypot(x-8,y-8),distance=a['distance'],
        M=20.44-2.5*np.log10(e['flux'])-25-5*np.log10(a['distance']),state=r.state,review=r.review))
R=pd.DataFrame(rows)
assert len(R)==len(P[P['mode']=='positive'])==len(R.drop_duplicates(['id','sector','det','btjd']))
save(R,'triggers')
print(R.groupby("sector").size())
a=read('sn.json')
u,f=np.array(a['photometry']).T
pre=f[u<a['start']+4]
w=np.clip(np.array(a['stamp'])[6:11,6:11],0,None)
xy=np.array(a['xy'])
offset=np.linalg.norm((np.indices(w.shape)-2).reshape(2,-1)[::-1]@w.flatten()/w.sum()-(xy-np.rint(xy)))
sn=(np.median(f[u>a['end']-4])-np.median(pre))/(1.4826*np.median(abs(pre-np.median(pre))))
assert abs(sn-a['sn'])<.001 and abs(offset-a['offset'])<.001
print(sn,offset,scan(u,np.tile(f[:,None],(1,9)))['events'][:1])
# Seed and truth integrity without images
for field,g in J.groupby('field'):
    i=g.id.iloc[0]
    tile=field.endswith('.json')
    s=33 if tile else int(field.split('/')[1])
    rng=np.random.default_rng(261226+int(i)+100000000*s)
    if tile:
        meta=read(field)
        start,end=meta['start'],meta['end']
        xy=np.array(meta['xy'])
    else:
        path=Path(field)
        k=path.name
        frame=pd.read_csv(path/'frames.csv')
        times=frame.t[frame.q==0].values
        mask=pd.read_csv(path/'fields.csv',dtype=str).query('state=="searched"').valid_bits.iloc[0]
        if mask!='*': times=times[np.unpackbits(np.frombuffer(bytes.fromhex(mask),dtype='u1'))[:len(times)]>0]
        start,end=times.min(),times.max()
        xy=pd.read_csv(f'index/{s}.fields').query('id==@i and det==@k')[['x','y']].values[0]
    for e in g.itertuples():
        pos=xy-np.rint(xy)+rng.uniform(-1.25,1.25,2)
        assert np.allclose(pos,[e.x,e.y],atol=.0001)
        expected=[rng.uniform(start,end),rng.uniform(.65,1.05),rng.uniform(14,21),rng.uniform(.1,.95),rng.uniform(1,4)]
        if e.kind!='fast': expected[-2:]=[6,14] if e.kind=='slow' else [.04,.04]
        assert np.allclose(expected,[e.t,e.width,e.mag,e.rise,e.fade],rtol=0,atol=1e-8)
        if not tile: assert abs(np.min(abs(times-e.t))-e.gap)<1e-8
print('seed replay OK')
print('controls nearby',sum(R.controls>0),'far peak',sum(R.peak_radius>3))
print('nearby ZTF',sum(checks.ztf_nearest_days_32arcsec<=1),checks.ztf_nearest_days_32arcsec.count())
print('tiles',sum(read(p)['bins'] for p in Path('initial').glob('*.json')))
for p in sorted(Path('partial').glob('*/*/provisional.json')):
    a=read(p)
    v=pd.read_csv(p.parent/'events.csv')
    print(p,v[v.reason=='pass'].groupby('mode').size().to_dict(),a['trials'])
    for path in p.parent.glob('[0-9]*.json'):
        source=read(path)
        print(scan(np.array(source['bins']),np.array(source['apertures'])[:,:9])['events'][:3])
from collections import Counter
days=pd.Series(Counter(i for i,p in usable))/4
print('years by T for -16',days.groupby(pd.cut(9+5*np.log10(hosts.loc[days.index,'d']),[-100,14,15,16,17,18,100],right=False),observed=False).sum()/365.25)
print('nearby',sum(H.d<40),sum(H.d<60))
print('gap',sum((B.gap>.125)&B.hit))
print('tile trials',sum(read(p)['results']['positive']['trials'] for p in Path('initial').glob('*.json')))
print('validation distances',hosts.loc[B.id.unique()].d.describe())
for path in sorted(Path('partial').glob('*/*/blind.json')):
    old=read(path)['trials']
    print(path, sum(e['hit'] for e in old[:24]),sum(e['hit'] for e in old[24:]),sum(e['prior'] for e in old))
for mode in ['positive','negative','reverse','displaced']:
    tile=[read(p)['results'][mode] for p in Path('initial').glob('*.json')]
    assert sum(x['trials'] for x in tile)==3411
    q=P[P['mode']==mode]
    print(mode,len(q),len(q)*1e6/F.trials.sum(),len(q)*1e4/len(F))
print('total masks',F.valid_bits.value_counts().head())
print('occupied bins per sector',F.groupby('sector').bins.agg(['min','max']))
print('T bins',pd.crosstab(B.mag.astype(int),B.hit))
for p in Path('ledger').glob('*/*/blind.json'):
    b=read(p)
    print("prior",p) if any(e["prior"] for e in b["trials"]) else None
# Guard the main report numbers, joins and local evidence links.
import re
assert set(zip(R.sector,R.det,R.id,R.btjd))==set(zip(P[P['mode']=='positive'].sector,
    P[P['mode']=='positive'].det,P[P['mode']=='positive'].id,P[P['mode']=='positive'].t))
radius=np.hypot(B.x,B.y)
print(B.groupby(radius>1).hit.agg(['sum','size']))
for row in pd.read_csv('validation.csv').itertuples():
    z=1.959964
    n,h=row.N,row.hits
    center=(h+z*z/2)/(n+z*z)
    half=z*np.sqrt(h*(n-h)/n+z*z/4)/(n+z*z)
    assert abs(row.low95-(center-half))<.000006 and abs(row.high95-(center+half))<.000006
print(A.det.count())
print(R.groupby(['sector','dense']).size())
print(R['shift'].describe(),R['early'].min(),R.late.max())
print(P.groupby('mode').epoch.value_counts().groupby(level=0).head(4))
print(B.groupby('field').hit.sum().describe())
print(J[J.kind!='fast'].groupby(['regime','kind']).hit.agg(['sum','size']))
print('unique exposures',len(set(zip(F.sector,F.id))|{(33,i) for i in I}))
assert len(F)==34650 and len(H)==24150 and len(A)==50
assert (len(live),len(usable))==(3203397,2507412)
assert F.trials.sum()==26751096 and F.eligible.sum()*9==22568589
assert len(B)==1200 and B.hit.sum()==252 and not B[B.mag>=18].hit.any()
assert len(R)==152 and (R.dense=='pass').sum()==77
assert (R['shift']>1.5).sum()==4
assert not J.prior.any()
# Field-specific timing bound and a counterfactual coincidence screen
flags=[]
for e in B.itertuples():
    _,s,k=e.field.split('/')
    s=int(s)
    u=timing[s,k,e.id]
    w=support(u)[1]
    possible=np.any(abs(w-e.t)<=.75)
    same=P[(P.sector==s)&(P.det==k)]
    prior=same[(same['mode']=='positive')&(same.id==e.id)]
    assert e.prior==bool(((abs(prior.t-e.t)<=.75)&(np.hypot(prior.dx-e.x,prior.dy-e.y)<=1.5)).any())
    ctrl=same[(same['mode']!='positive')&(same.id!=e.id)]
    crowded=ctrl[(ctrl.epoch-e.t).abs()<=.5].id.nunique()
    assert possible or not e.hit
    flags.append((possible,crowded))
B[['possible','controls_at_truth']]=flags
save(B,'timing')
print(pd.crosstab(B.possible,B.hit),pd.crosstab(B.controls_at_truth>0,B.hit))
print('bright subgroup',B[(B.mag<16)&(hosts.loc[B.id,'d'].values<10**1.4)].hit.agg(['sum','size']))
print('timing by mag',B.groupby(B.mag.astype(int)).possible.sum())
print('radius',R[R.state.str.startswith('Prov')&(R.peak_radius<=3)][['id','dense','controls','distance']])
save(A,'detectors')
