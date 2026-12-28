"""Report coverage of follow-up requests separately from candidate dispositions."""
from checkpoint import *
import csv,io
def collect():
    from case_notes import notes,render
    individual=notes()
    if individual:render(individual)
    records=[]
    for d in sorted(P('ledger').glob('*/*/done.json')):
        for p in sorted(d.parent.glob('[0-9]*.json')):
            f=json.loads(p.read_text())
            key=f'{p.parent.parent.name}_{p.parent.name}_{p.stem}'
            for j,e in enumerate(f['events']):
                event=f'{key}_{j}'
                def read(s):
                    file=P('vet')/(s+'.json')
                    return json.loads(file.read_text()) if file.exists() else {}
                v=read(event)
                diag=read(event+'_diagnostics')
                dense=read(key+'_dense')
                cat=v.get('checks',{})
                row=dict(sector=p.parent.parent.name,det=p.parent.name,id=p.stem,event=j,btjd=e['t'],state=v.get('state','pending'),review=v.get('assessment',''),dense='pending')
                if event in individual and not row['review']:
                    row.update(review='individual.html#'+event,state='Provisional review · follow-up open')
                if dense:
                    ok=any(r['reason']=='pass' and abs(r['t']-e['t'])<=.75 for r in dense['results']['positive']['events'])
                    row['dense']='nearby pass' if ok else 'no nearby pass'
                for name in ('Gaia','VSX','AGN','ASASSN','GraceDB','ZTF'):
                    rec=cat.get(name,{})
                    row[name]=rec.get('count','unavailable' if rec else 'pending')
                sky=cat.get('SkyBoT',{})
                txt=sky.get('preview','')
                row['SkyBoT']='inspect response' if txt and 'Flag: -1' not in txt else 'unavailable' if sky else 'pending'
                streams=read(event+'.ztf').get('streams',[])
                row['ztf_nearest_days_32arcsec']=min((round(abs(q['closest_days']),5) for q in streams),default='')
                row['other_sectors']=len(diag.get('repeats',[]))-1 if diag.get('repeats') else ''
                row['data']=event+'.json' if v else ''
                records.append(row)
    if records:
        buf=io.StringIO()
        writer=csv.DictWriter(buf,fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)
        atomic('vet/checks.csv',buf.getvalue())
    return dict(bulk_events=len(records),with_assessment=sum(bool(r['review']) for r in records),ztf_responses=sum(isinstance(r['ZTF'],int) for r in records),ztf_unresolved=sum(not isinstance(r['ZTF'],int) for r in records))
if __name__=='__main__':print(collect())
