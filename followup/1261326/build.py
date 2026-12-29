from evidence import *
import base64,html
def img(name):
 return 'data:image/svg+xml;base64,'+base64.b64encode((out/(name+'.svg')).read_bytes()).decode()
def link(url,title):
 return '<a href="'+html.escape(url,quote=True)+'">'+html.escape(title)+'</a>'
def result(k):return json.loads((out/(k+'.json')).read_text())
ext=result('external')
checks=read(prefix+'_0.json')['checks']
links=[link(dense['url'],'TESSCut 21×21'),link(result('assessment')['wide_url'],'45×45'),link(rec['url'],'Sector 9')]
links.extend(link(a['url'],k) for k,a in {**checks,**ext}.items())
page="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>GLADE+ 1261326 · Sector 36 signal review</title>
<style>
body{margin:auto;max-width:940px;padding:4vw;background:#fafaf7;color:#193343;font:17px/1.55 system-ui}
header{border-top:6px solid #00685e;padding-top:1.4em}small,a,h2{color:#00685e}
h1,h2{line-height:1.12;letter-spacing:-.03em}h1{font-size:clamp(2rem,5vw,3.3rem);margin:.4em 0}
h2{margin:1.5em 0 .5em}p,li{max-width:80ch}aside,pre{background:#e1f1eb;padding:1.1em;border-left:4px solid #00685e}
figure{margin:1.6em 0}img{width:100%;display:block}figcaption,footer{font-size:.92em;color:#435967;margin-top:.7em}
div{overflow:auto}table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
td,th{text-align:right;padding:.45em;border-bottom:1px solid #cbd6d4}td:first-child,th:first-child{text-align:left}
th{background:#e8edeb}code,pre{overflow-wrap:anywhere;white-space:pre-wrap;font-size:.88em}li{margin:.6em 0}
@media print{body{font-size:11pt}figure,table{break-inside:avoid}}
</style><body>
<header><small>PRIVATE REVIEW &nbsp; / &nbsp; TESS 36 · CAMERA 1 · CCD 1 &nbsp; / &nbsp; EVENT 0</small>
<h1>GLADE+ 1261326</h1>
<p>BTJD 2294.875 · 21 March 2021, approximately 08:51 UTC · ICRS 167.876877°, −18.289417° · catalog distance 50.71 Mpc</p></header>
<aside><strong>Disposition — likely instrumental. Retain the trigger in the ledger and deprioritize it for astrophysical follow-up.</strong>
An earlier background disturbance predicts essentially the entire aperture excursion. The strongest positive pixels change substantially when the extended scene is modeled. A smaller, delayed excess at the galaxy remains possible. No independent observation establishes a transient or its nature.</aside>
<h2>What triggered the search</h2>
<p>The 3×3 aperture centered one column and one row above the rounded galaxy coordinate passed the frozen search. Fluxes below are in electrons per second. Peak contrast subtracts the median of seven occupied bins from 3 to 0.75 days before the selected quarter day. BTJD is BJD on the TDB scale minus 2457000. The UTC estimate removes the interpolated barycentric correction.</p>
<div><table><tr><th>Sampling</th><th>Good / total</th><th>Contrast</th><th>Noise</th><th>Nominal S/N</th></tr>
<tr><td>Survey</td><td>277 / 292</td><td>54.38</td><td>8.72</td><td>6.24</td></tr>
<tr><td>Full cadence</td><td>3290 / 3477</td><td>56.64</td><td>9.09</td><td>6.23</td></tr></table></div>
<p>Replaying the pinned scorer reproduced all 3,420 saved aperture values exactly across 95 bins and 18 apertures per sampling. The wider 45×45 cutout matched every overlapping 21×21 pixel in all 3,477 frames. These comparisons reuse the same exposures. New sector 36 and 9 ZIP hashes differ from the archived hashes for unknown reasons. Agreement applies to extracted measurements. The nominal scores omit selection and systematic uncertainty.</p>
<h2>Why the comparison aperture goes negative</h2>
<p>The survey comparison five columns farther along detector x fell by 17.94 robust noise units. Its correlation with the trigger was −0.904, and −0.910 at full cadence. Nearby apertures change sign across the image. The table gives full-cadence contrasts at detector offsets from the rounded host.</p>
<table><tr><th>Row / column</th><th>−4</th><th>+1</th><th>+6</th></tr>
<tr><td>+6</td><td>−14.4</td><td>−21.6</td><td>−39.9</td></tr>
<tr><td>+1</td><td>+7.3</td><td><strong>+56.6</strong></td><td><strong>−24.2</strong></td></tr>
<tr><td>−4</td><td>+25.4</td><td>+9.7</td><td>−2.8</td></tr></table>
<p>Sky brightness reached 8.2 times typical on this detector. Local and detector sky tracked each other (r = 0.991). Absolute trigger excursions tracked the median absolute standardized comparison signal in 81 other selected fields (r = 0.863, days −3 to +4). The saved diagnostic counts 608 fields near threshold within half a day. Selection and shared pixels prevent a false-alarm probability from these controls.</p>
<p>Good frames are absent between 2292.856 and 2293.801 and again between 2294.092 and 2294.752. From the last occupied bin before the second gap to the trigger, local sky fell from 1563 to 661 per pixel. The selected aperture went from −22.2 to +56.6 and its comparison from +7.0 to −24.2. The corrected central pixel barely changed (+4.53 to +4.79), while its neighbor one row lower flipped from +9.91 to −14.70. Sky reached 110 by 2296.125. The gap hides the onset.</p>
<figure><img src="%TIME%" alt="Two high-sky episodes with opposite aperture changes and weak or negative point fits"><figcaption>Earlier disturbance and trigger. Gray spans show gaps in usable cadences. The middle row scales the comparison by −2.439. The bottom row fits a compact profile after spatial matching.</figcaption></figure>
<p>We fitted a straight line between the two aperture series using only 17 earlier bins at 2281.625–2285.625. The slope was −2.439 (leave-one-out range −2.58 to −2.40, r = −0.988). Applied at the trigger, this predicts <strong>+59.09 against +56.64 observed</strong>. Subtracting the prediction bin by bin and recomputing the baseline gives −5.65 against a scaled median absolute deviation of 9.07 outside ±4 days. Medians do not distribute over subtraction. The residual fade fit gives +7.51.</p>
<p>At 2281.875 the same apertures gave +58.1 and −20.6. Against a quiet 2284–2291 reference, that stamp and the trigger correlate at 0.920 outside the central 5×5 but only 0.305 inside. This earlier episode was selected retrospectively. It supports a recurring background pattern while leaving uncertainty in the core.</p>
<h2>Does a point source survive scene matching?</h2>
<p>Changing illumination plus small shifts or blurring of a bright galaxy can leave positive and negative lobes after reference subtraction. Outer gradient coefficients changed by +0.143 in y and +0.091 in x. These are image-based proxies. Spacecraft telemetry and a unique physical cause remain unverified.</p>
<p>We removed each wide frame’s median sky, combined quarter days by median and used a reference from more than four days away. We fitted a quadratic surface plus alternative scene terms outside the central 11×11, excluding the outer two pixels, downweighting bright structure and clipping residuals in three iterations. The flexible kernel uses 25 shifted copies of the reference. The point fit uses a normalized Gaussian of width 0.85 pixels and a local plane.</p>
<div><table><tr><th>Spatial model</th><th>Selected aperture</th><th>Point at rounded center</th></tr>
<tr><td>Surface alone</td><td>−69.27</td><td>+59.86</td></tr>
<tr><td>With gradients</td><td>+3.40</td><td>+48.78</td></tr>
<tr><td>Gradients and scale</td><td>−13.49</td><td>+28.47</td></tr>
<tr><td>Full kernel</td><td>−15.39</td><td>+6.22</td></tr></table></div>
<figure><img src="%STAMPS%" alt="Three peak difference images on the same scale showing the dependence of the positive core on scene correction"><figcaption>Red indicates excess and blue deficit. The square marks the selected aperture, the cross the galaxy coordinate. Colors saturate at ±22 per pixel. Each pixel has its own median baseline.</figcaption></figure>
<p>With the kernel, host-centered 3, 5 and 7 pixel square apertures give −9.37, −6.03 and −11.88. At the WCS position (+0.097, +0.214), the point contrast is −0.66, or −2.43 with a nearby star’s measured profile. At (+1,+1) it is −34.33. Omitting each of five bright patches in turn gives host peaks from about −6 to +7. Adding local reference gradients and curvature to the point fit reduces the positive lobes at (0,−1) and (−1,−1) from +23.55 and +23.85 to +4.29 and −9.03. That fit gives a host peak of −6.43 and fade amplitude +6.32.</p>
"""
page+="""
<h2>How much fading could be real?</h2>
<p>Host flux relative to the distant reference runs −0.55, +3.07, +11.73, +7.63, +1.20 over the first five quarter days including the trigger. Its maximum comes half a day late. A diagnostic template assumes a 0.45 day linear rise and a 1.6 day exponential decay. The fit uses days −3 to −0.75 and 0 to +4, so the data do not constrain the assumed rise. The table reports host amplitudes from the kernel fit.</p>
<div><table><tr><th>Time model</th><th>Amplitude</th><th>Conditional 95% interval</th></tr>
<tr><td>Linear drift</td><td>10.64</td><td>1.57 to 19.85</td></tr>
<tr><td>Plus background sky</td><td>10.57</td><td>1.27 to 19.99</td></tr>
<tr><td>Plus quadratic term</td><td>5.73</td><td>−6.28 to 17.99</td></tr>
<tr><td>Plus post-gap step</td><td>24.94</td><td>5.59 to 44.58</td></tr>
<tr><td>Plus gradient proxies</td><td>63.40</td><td>37.77 to 88.63</td></tr></table></div>
<p>Each alternative adds terms to the linear model. We flipped residual signs 4,000 times in blocks of up to three bins, breaking blocks at gaps. Dropping one block at a time gives 4.86–17.59 for linear drift. The pointing regressors nearly duplicate the template (variance inflation factor 25.9). The intervals condition on the model, selected epoch and assumed short correlation time. They omit the search trials and model choice.</p>
<p>Thirty overlapping time shifts away from the event give a scaled MAD of 3.08. They poorly represent this high-sky gap. At the same time five structured comparison positions give −23.0, +29.0, −9.0, +3.4 and −3.7 (scaled MAD 10.5). Five lower-background positions give −1.29 to +0.37. Each has its own mask and fit. These positions share the detector disturbance and differ from the galaxy. The positive linear fit is comparable to scatter on structured scenes.</p>
<h2>Could the subtraction erase a real source?</h2>
<p>We added sources before preprocessing and subtracted the corresponding no-injection measurement. The 42 pairs cover 12 sites, including the galaxy and trigger, with a recentered stellar profile from (−8,+11) or subpixel Gaussians of width 0.65 and 1.05 pixels. All sites received 75 e⁻/s trials and the galaxy and trigger also received 150 e⁻/s trials.</p>
<ul><li>With the correct profile the kernel retained 95.6–102.5% of the ideal binned peak and 98.2–101.1% of the fade. A fixed 0.85-pixel fit retained 69.6–131.0% of the peak. Profile and position matter.</li>
<li>Five paired tests of the local gradient and curvature fit recovered 97.4–99.1% of injected peak flux. In six tests of the earlier-episode correction, the selected aperture retained 97.7–100.7% of ideal aperture signal for host injections and 75.1–96.3% for injections near (+1,+1).</li></ul>
<p>These results argue against wholesale self-subtraction at the tested brightnesses. They give no calibrated completeness or upper limit for a much fainter source. Simulations used a fixed epoch and steady profile without added source shot noise.</p>
<h2>Foreground motion and independent coverage</h2>
<p>In six hourly groups of six exposures the strongest local fitted pixel alternated between (0,−1) and (−1,−1). We tested positive constant-flux tracks in a 13×13 region after projecting out a plane, reference gradients and curvature. The grid spans nine integer starting centers at the bin midpoint, 16 directions and speeds 0.25, 0.5, 1 and 1.5 pixels per hour. The best moving fit explained 0.18% of residual squared signal versus 0.19% stationary. A 75 e⁻/s artificial track recovered the correct +x direction and 1 pixel per hour, with paired flux 74.1. This limited test disfavors a bright crossing. It can miss faint, off-grid, accelerating or variable objects.</p>
<ul>
<li><strong>SkyBoT unavailable.</strong> All three 480″ cones for the TESS observer at the UTC epoch and ±0.45 day returned flag −1. The service said the epochs were outside its database. Two intermediate empty responses also carry no exclusion. No catalog clearance is possible.</li>
<li><strong>ZTF unresolved.</strong> The 60″ IRSA light-curve query covering ±40 days timed out on all three attempts. Neither exposure coverage nor a limiting magnitude is known. ATLAS, ASAS-SN epoch photometry, TNS and Fermi lack verified event constraints here.</li>
<li><strong>Blending and variability.</strong> Eight Gaia DR3 rows lie within 75″. The nearest is 0.694″ away at G = 17.97 with variability information unavailable. Saved VSX, ASAS-SN variable and AGN catalog queries returned zero rows. A blended variable or galaxy nucleus could contribute to the weaker residual. Catalog absence cannot exclude that.</li>
<li><strong>Other TESS epochs.</strong> Sector 9 independently samples another season. All 94 saved bins from 1,084 good cadences reproduced exactly. The smoothed peak of −56.69 relative to a median of −75.39 is only 1.1 scaled MAD (17.05) higher. The different extraction and noise limit recurrence inference. Sectors 63, 90 and 100 are footprint matches only.</li>
<li><strong>Other messengers.</strong> Saved GraceDB and GWTC checks yielded no temporal match. Swift GRB 210321A was 103.8° away and eight Swift times were missing. These checks supply no coincident confirmation.</li></ul>
<aside><strong>What would change the disposition?</strong> Revisit with contemporaneous independent forced photometry and exposure depths, a spacecraft-centered ephemeris covering the gap, or a persistent compact residual under telemetry-constrained pointing and a calibrated detector response. Test weaker and delayed injections at comparable high-background gaps before setting any flux limit. The present evidence supports a shared scene disturbance and leaves the origin of the small residual unresolved.</aside>
<h2>Evidence and reproduction</h2>
<p>Private branch <code>vet-1261326</code> · pinned input <code>effc30c7b7174c2440b7bdc7e65d49673acba518</code>. All additional models are post-selection diagnostics. The frozen survey and ledger are unchanged.</p>
<p>Run from the checkout root with the versions in <code>followup/1261326/requirements.txt</code>. The first command checks the archived evidence. The second requires the three matching local ZIPs in cache and recreates ten numerical products in a temporary directory. Neither uses the network.</p>
<pre>.venv/bin/python followup/1261326/verify.py --report
OPENBLAS_NUM_THREADS=1 .venv/bin/python followup/1261326/verify.py --recompute</pre>
<p>In this folder, inputs.json and peer_hashes.json pin the source records. replay.json records archive and pixel digests. assessment.json, series.json and signature.json document the sky and scene comparisons. robust.json, stability.json, injections.json, dipole.json and motion.json retain model and control results. external.json and failed.log.txt retain coverage evidence. checksums.json covers the review products. figures.py and build.py regenerate the figures and this document. Raw images stay outside Git.</p>
<p>Primary queries recorded during the review · %LINKS%</p>
<footer><a href="https://mast.stsci.edu/tesscut/docs/getting_started.html">MAST TESSCut</a> · <a href="https://ssp.imcce.fr/webservices/skybot/howto/conesearch/">IMCCE cone search</a> · <a href="https://irsa.ipac.caltech.edu/docs/program_interface/ztf_lightcurve_api.html">IRSA light curves</a></footer>
</body></html>
"""
page=page.replace('%TIME%',img('time')).replace('%STAMPS%',img('stamps')).replace('%LINKS%',' · '.join(links))
tmp=out/'report.tmp'
tmp.write_text(page)
tmp.replace(out/'report.html')
write('checksums.json',{p.name:sha(p.read_bytes()) for p in sorted(out.iterdir()) if p.is_file() and p.name not in ['checksums.json','status.json']})
s=result('status')
s.update(sector=36,camera=1,ccd=1,event_index=0,disposition='Likely instrumental. Retain in ledger, deprioritize. Weak delayed residual unresolved.',
         independent_confirmation=False,skybot='Unavailable at all three epochs',ztf='Three read timeouts',
         recurrence='Sector 9 weak contrast, no calibrated exclusion',motion='No preferred moving track on tested grid',
         checks=dict(reproduced_products=10,aperture_values=3420,max_abs_error=0,paired_injections=42),
         report='report.html',report_sha256=sha(page.encode()))
write('status.json',s)
