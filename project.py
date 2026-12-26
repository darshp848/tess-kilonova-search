from inventory import *
import pandas as pd
from scipy.spatial import cKDTree
def xyz(a,d):
    a,d=np.radians(a),np.radians(d)
    return np.stack([np.cos(a)*np.cos(d),np.sin(a)*np.cos(d),np.sin(d)],axis=-1)
def catalog():
    p=P('cache/hosts')
    if not p.exists():save(p,get(release['catalog_url'],80000000))
    a=pd.read_csv(p,sep='\t',comment='#',dtype=str,skipinitialspace=True).iloc[2:].fillna('')
    for c in a:a[c]=a[c].str.strip().replace('-','')
    a.columns='id pgc gwgc leda twomass wise ra dec B d flag mass'.split()
    for c in 'id ra dec B d mass'.split():a[c]=pd.to_numeric(a[c])
    a=a.sort_values('id').reset_index(drop=True)
    assert len(a)==a.id.nunique()==239153 and ((a.d>0)&(a.d<=150)).all()
    ids=a.iloc[:,1:6].values
    pairs=sorted(cKDTree(xyz(a.ra,a.dec)).query_pairs(np.deg2rad(2/3600)))
    omit={}
    evidence=['primary,other,decision']
    for i,j in pairs:
        eq=(a.ra[i]==a.ra[j] and a.dec[i]==a.dec[j]) or any(x and x==y for x,y in zip(ids[i],ids[j]))
        if eq and j not in omit:omit[j]=omit.get(i,i)
        evidence.append(f'{a.id[i]},{a.id[j]},{a.id[omit[j]] if j in omit else "ambiguous"}')
    atomic('aliases.csv','\n'.join(evidence)+'\n')
    a=a.drop(index=list(omit))
    a['priority']=a.mass.fillna(10**(-.4*(a.B.fillna(-16)+19))).clip(.01,100)/a.d.clip(lower=3)**2
    print('hosts',len(a),flush=True)
    save('cache/catalog.csv.gz',gzip.compress(a.to_csv(index=False).encode(),mtime=0))
def project(s,a):
    idx=json.loads(P(f'index/{s}.json').read_text())
    coords=xyz(a.ra,a.dec)
    out=[]
    for k,r in idx['detectors'].items():
        if not r['count']:continue
        b=P('cache/'+r['name']+'.hdr').read_bytes()
        assert sha(b)==r['sha256']
        h,_=header(b)
        w=WCS(h)
        m=a.loc[(coords@xyz(r['ra'],r['dec']))>np.cos(np.radians(12))].copy()
        x,y=w.all_world2pix(m.ra.values,m.dec.values,0,quiet=True)
        ok=(x>=43.5)&(x<2091.5)&(y>=-.5)&(y<2047.5)
        m=m[ok].copy()
        m['x']=x[ok];m['y']=y[ok];m['det']=k
        m['dev']=((s==36)&(xyz(m.ra,m.dec)@xyz(159.18,-27.53)>np.cos(np.radians(1))))|((s==1)&(xyz(m.ra,m.dec)@xyz(64.525621,-63.615744)>np.cos(np.radians(2/60))))
        out.append(m)
    df=pd.concat(out).sort_values('priority',ascending=False)
    print(s,len(df),df.id.nunique(),flush=True)
    save(f'cache/map{s}.csv.gz',gzip.compress(df.to_csv(index=False).encode(),mtime=0))
    atomic(f'index/{s}.fields',df[['id','det','x','y','dev']].to_csv(index=False,float_format='%.4f'))
if __name__=='__main__':
    guard=lock('project')
    if not P('cache/catalog.csv.gz').exists():catalog()
    a=pd.read_csv('cache/catalog.csv.gz')
    for s in order:
        if P(f'index/{s}.json').exists() and not P(f'index/{s}.fields').exists():project(s,a)
