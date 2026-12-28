"""Keep individual review notes independent of concurrent archive updates."""
from checkpoint import P,atomic,html
import csv
def notes():
    result={}
    for path in P("vet").glob("*_notes.tsv"):
        base=path.stem.removesuffix('_notes')
        table=P('vet')/(base+'_cluster.csv')
        if not table.exists():continue
        cases={r['event']:r for r in csv.DictReader(table.open())}
        for uid,note in csv.reader(path.open(),delimiter='\t'):
            key=base+'_'+uid+('_0' if '_' not in uid else '')
            assert key in cases and key not in result
            result[key]=(note,cases[key])
    return result
def render(records):
    rows=[]
    for key,(note,row) in sorted(records.items()):
        links=[]
        for label,suffix in [('Images','.html'),('Checks','.json'),('Timing','_diagnostics.json'),('Pointing','_pointing.json'),('Compact fit','_compact.json'),('Native photometry','_native.json')]:
            if P('vet/'+key+suffix).exists():links.append(f'<a href="{key}{suffix}">{label}</a>')
        if key in ('38_2-4_1152199_0','38_2-4_14053526_0'):links.append('<a href="pre_gap38.html">Image shape</a>')
        base,uid,j=key.rsplit('_',2)
        if uid in ("7223009","15469193"):links.append(f'<a href="{uid}.html">Repeat comparison</a>')
        for label,suffix in [('Corner replay','_corners.json'),('Variable star','_vsx_light.csv'),('Periodic light','_oscillations.json'),('Stellar fit','_stellar.json')]:
            file=base+'_'+uid+suffix
            if P('vet/'+file).exists():links.append(f'<a href="{file}">{label}</a>')
        if P('vet/'+key+'_profile_fixed.csv').exists():links.append(f'<a href="{key}_profile_fixed.csv">Fixed light</a>')
        if key=="36_4-1_8901961_0":links.append('<a href="8901961.html">Outburst comparison</a>')
        if key=="37_1-2_1153264_0":links.append('<a href="1153264.html">Dwarf nova localization</a>')
        if key.startswith("37_4-3_7150195_"):links.append('<a href="7150195.html">Map comparison</a>')
        if key in {"37_1-3_1195142_0","36_4-4_7222587_0"}:links.append('<a href="stellar.html">Stellar check</a>')
        if key in {"36_1-1_11174680_0","36_4-3_7132798_0"}:links.append('<a href="sky_profiles.html">Illumination check</a>')
        if j=='0' and P(f'vet/{base}_{uid}_track.json').exists():
            links.append(f'<a href="{base}_{uid}_track.csv">Motion track</a>')
        if P(f'vet/{base}_{uid}_pair.json').exists():
            links.append(f'<a href="{base}_{uid}_pair.json">Paired peaks</a>')
        morph=base+'_'+('' if j=='0' else j+'_')+uid+'_morphology.json'
        if P('vet/'+morph).exists():links.append(f'<a href="{morph}">Pixel model</a>')
        cells=''.join('<td>'+html.escape(row[k] or '—') for k in ('btjd','offset_z','peer_abs_corr','dense'))
        rows.append(f'<tr id="{key}"><td>{key}<br>{" · ".join(links)}{cells}<td>{html.escape(note)}')
    atomic('vet/individual.html',"""<!doctype html><meta charset=utf-8><title>Individual trigger review</title>
<style>body{font:16px/1.5 system-ui;color:#193549;margin:4%}p{max-width:82ch}table{border-collapse:collapse}td,th{text-align:left;padding:.6em;border-bottom:1px solid #ccd}tr:target{background:#fff3cf}td:last-child{width:42%}a{color:#00625d}</style>
<h1>Individual trigger review</h1><p><a href="original121.html">Review of the original 121 open triggers</a></p>
<p>These are provisional interpretations. Follow the image and query links to inspect each case. See <a href="checks.csv">outstanding checks</a>. Missing records and zero catalog returns cannot establish a physical absence.</p>
<p>Offset gives the signed peak contrast in the corresponding aperture five pixels to the right, divided by its scaled median absolute deviation. Peer correlation compares absolute deviations of the trigger aperture with the median absolute standardized excursions of other triggered fields’ displaced central apertures from three days before to four days after peak. The trigger host is excluded. Shared pixels and selection effects limit independence.</p>
<p>The compact fit compares a 9×9 full-cadence peak difference against a plane, reference image and its gradients, then adds a Gaussian at the selected aperture with three trial widths. Fraction is the proportional reduction in squared residuals. This is descriptive only. Crowding, source offset and fitting away source light can all weaken this measure.</p>
<p>Dense matches require a passing full-cadence event within 0.75 day and 1.5 pixels. Offset indicates temporal agreement alone. Local contrast subtracts the surrounding median in a 7×7 patch. The pixel regression uses neighboring pixels trained beyond four days from the peak. Both diagnostics can suppress real signals. None changes the frozen selection.</p>
<table><tr><th>Event<th>BTJD<th>Offset<th>Peer correlation<th>Dense<th>Assessment"""+''.join(rows)+'</table>')
if __name__=='__main__':render(notes())
