"""Display sky, displaced signal and full cadence status beside repeat positions."""
from checkpoint import P,atomic
import csv
def refresh():
    data={r['event']:r for f in P('vet').glob('*_cluster.csv') for r in csv.DictReader(f.open())}
    pairs=list(csv.DictReader(open('vet/cross_positions.csv')))
    ordered=sorted(pairs,key=lambda r:(r['both_persist']!='True',float(r['arcsec'] or 'inf')))
    rows=[]
    close=high=0
    for r in ordered:
        x,y=[data[r[c]] for c in ['event1','event2']]
        near=r['both_persist']=='True' and float(r['arcsec'] or 'inf')<=21
        close+=near
        high+=near and min(float(v['sky_ratio']) for v in (x,y))>=2
        def info(v):
            k=v['event']
            return f"""<td><a href="{k}.html">{k}</a><td>{v['sky_ratio']}<td>{v['offset_z']}<td>{v['local_flux']}<td>{v['dense']}"""
        rows.append(f"""<tr><td>{r['arcsec'] or 'unknown'}<td>{r['both_persist']}{info(x)}{info(y)}""")
    cols='<th>Event<th>Sky ratio<th>Offset z<th>Local light<th>Dense'
    atomic('vet/cross_context.html',f"""<!doctype html><meta charset=utf-8><title>Positions of repeat triggers</title>
<style>body{{margin:3%;font:16px/1.55 system-ui;color:#18384a}}p{{max-width:76ch}}table{{border-collapse:collapse}}th,td{{padding:.5rem;border-bottom:1px solid #d3dfe6;text-align:right}}th{{position:sticky;top:0;background:#e6f2f4}}a{{color:#075960}}</style>
<h1>Do the peaks repeat at the same position?</h1>
<p>Of {len(rows)} event pairs in different sectors of the same catalog host, {close} are within 21 arcseconds and both survive omission of the first bin after the longest gap. In {high} of those pairs the sky at each peak was at least twice the detector reference. Check <a href="8901961.html">8901961 and ASASSN-14jd</a> for an example of recurrent stellar light.</p>
<p>See <a href="7223009.html">7223009</a> for a close mean alignment that depends on averaging two half-day positions. The one-pixel scale and sky comparison are descriptive review aids. They do not change the selection. Centroids use positive residuals and detector reference coordinates. Blends, image motion and extended residuals can shift them. Pairs sharing an event or the same image samples are dependent. Negative local light means the surrounding pixels are brighter per pixel than the aperture. Offset z measures the signed signal at the displaced aperture.</p>
<p><a href="cross_positions.csv">Coordinates</a> · <a href="split_centroids.csv">Separate half-day centroids in arcseconds</a> · <a href="cross_sector.csv">Peak and gap times</a> · <a href="shared_events.csv">Identical samples</a> · <a href="repeat_visits.html">Other visits</a></p>
<table><tr><th>Arcsec<th>Both persist{cols}{cols}{''.join(rows)}</table>""")
    print(len(rows),close,high)
if __name__=='__main__':refresh()
