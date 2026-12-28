from calibration import *
from astropy.time import Time
from urllib.parse import urlencode
def check():
    pre='vet/35_1-1_9678982'
    d=pd.read_csv(pre+'_track.csv').iloc[24]
    with fits.open(cut(135.97314,-11.954024,35,21)[0]) as h:
        r=h[1].data
        i=np.nanargmin(abs(r['TIME']-d.btjd))
        jd=Time(r['TIME'][i]-r['TIMECORR'][i]+2457000,format='jd',scale='tdb').utc.jd
    u='https://ssp.imcce.fr/webservices/skybot/api/conesearch.php?'+urlencode({'-ep':f'{jd:.7f}','-ra':f'{d.ra:.6f}','-dec':f'{d.dec:.6f}','-rs':1200,'-mime':'text','-observer':500,'-output':'basic'})
    raw=get(u,2000000)
    save(P('cache/sky-9678982'),raw)
    print(raw[:550])
    atomic(pre+'_geocenter.json',json.dumps(dict(url=u,sha=sha(raw),result=raw.decode(errors='replace')[:1800],note='Geocentric, parallax uncorrected. No identification from position alone.'),indent=1))
if __name__=='__main__':check()
