from dense_geometry import geometry
from ztf import *
from calibration import WCS,fits,cut
def position(p):
    v=json.loads(p.read_text())
    m=json.loads(P(v['source']).read_text())
    sector=int(p.name.split('_')[0])
    d=m['evidence'][v['event']]
    loc=np.mean([x for x in d['centroids'] if x is not None],axis=0)
    w=geometry(p.stem.rsplit("_",1)[0])
    if w is None:raise FileNotFoundError(p.stem)
    star=w.all_pix2world([np.rint(w.all_world2pix([[m['ra'],m['dec']]],0)[0])+loc],0)[0]
    z=v['checks']['ZTF']
    path=P('cache/vet-'+sha(z['url'].encode()))
    assert sha(path.read_bytes())==z['sha']
    rows=Table.read(path,format='ascii.ipac')
    sep=SkyCoord(rows['ra'],rows['dec']).separation(SkyCoord(*star,unit='deg')).arcsec
    dist=SkyCoord(*star,unit='deg').separation(SkyCoord(m['ra'],m['dec'],unit='deg')).arcsec
    print(p,star,dist,min(sep))
    names=['oid','mjd','mag','magerr','ra','dec','filtercode','chi','sharp','catflags']
    t=rows[sep<15][names]
    t['separation_arcsec']=sep[sep<15]
    out=io.StringIO()
    t.write(out,format='ascii.csv')
    atomic(p.with_suffix('.position.csv'),out.getvalue())
    print(len(t))
if __name__=='__main__':position(P(sys.argv[1]))
