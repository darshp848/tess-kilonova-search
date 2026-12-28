from dense_geometry import geometry
"""Inspect known variable locations and bright neighbors on native pixels."""
from calibration import *
def neighbors(p):
    f=json.loads(p.read_text())
    s=int(p.parent.parent.name)
    key=f'{s}_{p.parent.name}_{p.stem}'
    if not P(f"vet/{key}_0.json").exists():return
    cat=json.loads(P(f'vet/{key}_0.json').read_text())['checks']
    path=P(f"cache/{s}_{f['ra']}_{f['dec']}_21.zip")
    if any(key not in cat or 'sha' not in cat[key] for key in ('VSX','Gaia')):return
    out=[]
    w=geometry(key)
    if w is not None:
        origin=np.rint(w.all_world2pix([[f['ra'],f['dec']]],0)[0])
        for name in ('VSX','Gaia'):
            if not cat.get(name,{}).get('sha'):continue
            raw=P('cache/vet-'+sha(cat[name]['url'].encode())).read_text()
            rows=[l.split('\t') for l in raw.splitlines() if l.strip() and not l.startswith('#')][3:]
            for row in rows:
                if name=='Gaia' and (not row[4].strip() or float(row[4])>15):continue
                coord=list(map(float,row[2:4] if name=='Gaia' else row[-2:]))
                dx,dy=w.all_world2pix([coord],0)[0]-origin
                out.append(dict(catalog=name,source=row[1].strip(),dx=round(dx,3),dy=round(dy,3),info=row[4].strip() if name=='Gaia' else row[2].strip()))
    else:return
    atomic(f'vet/{key}_neighbors.json',json.dumps(out,indent=1))
    print(key,out)
if __name__=='__main__':
    for p in P(sys.argv[1]).glob('[0-9]*.json'):neighbors(p)
