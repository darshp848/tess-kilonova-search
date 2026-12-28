"""Refresh recovered archive responses without issuing further requests."""
from ztf_position import *
import contextlib,csv
def refresh():
    rows=[]
    for p in sorted(P('vet').glob('*_[0-9].json')):
        key=p.stem
        d=json.loads(p.read_text())
        if not d.get('checks',{}).get('ZTF',{}).get('count'):continue
        m=json.loads(P(d['source']).read_text())
        if not P("vet/"+key.rsplit("_",1)[0]+"_geometry.json").exists() and not P(f"cache/{key.split('_')[0]}_{m['ra']}_{m['dec']}_21.zip").exists():continue
        if not any(m['evidence'][d['event']]['centroids']):continue
        table=p.with_suffix('.position.csv')
        z=p.with_suffix('.ztf.json')
        with contextlib.redirect_stdout(io.StringIO()):
            if not z.exists():summarize(p)
            if not table.exists():position(p)
        data=list(csv.DictReader(table.open()))
        peak=m['events'][d['event']]['t']+56999.5
        for item in data:
            item['dt']=float(item['mjd'])-peak
        near=min(data,key=lambda r:abs(r['dt']),default={})
        same=[float(r['mag']) for r in data if r['oid']==near.get('oid') and abs(r['dt'])>=3]
        rows.append(dict(key=key,records=d['checks']['ZTF']['count'],within15=len(data),closest_days=round(near['dt'],5) if near else '',separation=near.get('separation_arcsec',''),band=near.get('filtercode',''),mag=near.get('mag',''),error=near.get('magerr',''),comparison_count=len(same),comparison_median=round(float(np.median(same)),4) if same else ''))
    if rows:
        buf=io.StringIO()
        w=csv.DictWriter(buf,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
        atomic('vet/ztf_positions.csv',buf.getvalue())
    print(len(rows))
if __name__=='__main__':refresh()
