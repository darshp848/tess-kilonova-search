import datetime, pathlib, os, html, json, sys
P=pathlib.Path
def atomic(path,data):
    tmp=P(str(path)+'.tmp')
    tmp.write_text(data)
    os.replace(tmp,path)
def utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')
def status(**kw):
    s=json.loads(P('status.json').read_text()) if P('status.json').exists() else {}
    s.update(kw,utc=utc())
    body=json.dumps(s,indent=2)+'\n'
    atomic('status.json',body)
    atomic('progress.html',page(s,body))
def page(s,body):
    import csv
    esc=html.escape
    def table(cols,rows):
        return '<table><thead><tr>'+''.join(f'<th>{c}</th>' for c in cols)+'</tr></thead><tbody>'+''.join('<tr>'+''.join(f'<td>{esc(str(x))}</td>' for x in r)+'</tr>' for r in rows)+'</tbody></table>'
    def read(path):
        return list(csv.DictReader(P(path).read_text().splitlines())) if P(path).exists() else []
    m=s.get('manifest',{})
    b=s.get('bulk',{})
    h=s.get('health',{})
    la=h.get('last_analysis') or {}
    ld=h.get('last_deferral') or {}
    n=s.get('detectors_complete',0)
    total=m.get('detectors',1792)
    batch=sorted(read('batches.csv'),key=lambda x:x['utc'],reverse=True)
    controls=[(r['regime'],r['kind'],r['hits']+'/'+r['N'],f"{100*float(r['low95']):.1f}–{100*float(r['high95']):.1f}%") for r in read('validation.csv') if r['stratum']=='all']
    verdicts=[]
    for path in sorted(P('vet').glob('*_[0-9].json'),reverse=True):
        v=json.loads(path.read_text())
        key=path.stem
        link=v.get('assessment',key+'.html')
        if '6767975' in key:link='6767975.html'
        verdicts.append(f'<li><a href="vet/{esc(link)}">{esc(key.replace("_"," "))}</a> · {esc(v["state"])}</li>')
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Nearby galaxies in TESS · survey log</title>
<style>
body{{font:16px/1.55 system-ui;background:#f6f8f9;color:#16334a;max-width:900px;margin:4vw auto;padding:0 20px}}h1,h2{{line-height:1.13;letter-spacing:-.03em}}h2{{margin-top:1.65em}}header{{border-top:5px solid #087971;padding-top:1rem}}small,a{{color:#00635f}}strong{{font-variant-numeric:tabular-nums}}pre{{white-space:pre-wrap;overflow-wrap:anywhere}}progress{{width:100%;accent-color:#087971}}table{{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums;background:white}}td,th{{text-align:right;padding:.45em;border-bottom:1px solid #d7dfe4}}th:first-child,td:first-child{{text-align:left}}section{{overflow:auto}}nav a{{display:inline-block;margin-right:1em}}code{{overflow-wrap:anywhere}}summary{{cursor:pointer}}
</style>
<header><small>PRIVATE SURVEY · IN PROGRESS · {esc(s['utc'])}</small>
<h1>Fast transients near TESS galaxies</h1>
<p><strong>{esc(s['phase'])}</strong></p></header>
<p><strong>{s['fields_processed']:,}</strong> processed detector visits · <strong>{n:,} of {total:,}</strong> detector batches complete · <strong>{b.get('positive',0):,}</strong> bulk triggers before review</p>
<progress value="{n}" max="{total}"></progress>
<p>The frozen footprint includes {m.get('galaxy_sectors',0):,} galaxy-sector pairs. Repeated visits and detector overlaps are counted separately. Counts exclude partial scans. No rate constraint has been established.</p>
<nav><a href="protocol.html">Frozen protocol</a><a href="manifest.csv">Footprints</a><a href="ranges.csv">Frame ranges</a><a href="overlap.csv">Prior coverage</a><a href="notes.html">Methods and restart</a></nav>
<h2>Most recent batches</h2>
<section>{table(['Sector','Camera–CCD','Searched','Edge','Positive','Negative','Reverse','Offset'],[[r[k] for k in ['sector','det','searched','edge','positive','negative','reverse','displaced']] for r in batch[:8]])}</section>
<p><a href="batches.csv">All batches</a> · <a href="ledger/">Field and trigger ledgers</a></p>
<h2>Candidate review</h2><p>{esc(s.get('review','Pending'))}</p>
<p><a href="vet/checks.csv">Bulk review ledger</a> · Catalog counts refer to the query cone. Missing responses and empty queries provide no photometric limit.</p>
<details><summary>Review records including provisional scans</summary><ul>{''.join(verdicts)}</ul></details>
<h2>Pixel injection tests</h2>
<section>{table(['Sampling','Shape','Recovered','Wilson 95%'],controls)}</section>
<p>Matched slow and flare injections indicate false alarms. Backgrounds repeat within groups. See <a href="validation.csv">all strata</a> and <a href="sn.json">SN 2018fhw calibration</a>.</p>
<h2>Operations</h2>
<p>Last analysis at {esc(la.get('utc','pending'))} · Sector {la.get('sector','—')} detector {la.get('det','—')} · {la.get('searched',0)} searched.</p>
<p>Most recent deferral · Sector {ld.get('sector','—')} detector {ld.get('det','—')} at {esc(ld.get('utc','—'))}. Eligible to retry from {esc(ld.get('eligible_again_utc','—'))}. Earlier retries may already have completed.</p><p>{esc(s['next'])}</p>
<p><code>{esc(s['invocation'])}</code></p>
<p>{esc(' · '.join(s.get('errors',[])))}</p>
<details><summary>Full checkpoint and staged frame counts</summary><pre>{esc(body)}</pre></details></html>"""
