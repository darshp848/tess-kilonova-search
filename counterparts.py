from archive import *
from astropy.time import Time
from astropy.coordinates import angular_separation
import gzip, math
sources={'gbm.gz':'https://heasarc.gsfc.nasa.gov/FTP/heasarc/dbase/tdat_files/heasarc_fermigbrst.tdat.gz','swift-bat':'https://swift.gsfc.nasa.gov/archive/grb_table/table.php?obs=Swift&year=All+Years&restrict=none&grb_time=1&bat_ra=1&bat_dec=1&bat_err_radius=1&bat_t90=1'}
def burst_tables():
    for name,url in sources.items():
        if not P('cache/'+name).exists():save('cache/'+name,get(url))
    rows=[]
    for line in gzip.open('cache/gbm.gz','rt'):
        if not line.startswith('bn'):continue
        v=line.split('|')
        rows.append([v[0],float(v[7]),v[2],v[3],v[6],v[17]])
    missing=[]
    for tr in P('cache/swift-bat').read_text().split('<tr>'):
        cols=[re.sub('<[^>]*>','',v.split('<br>')[0]).strip() for v in re.findall('<td[^>]*>(.*?)</td>',tr,re.S)]
        if not cols:continue
        try:
            date=datetime.datetime.strptime(cols[0][:6]+' '+cols[1][:8],'%y%m%d %H:%M:%S')
            rows.append([cols[0],(date-datetime.datetime(1858,11,17)).total_seconds()/86400,*cols[2:6]])
        except Exception:missing.append(cols[:2])
    return rows,missing
def nearby(ra,dec,btjd):
    t=Time(btjd+2457000,format='jd',scale='tdb')
    rows,missing=burst_tables()
    grb=[]
    for name,mjd,x,y,err,duration in rows:
        if not -2<=mjd-t.utc.mjd<=.5:continue
        try:sep=math.degrees(angular_separation(*map(math.radians,[ra,dec,float(x),float(y)])))
        except ValueError:sep=None
        grb.append(dict(name=name,dt=mjd-t.utc.mjd,separation_deg=sep,error=err,error_unit='deg' if name.startswith('bn') else 'arcmin',t90=duration))
    gw=None
    if P('cache/gwtc.json').exists():
        gw=[x for x in json.loads(P('cache/gwtc.json').read_text()) if -172800<=x['gps']-t.gps<=43200]
    return dict(grb=grb,swift_missing_times=len(missing),gwtc=gw)
if __name__=='__main__':
    rows,missing=burst_tables()
    print(len(rows),sum(x[0].startswith('bn') for x in rows),len(missing),missing[:3])
    print(nearby(197.45,-23.38,57982.53-56999.5)['grb'][:3])
