"""Cross-check the candidate moving object against SkyBoT at the spacecraft."""
from calibration import P,pd,json,np,atomic,sha,get,save,open_detector
from astropy.time import Time
from astropy.coordinates import SkyCoord
import astropy.units as units
from urllib.parse import urlencode
from archive import utc
import sys
base='vet/36_1-3_12610406'
def separation(txt,ra,dec):
    for line in txt.splitlines():
        row=[x.strip() for x in line.split('|')]
        if row[0]=='1683':
            predicted=SkyCoord(row[2],row[3],unit=(units.hourangle,units.deg))
            return float(predicted.separation(SkyCoord(ra,dec,unit='deg')).arcsec)
def check(query=False):
    points=pd.read_csv(base+'_track.csv')
    z=json.loads(P(base+'_0.json').read_text())['checks']['SkyBoT']
    raw=P('cache/vet-'+sha(z['url'].encode())).read_bytes()
    assert sha(raw)==z['sha']
    nominal=[float(np.interp(2295.875,points.btjd,points[k])) for k in ['ra','dec']]
    out=dict(nominal_btjd=2295.875,nominal_coord=nominal,nominal_separation_arcsec=separation(raw.decode(),*nominal),nominal_query=z,comparison=[])
    p=P('cache/36_185.527937_-15.98406_21.zip')
    if p.exists():
        assert sha(p.read_bytes())==json.loads(P(base+'_track.json').read_text())['sha']
        with open_detector(p,'1-3') as h:
            d=h[1].data
            for i in [0,5,10,20,39]:
                row=points.iloc[i]
                j=np.nanargmin(abs(d['TIME']-row.btjd))
                assert abs(d['TIME'][j]-row.btjd)<1e-7
                jd=float(Time(d['TIME'][j]-d['TIMECORR'][j]+2457000,format='jd',scale='tdb').utc.jd)
                url='https://ssp.imcce.fr/webservices/skybot/api/conesearch.php?'+urlencode({'-ep':f'{jd:.7f}','-ra':f'{row.ra:.6f}','-dec':f'{row.dec:.6f}','-rs':360,'-mime':'text','-observer':'@tess','-output':'object'})
                out['comparison'].append(dict(index=i,btjd=row.btjd,utc_jd=jd,ra=row.ra,dec=row.dec,url=url))
        atomic('vet/castafiore_times.json',json.dumps(out,indent=1))
    else:out=json.loads(P('vet/castafiore_times.json').read_text())
    print(out['nominal_separation_arcsec'])
    if not query:return
    for item in out['comparison']:
        path=P('cache/vet-'+sha(item['url'].encode()))
        if item['index']==0:
            import ast
            lines=P('scratch/castafiore.log').read_text().splitlines()
            failed=next((line.split(item['url']+' ',1)[1] for line in lines if item['url']+" b'# Flag: -1" in line),None)
            if failed:
                item.update(unavailable=ast.literal_eval(failed).decode())
                continue
        if not path.exists():
            b=get(item['url'],2000000)
            if not b or not b.startswith(b'#') or b'Flag: -1' in b:
                item.update(unavailable=b.decode(errors='replace')[:400] or 'empty response')
                print(utc(),item['url'],b[:400],flush=True)
                continue
            save(path,b)
        b=path.read_bytes()
        item.update(sha=sha(b),preview=b.decode()[:1800],separation_arcsec=separation(b.decode(),item['ra'],item['dec']))
        print(utc(),item,flush=True)
        atomic('vet/castafiore_positions.json',json.dumps(out,indent=1))
if __name__=='__main__':check('--query' in sys.argv)
