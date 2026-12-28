"""Archive responses and outstanding coverage by trigger. No requests or decisions."""
from checkpoint import P,atomic,json,utc
from collections import Counter
from hashlib import sha256
import csv,io
def render():
    rows=list(csv.DictReader(open('vet/checks.csv')))
    counts={}
    for key in ['Gaia','VSX','AGN','ASASSN','GraceDB','ZTF']:
        tally=Counter(r[key] if not r[key].isdecimal() else 'empty' if int(r[key])==0 else 'records' for r in rows)
        assert sum(tally[k] for k in ['pending','unavailable','empty','records'])==len(rows)
        counts[key]=tally
    body=''.join('<tr><th>'+name+''.join(f'<td>{c[k]:,}' for k in ['records','empty','unavailable','pending']) for name,c in counts.items())
    sky=Counter(r['SkyBoT'] for r in rows)
    cap=sum(r['Gaia']=='200' for r in rows)
    buf=io.StringIO()
    writer=csv.writer(buf,lineterminator='\n')
    writer.writerow(['event','temporal_data','GBM','Swift','Swift_missing_times','GWOSC_event_versions','GraceDB','SkyBoT','ZTF','Gaia_limit','TNS','ATLAS','ASASSN_lightcurve'])
    stats=Counter()
    times=set()
    pairs=[]
    for r in rows:
        k='_'.join(r[x] for x in ['sector','det','id','event'])
        p=P(f'vet/{k}_diagnostics.json')
        q=P(f'vet/{k}.json')
        data=json.loads(p.read_text()) if p.exists() else json.loads(q.read_text()) if q.exists() else {}
        tm=data.get('temporal')
        values=['pending']*5
        if tm:
            stats['temporal']+=1
            bursts=tm['grb']
            for g in bursts:
                try:err=float(g['error'])/(60 if g['error_unit']=='arcmin' else 1)
                except (ValueError,TypeError):err=None
                sep=g['separation_deg']
                ratio=sep/err if err and err>0 and sep is not None else None
                pairs.append([k,g['name'],g['dt'],g['t90'],sep,g['error'],g['error_unit'],ratio])
            gbm=sum(x['name'].startswith('bn') for x in bursts)
            gw=tm.get('gwtc')
            times.add(tm['swift_missing_times'])
            values=[p.name if p.exists() else q.name,gbm,len(bursts)-gbm,tm['swift_missing_times'],len(gw) if gw is not None else 'unavailable']
            stats['gw_checked']+=gw is not None
            stats['gw_match']+=bool(gw)
            stats['burst']+=bool(bursts)
            stats['unknown_pos']+=any(x['separation_deg'] is None for x in bursts)
        writer.writerow([k,*values,r['GraceDB'],r['SkyBoT'],r['ZTF'],r['Gaia']=='200','access denied','endpoint unavailable','job required'])
    atomic('vet/archive_coverage.csv',buf.getvalue())
    table=io.StringIO()
    ranked=csv.writer(table,lineterminator='\n')
    ranked.writerow(['event','burst','burst_minus_peak_days','T90_seconds','sep_deg','quoted_error','error_unit','sep_over_error'])
    ranked.writerows(sorted(pairs,key=lambda z:z[-1] if z[-1] is not None else float('inf')))
    atomic('vet/burst_angles.csv',table.getvalue())
    stats['time_pairs']=len(pairs)
    stats['no_ratio']=sum(p[-1] is None for p in pairs)
    stats['within']=sum(p[-1] is not None and p[-1]<=1 for p in pairs)
    catalog=json.loads(P('cache/gwtc.json').read_text())
    hashes={f:sha256(P('cache/'+f).read_bytes()).hexdigest() for f in ['gbm.gz','swift-bat','gwtc.json']}
    summary=dict(utc=utc(),rows=len(rows),counts=counts,skybot=sky,temporal=stats,swift_missing_times=sorted(times),gwosc_versions=len(catalog),source_sha256=hashes)
    atomic('vet/archive_coverage.json',json.dumps(summary,indent=1))
    atomic('vet/archive_coverage.html',f"""<!doctype html><meta charset=utf-8><title>Archive coverage</title>
<style>body{{max-width:50rem;margin:3rem auto;padding:1rem;font:17px/1.55 system-ui;color:#19303e}}td,th{{padding:.45em .8em;text-align:right;border-bottom:1px solid #ccd}}a{{color:#075774}}</style>
<h1>Archive coverage</h1>
<p>{summary['utc']} · {len(rows):,} sampled peaks. Counts refer to peaks, so fields with several peaks can share a catalog result. A returned record requires an individual position and time check. An empty result supplies no upper limit.</p>
<table><tr><th>Archive<th>With rows<th>Zero rows<th>Unavailable<th>Pending{body}</table>
<p>Gaia, VSX, the active galaxy catalog and the ASAS-SN variable catalog use a 75 arcsecond search around each catalog host. Gaia reached the 200-row query cap for {cap:,} peaks. Neighbor lists there may be incomplete. See <a href="catalog_offsets.csv">separations from measured excesses</a> for the available subset.</p>
<p>ZTF searches cover one arcminute and ten days before to fifteen days after the peak. Rows can represent unrelated stars. The <a href="ztf_positions.csv">position check</a> and <a href="ztf_contrast.csv">contrast check</a> cover processed responses. No forced-photometry jobs were submitted.</p>
<h2>Motion and timing</h2>
<p>SkyBoT has {sky['inspect response']:,} responses for inspection, {sky['unavailable']:,} unavailable checks and {sky['pending']:,} pending. Empty bodies and unsupported epochs are unavailable. A query at nominal peak time can miss an object. See the <a href="motion.html">motion measurements</a>.</p>
<p>Fermi GBM and Swift checks use two days before through half a day after each peak. Of {stats['temporal']:,} checks, {stats['burst']:,} have at least one burst in the time window and {stats['unknown_pos']:,} include a burst without a measured separation. Swift time omissions in the cached tables number {', '.join(map(str,sorted(times)))}. Timing alone cannot establish a counterpart.</p>
<p>The <a href="burst_angles.csv">angular comparison</a> contains {stats['time_pairs']:,} pairs of a peak and a burst. Of these, {stats['within']:,} lie within one quoted localization radius and {stats['no_ratio']:,} lack a usable ratio. We divide the angular separation by the reported positive error radius after converting arcminutes to degrees. The catalogs use different uncertainty conventions. This ordering is descriptive and does not account for systematics or localization shape.</p>
<p>Two <a href="34_4-3.html">sector 34 positions</a> lie inside the quoted 3.85° radius of GBM burst bn210126417. One lacks a full-cadence pass and the other lies beside a strong detector column residual. Neither provides persuasive evidence of an optical counterpart.</p>
<p>The GWOSC snapshot contains {len(catalog):,} event versions. Of {stats['gw_checked']:,} peaks checked in the same window, {stats['gw_match']:,} have at least one catalog event version in time. GraceDB is queried separately. Sky localization and observing coverage remain necessary to interpret any coincidence.</p>
<h2>Unavailable searches</h2>
<p>TNS returned HTTP 403. The ATLAS forced-photometry page returned HTTP 404. ASAS-SN Sky Patrol requires a job submission. Known supernova associations and ground-based photometry therefore remain incomplete. See the <a href="../failures.txt">access log</a>.</p>
<p><a href="archive_coverage.csv">Coverage by peak</a> · <a href="archive_coverage.json">Totals and catalog hashes</a> · <a href="checks.csv">Query ledger</a> · <a href="../counterparts.py">Burst sources</a> · <a href="../gw.py">GWOSC source</a> · <a href="../vet.py">Catalog queries</a></p>""")
    print(stats,sky,len(catalog))
if __name__=='__main__':render()
