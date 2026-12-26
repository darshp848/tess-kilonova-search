from archive import *
from urllib.parse import urlencode
from astropy.coordinates import SkyCoord
import csv
def lookup(ra,dec,gid):
    query=f"SELECT source_id,ra,dec,phot_g_mean_mag,parallax,pmra,pmdec,phot_variable_flag FROM gaiadr3.gaia_source WHERE 1=CONTAINS(POINT('ICRS',ra,dec),CIRCLE('ICRS',{ra},{dec},0.008333333))"
    url='https://gea.esac.esa.int/tap-server/tap/sync?'+urlencode(dict(REQUEST='doQuery',LANG='ADQL',FORMAT='csv',QUERY=query))
    b=get(url)
    rows=list(csv.DictReader(b.decode().splitlines()))
    if not b.startswith(b'source_id'):raise ValueError(b[:140])
    for r in rows:
        r['offset']=float(SkyCoord(float(r['ra']),float(r['dec']),unit='deg').separation(SkyCoord(ra,dec,unit='deg')).arcsec)
    rows.sort(key=lambda r:r['offset'])
    print(len(rows),rows[:2])
    atomic(f'vet/{gid}_esa.json',json.dumps(dict(url=url,sources=rows,sha=sha(b)),indent=1))
if __name__=='__main__':lookup(107.68173,-38.84405,8320903)
def classification():
    query='SELECT source_id,best_class_name,best_class_score FROM gaiadr3.vari_classifier_result WHERE source_id=5565072039775498112'
    url='https://gea.esac.esa.int/tap-server/tap/sync?'+urlencode(dict(REQUEST='doQuery',LANG='ADQL',FORMAT='csv',QUERY=query))
    b=get(url)
    print(b[:250])
    if b.startswith(b'source_id'):atomic('vet/8320903_class.json',json.dumps(dict(url=url,response=b.decode(),sha=sha(b))))
