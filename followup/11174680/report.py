"""Build an offline, standalone review with inline figures and source provenance."""
from cut import *
from base64 import b64encode
from html import escape
import csv
def fig(name,caption):
    src=b64encode(P(name+'.png').read_bytes()).decode()
    return f'<figure><img alt="{caption}" src="data:image/png;base64,{src}"><figcaption>{caption}</figcaption></figure>'
def table(headers,rows):
    return '<section><table><thead><tr>'+''.join(f'<th>{v}</th>' for v in headers.split('|'))+'</tr></thead><tbody>'+''.join('<tr>'+''.join(f'<td>{v}</td>' for v in row)+'</tr>' for row in rows)+'</tbody></table></section>'
m=read('metrics.json')
s=read('status.json')
fits=list(csv.DictReader(open('masks.csv')))
def amplitude(window,method,pos):
    return next(float(r['fitted_flux']) for r in fits if (r['window'],r['method'],r['position'],r['mask'])==(window,method,pos,'none'))
series=table('Good interval · BTJD|Frames|Sky Δ|Feature before|Feature after|Host after',
 [[f"{d['start']:.4f}–{d['end']:.4f}",d['n'],f"{d['sky']:.1f}",*[f'{amplitude(k,style,pos):+.2f}' for style,pos in [('raw','feature'),('slope','feature'),('slope','host')]]] for k,d in m['windows'].items()])
sources=[]
for n in [36,9,89,100]:
    d=read(f'product{n}.json')
    sources.append((f'TESS S{n}',d['url'],d['sha256']))
for d in read('optical.json')+read('references.json'):
    sources.append((d['band']+' '+d['day'],d['url'],d['sha']))
for label,d in [('ZTF catalog',read('ztf.json')),('Gaia',vet('_0')['checks']['Gaia'])]:
    sources.append((label,d['url'],d['sha']))
