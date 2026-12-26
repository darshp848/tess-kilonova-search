from counterparts import *
from astropy.table import Table
import io
from urllib.parse import urlencode
def probes(ra,dec,t):
    center=f'{ra:.6f} {dec:+.6f}'
    for name,cat,cols in [('Gaia','I/355/gaiadr3','Source,RA_ICRS,DE_ICRS,Gmag,VarFlag,Plx,pmRA,pmDE'),('VSX','B/vsx/vsx','Name,Type,Period,RAJ2000,DEJ2000'),('ASASSN','II/366/catv2021','*'),('AGN','VII/290/catalog','*')]:
        yield name,'https://vizier.cfa.harvard.edu/viz-bin/asu-tsv?'+urlencode({'-source':cat,'-c':center,'-c.rs':75,'-out':cols,'-out.add':'_r','-out.max':200})
    yield 'SkyBoT','https://ssp.imcce.fr/webservices/skybot/api/conesearch.php?'+urlencode({'-ep':t+2457000,'-ra':ra,'-dec':dec,'-rs':360,'-mime':'text','-observer':'@tess','-output':'object'})
    yield 'ZTF','https://irsa.ipac.caltech.edu/cgi-bin/ZTF/nph_light_curves?'+urlencode({'POS':f'CIRCLE {ra} {dec} 0.016667','TIME':f'{t+56999.5-10} {t+56999.5+15}','FORMAT':'ipac_table','BAD_CATFLAGS_MASK':32768})
    gps=int(Time(t+2457000,format='jd',scale='tdb').gps)
    yield 'GraceDB','https://gracedb.ligo.org/api/v2/superevents/?'+urlencode({'query':f'{gps-172800} .. {gps+43200}'})
def query(name,u):
    path=P('cache/vet-'+sha(u.encode()))
    if path.exists() and (not path.stat().st_size or b"STDB_ERR" in path.read_bytes() or (name in {"Gaia","VSX","ASASSN","AGN"} and b"#Table" not in path.read_bytes())):
        path.rename(path.with_suffix(".failed-"+str(int(time.time()))))
    if not path.exists():save(path,get(u,5000000))
    b=path.read_bytes()
    text=b.decode(errors='replace')
    if name=='ZTF':
        rows=Table.read(text,format='ascii.ipac')
        out=dict(count=len(rows),preview=rows[:10].pformat(max_width=-1))
    elif name=='GraceDB':
        data=json.loads(b)
        out=dict(count=len(data['superevents']),ids=[v['superevent_id'] for v in data['superevents']])
    elif name=='SkyBoT':
        if not text.startswith('#'):raise ValueError(text[:100] or "empty response")
        out=dict(preview=text[:1800])
    else:
        if '#Table' not in text or '#ERROR' in text:raise ValueError(text[-240:])
        rows=[l for l in text.splitlines() if l.strip() and not l.startswith('#')]
        out=dict(count=max(len(rows)-3,0),preview=rows[:13])
    return dict(sha=sha(b),**out)
def inspect_event(p,j,group=None):
    f=json.loads(p.read_text())
    e=f['events'][j]
    ra,dec,t=f['ra'],f['dec'],e['t']
    file=P('vet')/(p.parent.parent.name+'_'+p.parent.name+'_'+p.stem+'_'+str(j)+'.json')
    file.parent.mkdir(exist_ok=True)
    m=json.loads(file.read_text()) if file.exists() else dict(source=str(p),event=j,checks={},state='awaiting review')
    m['temporal']=nearby(ra,dec,t)
    m['uncorrected_absolute_mag']=20.44-2.5*math.log10(e['flux'])-5*math.log10(f['distance'])-25
    for name,u in probes(ra,dec,t):
        if group is not None and name not in group:continue
        old=m['checks'].get(name,{})
        if 'sha' in old:continue
        if name=='SkyBoT' and old.get('unavailable')=='empty response':continue
        try:result=query(name,u)
        except Exception as ex:result=dict(unavailable=str(ex)[:300])
        m['checks'][name]=dict(url=u,**result)
        if file.exists():
            current=json.loads(file.read_text())
            for field in ("state","assessment"):
                if field in current:m[field]=current[field]
        atomic(file,json.dumps(m,indent=1))
    print(utc(),file,flush=True)
if __name__=='__main__':
    guard=lock('vet')
    for p in sorted(P('ledger').glob('*/*/[0-9]*.json')):
        for j in range(len(json.loads(p.read_text())['events'])):inspect_event(p,j)
