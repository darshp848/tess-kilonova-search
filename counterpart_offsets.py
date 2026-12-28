from dense_geometry import geometry
"""Compare archived catalog coordinates to the measured excess, no network requests."""
from checkpoint import P,atomic,json
from astropy.io import fits
from astropy.wcs import WCS
from astropy.coordinates import SkyCoord
from astropy import units as units
import csv,io,hashlib,numpy as np
def rows(key):
    q=P('vet/'+key+'.json')
    if not q.exists():return
    v=json.loads(q.read_text())
    f=json.loads(P(v['source']).read_text())
    s=key.split('_')[0]
    path=P(f"cache/{s}_{f['ra']}_{f['dec']}_21.zip")
    dense=P('vet/'+key.rsplit('_',1)[0]+'_dense.json')
    if not dense.exists():return
    if path.exists():assert hashlib.sha256(path.read_bytes()).hexdigest()==json.loads(dense.read_text())['sha256']
    pts=[p for p in f['evidence'][v['event']]['centroids'] if p is not None]
    if not pts:return
    w=geometry(key.rsplit("_",1)[0])
    if w is None:return
    origin=np.rint(w.all_world2pix([[f['ra'],f['dec']]],0)[0])
    ra,dec=w.all_pix2world([origin+np.mean(pts,axis=0)],0)[0]
    center=SkyCoord(ra,dec,unit='deg')
    host=SkyCoord(f['ra'],f['dec'],unit='deg')
    def entry(a,name,kind,c):
        return dict(event=key,centroids=len(pts),ra=round(ra,7),dec=round(dec,7),archive=a,name=name.strip(),kind=kind.strip(),host_arcsec=round(host.separation(c).arcsec,2),excess_arcsec=round(center.separation(c).arcsec,2))
    for a in ('VSX','AGN','SkyBoT','ASASSN','Gaia'):
        r=v['checks'].get(a,{})
        if not r.get('sha'):continue
        path=P('cache/vet-'+hashlib.sha256(r['url'].encode()).hexdigest())
        if not path.exists():continue
        data=path.read_bytes()
        assert hashlib.sha256(data).hexdigest()==r['sha']
        lines=[l for l in data.decode(errors='replace').splitlines() if l.strip() and not l.startswith('#')]
        if a=='SkyBoT':
            for l in lines:
                cols=[x.strip() for x in l.split('|')]
                if len(cols)>=8:yield entry(a,cols[1],cols[4],SkyCoord(cols[2],cols[3],unit=(units.hourangle,units.deg)))
        elif len(lines)>3:
            for line in lines[3:]:
                r=dict(zip(lines[0].split('\t'),line.split('\t')))
                if a=='Gaia':
                    if r['VarFlag'].strip()!='VARIABLE' and float(r['Gmag'].strip() or 99)>13:continue
                    yield entry(a,r['Source'],r['VarFlag'],SkyCoord(float(r['RA_ICRS']),float(r['DE_ICRS']),unit='deg'))
                elif 'RAJ2000' in r and 'DEJ2000' in r:
                    yield entry(a,r.get('Name',''),r.get('Type',''),SkyCoord(float(r['RAJ2000']),float(r['DEJ2000']),unit='deg'))
if __name__=='__main__':
    keys=[r['event'] for r in csv.DictReader(open('vet/original121.csv'))]+['35_1-4_5083_0']
    import sys
    full=sys.argv[1:]==['--all']
    if full:keys=sorted(p.stem for p in P('vet').glob('*_[0-9].json'))
    records=[r for key in keys for r in rows(key)]
    buf=io.StringIO()
    w=csv.DictWriter(buf,fieldnames=records[0],lineterminator='\n')
    w.writeheader()
    w.writerows(records)
    atomic('vet/catalog_offsets.csv' if full else 'vet/original_offsets.csv',buf.getvalue())