links=''.join(f'<li><a href="{escape(url)}">{label}</a> <code>{digest}</code></li>' for label,url,digest in sources)
page="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>GLADE+ 11174680 · TESS S36 event 0</title>
<style>
body{max-width:930px;margin:auto;padding:4% 5%;font:17px/1.56 system-ui;color:#183449}
header{border-top:6px solid #03786e;padding-top:1rem}h1,h2{line-height:1.12;letter-spacing:-.025em}h1{font-size:clamp(2rem,5vw,3rem)}h2{margin-top:2em;border-top:1px solid #a6c4c6;padding-top:1em}
p,li{max-width:83ch}strong,a,b{color:#00635c}aside{background:#e6f5f1;padding:1em;border-left:5px solid #007669}figure{margin:2em 0}img{width:100%}figcaption,small,details{font-size:.88em}section,pre{overflow:auto}table{width:100%;border-collapse:collapse;font-size:.89em;font-variant-numeric:tabular-nums}th,td{text-align:right;padding:.5em;border-bottom:1px solid #d5e0e2}td:first-child,th:first-child{text-align:left}th{background:#183449;color:white}tr:nth-child(even),pre{background:#f1f6f7}pre{padding:1em}code{overflow-wrap:anywhere}li{margin:.55em 0}summary{cursor:pointer} @media print{body{font-size:10pt}figure,table{break-inside:avoid}section{overflow:visible}}
</style><body>
<header><b>PRIVATE REVIEW &nbsp; / &nbsp; GLADE+ 11174680 &nbsp; · &nbsp; EVENT 0</b>
<h1>The same two pixels respond to bright sky twice</h1>
<p>TESS sector 36 · Camera 1 · CCD 1 · BTJD 2293.875<br>Host coordinates 161.981832°, −17.215711° · Catalog distance 117.33 Mpc, flag 1</p></header>
<aside><strong>Disposition — reject this trigger as a likely background-dependent image residual.</strong> A model trained on an earlier bright-sky episode predicts the changing pixel pattern 13 days later. After correction, no persistent point-like fade survives at the host or the apparent feature. Independent ZTF images provide no robust counterpart. A fainter superposed transient remains possible. This review makes no change to the survey.</aside>
<h2>What triggered the search</h2>
<p>The frozen 3×3 aperture centered at (−1, −1) rose by 14.188 e⁻/s against a robust scatter of 1.554, scoring 9.13. Full cadence gives 14.864 against 0.996, scoring 14.93 at the same location and time. These scores share exposures and correlated backgrounds. Neither is a Gaussian discovery significance. Attributing the bulk flux entirely to the host would imply M ≈ −17.79 with the 20.44 zero point and no aperture or extinction correction. The image evidence undermines that attribution.</p>
<p>The 21×21 TESSCut product has 3,477 frames, 3,290 usable in the central 17×17 region and 95 occupied quarter days. Matching FFI names and ledger times selects 277 good frames of 292 sampled. All 18 saved aperture series reproduce exactly in both regimes. The regenerated ZIP hash differs from the recorded hash. This verifies extracted photometry, without verifying the original archive bytes or individual full-frame checksums.</p>
<h2>The rise is unobserved across a gap</h2>
<p>No frames span BTJD 2292.85612 to 2293.80055. The nominal bin center is only 1.79 hours after sampling resumes. After 43 usable frames another quality interruption runs from 2294.09221 to 2294.75193. The named peak is a bin center. The actual time of onset and the peak profile are uncertain.</p>
"""+fig('sequence','Individual frames. Gray points are flagged. Red marks (0, −1) and green (−1, −1). The shaded interval is the trigger bin. Earlier residuals are in sample. The later interval tests transfer.')+"""
<p>Subtract the median of 286 good pre-event frames from −3 to −0.75 day, then the per-frame median change in a square annulus at radii 4–7 pixels. Fit each residual pixel against this sky change through zero on the first 31 rising and 158 falling frames separately. Transfer those slopes to frames before and after BTJD 2294.3, inside the quality interruption. The rising control spans +997 to +2,236 e⁻/s per pixel. Applying it down to +575 involves extrapolation. The split and model were chosen after inspecting this event.</p>
"""+table('Response per sky unit|Earlier rise|Event rise|Earlier fall|Event fall',[[label,*[f"{m['slopes'][k][pix][0]:.5f}" for k in ['first_rise','event_rise','first_fall','event_fall']]] for pix,label in [('hot','Pixel (0, −1)'),('left','Pixel (−1, −1)'),('bright','Pixel (0, +1)')]])+"""
<p>For the two positive pixels over good frames in 2293–2296, RMS falls from 38.37 to 2.64 e⁻/s. The model removes 99.53% of squared signal about zero. Seven nearby sky levels from the earlier interval give 99.43%. Three earlier spatial components fitted using outer pixels alone give 99.08%. These descriptive checks share the input images. They cannot identify the exact instrumental mechanism.</p>
<p>At ±0.5 day, 657 of 675 searched fields on this detector show a threshold maximum in at least one mode. The median count across 95 bins is one. There are 45 positive, 23 negative, 64 displaced and 11 reversed passes, with 92 distinct control IDs. This is evidence for a common disturbance. It cannot rule out an unrelated simultaneous source.</p>
<h2>The bright neighbor and the changing pixels</h2>
"""+fig('stamps','Detector coordinates relative to the rounded host pixel. The cross marks the galaxy and the circle marks the bright Gaia neighbor. The residual color scale is eight times more sensitive. Return follows the quality interruption.')+"""
<p>The host lies at (+0.213, +0.043) pixel. Gaia 3556836522908032256, G 15.57, lies 26.96 arcsec away at (−0.005, +1.331). The bright pixel one row above center is outside the triggering aperture. It changes by −7.96 e⁻/s after frozen correction. One row below, (0, −1) and (−1, −1) change by +53.78 and +20.83 while (+1, −1) changes by −13.30. Summing per-pixel median contrasts gives +15.75, dropping to −38.04 without the hottest pixel and −58.87 without both. Summing before taking medians gives the different survey statistic.</p>
<p>A Gaussian of fixed width 0.65 pixel plus a plane on the central 7×7 sky-subtracted change places the apparent feature at (−0.278, −0.966), or 161.976576°, −17.219569°, 22.79 arcsec from the host. The 95% marginal ranges from 160 circular six-frame block resamples of peak and baseline are x [−0.334, −0.233] and y [−0.969, −0.957]. These condition on the model. Free width collapses to 0.22 pixel and shifts the center to (−0.462, −0.660). Model uncertainty dominates. Of seven saved Gaia entries within 75 arcsec, a G 20.57 source lies at (+0.561, −1.545), about one pixel from the fitted peak. Catalog positions were not propagated for proper motion. Blends remain unresolved.</p>
<p>The fixed-width fit moves to (−0.724, −1.115) on return, 30.10 arcsec from the host. Earlier bright-sky positions move from (−0.227, −0.954) to (−0.702, −1.110). The repeated change on the same pair favors a background pattern over a foreground track. Those pixels hold 88.6% of the positive central 5×5 contrast versus 28–55% for centered Gaussian templates of width 0.65–1.05 at the feature. Undersampling limits any shape inference.</p>
<p><strong>Translation check.</strong> The x-gradient coefficient is +0.257 against nominal scatter 0.018. The corresponding direct projection drops from +0.258 to +0.026 after sky correction. A separate cubic shift of the pre-event image plus a constant, fitted only to the annulus, gives (−0.103, −0.035) pixel and predicts just +3.63 and +3.52 against +57.26 and +24.03 e⁻/s after scalar sky removal. After the slope correction the fitted shift is (−0.013, +0.031). Neither fit measures spacecraft attitude. Translation alone poorly predicts the pair.</p>
"""
page+="""
<h2>Does a fading point source remain?</h2>
<p>Fit a unit-sum Gaussian of width 0.85 pixel plus a plane at the host and at (−0.3, −1) separately. On the first interval the feature fit changes from +156.15 to +156.00 e⁻/s when the bright neighbor pixel is omitted, or +157.47 when simultaneously fitting the star. Masking the pair gives −41.43 and masking their entire row gives −26.71. Removing the pair increases the noise gain from 3.44 to 5.60. The mask test locates the signal and cannot by itself exclude a real source.</p>
"""+series+"""
<p>Sky change is in e⁻/s per pixel. Fitted amplitudes in e⁻/s are relative to the pre-event image, before and after the earlier slope correction. The first corrected feature value +3.75 exceeds the range −7.47 to +2.17 of 12 overlapping, time-matched spatial controls (scaled MAD 1.71). But alternate sky models yield −5.72 and +5.23, with host estimates −5.67 and +4.30. Adding the fitted shift after sky correction gives feature amplitudes +6.12, −5.75 and −3.84 in the first three intervals. Small residuals depend on processing and lack a consistent positive fade.</p>
<h3>Paired injections test self-subtraction</h3>
<p>Add 24 artificial sources individually to observed pixels before processing, using three positions, 20 or 80 e⁻/s peak, a 0.55-day linear rise and two-day exponential decay. Use pixel-integrated Gaussians of widths 0.65, 0.85 and 1.05 pixel and a shifted, clipped stellar profile measured near (+7, +3) in this cutout. Rerun the filters and subtract the matched result without an injection. Divide the measured increment by the projected input using identical weights. This measures throughput at this epoch. It does not measure discovery efficiency, add photon noise or sample all possible source shapes.</p>
"""+table('Peak transfer|Host|Apparent feature|Bright neighbor',[
['Earlier sky slopes','99.0–100.1%','101.0–102.5%','99.6–101.1%'],
['Nearby sky levels','100.5–101.4%','101.6–102.6%','100.2–101.4%'],
['Outer components','99.6–100.6%','99.5–101.5%','99.7–100.3%'],
['Frozen correction with profile fit','100.7–101.7%','101.1–101.6%','100.9–102.2%'],
['Survey morphology regression with aperture','50.4–99.1%','90.0–101.4%','−43.0–112.6%']])+"""
<p>With the pair masked, slope-corrected host and feature throughput is 98.7–101.6% relative to the same masked projection. This does not restore lost precision. Median operations can give ratios above one. The separate survey morphology regression uses neighboring pixels trained over four days from the event and changes the measured aperture contrast from +14.75 to +6.90. Its median host transfer is 77.8%. Leakage into predictors can attenuate or even reverse an injected change. That regression alone is unsafe as a veto.</p>
<h2>Independent optical observations</h2>
<p>Six archived ZTF cutouts cover the position. Relative to approximate MJD 59293.375, the closest g pair is −1.102 and +0.877 days, and r is −1.140 and +0.942 days. There is no simultaneous image in this set. Register by WCS, normalize with the bright star, cross-convolve with the other epoch’s stellar kernel and measure a 4.5-pixel radius with local sky at 7–10 pixels. Scores below subtract the median of 66 comparison apertures and divide by their scaled MAD. These correlated controls do not model galaxy subtraction errors.</p>
"""+fig('optical','ZTF before, after and star-normalized differences. Teal marks the galaxy, red the apparent feature and gold the neighboring star used for scaling.')+"""
<p>At the feature, g and r scores are +0.49 and −0.01. At the galaxy they are −1.31 and +4.77. The r residual warrants a check, but changing the scale by 4.8% using header zero points reduces it to +2.38. Using references at −3.039 and +11.937 days gives +1.45 and +1.59 with stellar scaling, or +0.71 and +1.60 with headers. A later reference could itself contain light. The effect lies away from the apparent TESS feature and fails the reference and calibration checks. No forced-photometry limit follows.</p>
<p>The saved ZTF catalog query returned 101 points within 60 arcsec after a timeout and retry. The bright neighbor is near g 16.00 and r 15.51 around the gap. Catalog stability at sampled epochs cannot exclude a short flare between visits. The same star enters the image normalization, so those differences alone cannot establish its constancy.</p>
<h2>Repeat visits and remaining uncertainty</h2>
"""+table('TESS sector|Usable frames|Quiet bins / all|Host max / scatter|Star max / scatter',[[k,v['n'],f"{v['quiet']} / {v['bins']}",*[f"{v[z]['peak']:.1f} / {v[z]['mad']:.1f}" for z in ['host','star']]] for k,v in read('repeats.json').items()])+"""
<p>For each visit subtract the temporal reference and the median of four outer rows per column, bin by quarter day and fit the host and neighbor jointly with a plane. Quiet bins have absolute median outer change below 50 e⁻/s. Maxima and robust scatter are in e⁻/s. No large isolated brightening stands out in the quiet bins. These are different epochs, with blending and selection against disturbed intervals. They cannot validate a null at the event time.</p>
<ol><li><strong>Highest value</strong> — seek independent forced optical measurements at both positions with deep pre-event references, several calibration stars and local injection tests on the extended galaxy. A robust coincident excess would warrant reopening.</li>
<li>Fit a calibrated detector point response and independently measured attitude across the interruption. Test motion across the gap against a reliable ephemeris. The saved moving-object evidence gives no secure exclusion. The repeated fixed pixels disfavor a moving source as the dominant cause.</li>
<li>Check remaining transient reports and ATLAS coverage if available. Gaia variability information is incomplete. Zero saved VSX, AGN, ASAS-SN and GraceDB matches and empty temporal gamma and GWTC lists are catalog outcomes only. Eight Swift times are missing. TNS and a complete independent transient census remain unresolved.</li></ol>
<p><strong>Conclusion.</strong> The changing background explains both the concentration of light and the apparent motion. A stellar blend or faint independent transient may remain below the residuals. The data support closing this alert as an image artifact for triage, with no astrophysical identification, rate claim or universal rejection rule.</p>
<h2>Provenance and offline replay</h2>
<p>Private branch <code>vet-11174680</code> · input <code>"""+s['base']+"""</code>. The target ledger, dense series and saved vetting products are pinned in status.json. The S36 ZIP recorded by the survey was <code>"""+s['dense_recorded_sha']+"""</code>. The regenerated files have the hashes below. Reuse the saved cutouts for exact replay. Raw images remain outside Git.</p>
<details><summary>Primary product links and SHA-256 hashes</summary><ul>"""+links+"""</ul></details>
<p>Service documentation for <a href="https://mast.stsci.edu/tesscut/docs/getting_started.html">TESSCut</a>, <a href="https://irsa.ipac.caltech.edu/docs/program_interface/ztf_api.html">ZTF images</a> and <a href="https://irsa.ipac.caltech.edu/docs/program_interface/ztf_lightcurve_api.html">ZTF light curves</a>. All figures are embedded. Opening this file requires no archive requests.</p>
<p>In the repository root use Python 3.12, NumPy 2.3.5, SciPy 1.17.0, Astropy 8.0.3, Matplotlib 3.10.8 and requests. The first check uses only retained files. The remaining commands require cache/target{9,36,89,100}.zip and the six dated FITS files in optical.json and references.json.</p>
<pre>export PYTHONPATH="$PWD" PATH="$PWD/.venv/bin:$PATH"
export OPENBLAS_NUM_THREADS=1 MPLCONFIGDIR="$PWD/cache/mpl"
cd followup/11174680
sha256sum -c SHA256SUMS
python verify.py
for step in baseline measure repeats difference sensitivity inject shift_test figures report
do
    python "$step.py" || exit 1
done
python verify.py --cache</pre>
<p>frames.csv retains cadence flags and individual measurements. pixels.csv, masks.csv, controls.csv, peers.csv and shift.csv document the image tests. transfer.csv contains every paired measurement, repeats.csv the visit comparisons and optical_checks.csv the independent reference tests. The acquisition scripts are separate and unnecessary for cached replay.</p></body></html>"""
tmp=out/'report.tmp'
tmp.write_text(page)
tmp.replace(out/'report.html')
