from replay import *
from acquire import fetch
from urllib.parse import urlencode
from astropy.table import Table
from astropy.coordinates import SkyCoord
t,f,ok,c,xy=get()
peak=Time(p+2457000-np.interp(p,t,c),format='jd',scale='tdb').utc
urls={'ZTF':'https://irsa.ipac.caltech.edu/cgi-bin/ZTF/nph_light_curves?'+urlencode({'POS':f"CIRCLE {d['ra']} {d['dec']} 0.016667",'TIME':f'{peak.mjd-40:.5f} {peak.mjd+40:.5f}','FORMAT':'ipac_table','BAD_CATFLAGS_MASK':32768})}
for dt in (0,-.45,.45):
 urls[f'sky{dt}']='https://ssp.imcce.fr/webservices/skybot/api/conesearch.php?'+urlencode({'-ep':round(peak.jd+dt,7),'-ra':d['ra'],'-dec':d['dec'],'-rs':480,'-mime':'text','-observer':'@tess','-output':'basic','-filter':120,'-objFilter':'110'})
results={}
for key,url in urls.items():
 info=results[key]=dict(url=url,utc=utc())
 try:
  file=fetch(key,url);b=file.read_bytes();info.update(sha=sha(b))
  if key!='ZTF':
   info.update(flag=b.decode().splitlines()[0][:80],nearby=[l for l in b.decode().splitlines() if not l.startswith('#')][:10])
  else:
   rows=Table.read(file,format='ascii.ipac');info.update(rows=len(rows),streams=[])
   if len(rows):
    sep=SkyCoord(rows['ra'],rows['dec']).separation(SkyCoord(d['ra'],d['dec'],unit='deg')).arcsec
    for oid in np.unique(rows['oid']):
     select=rows['oid']==oid
     a=rows[select];days=np.array(a['mjd'])-peak.mjd
     info['streams'].append(dict(oid=str(oid),filter=str(a['filtercode'][0]),arcsec=float(np.median(sep[select])),n=len(a),median=float(np.median(a['mag'])),closest=float(days[np.argmin(abs(days))]),near=[[float(x),float(y),float(z)] for x,y,z in zip(days,a['mag'],a['magerr']) if abs(x)<10]))
 except Exception as error:info['unavailable']=str(error)[:250]
 write('external.json',results)
