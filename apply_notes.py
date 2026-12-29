from case_notes import notes,render
from checkpoint import P,json,atomic
def apply():
    records=notes()
    render(records)
    for event,(note,row) in records.items():
        path=P('vet')/(event+'.json')
        sector,det,uid,j=event.split('_')
        if path.exists():
            m=json.loads(path.read_text())
            if m.get('assessment') and not m['assessment'].startswith('individual.html#'):continue
        else:m=dict(source=f'ledger/{sector}/{det}/{uid}.json',event=int(j),checks={})
        if 'uncorrected_absolute_mag' not in m:
            import math
            field=json.loads(P(m['source']).read_text())
            m['uncorrected_absolute_mag']=20.44-2.5*math.log10(field['events'][int(j)]['flux'])-5*math.log10(field['distance'])-25
            m['temporal']=json.loads(P(f'vet/{event}_diagnostics.json').read_text())['temporal']
        m.update(assessment='individual.html#'+event,state='Provisional review · follow-up open')
        if event in {'36_1-3_12610406_0','37_1-4_12760752_0','37_2-3_1169924_0','36_1-4_1346568_0','37_1-3_13990339_0','37_1-3_13613859_0'}:
            m['state']='Rejected as stationary · moving source, identity unresolved'
            if event=='36_1-3_12610406_0':m['state']='Rejected as stationary · moving source, probable (1683) Castafiore'
        if event=="38_1-3_15773412_0":m["state"]="Rejected as stationary · moving source, probable (67535) 2000 RY100"
        if event=='36_4-1_8901961_0':m['state']='Rejected · recurrent foreground dwarf nova ASASSN-14jd'
        if event=='37_1-2_1153264_0':m['state']='Rejected · foreground dwarf nova SSS_J134850.1-310835'
        atomic(path,json.dumps(m,indent=1))
    print(len(records))
if __name__=='__main__':apply()
