from calibration import *
from stage import *
def check():
    m=positions(33,'4-3')
    root=P('cache/33_4-3')
    names=[q.name[:-5] for q in sorted(root.glob('*.fits.json'))]
    rec=[json.loads((root/(n+'.json')).read_text()) for n in names]
    rows=[]
    for i,r in enumerate(targets().iloc[:3].itertuples()):
        assert m.iloc[i].id==r.id
        file,u=cut(r.ra,r.dec,33,21)
        with fits.open(file) as h:
            d=h[1].data
            xy=WCS(h[2].header).all_world2pix([[r.ra,r.dec]],0)[0]
            x,y=np.rint(xy).astype(int)
            match=0
            for n,z in zip(names,rec):
                j=np.nanargmin(abs(d['TIME']-z['t']))
                if abs(d['TIME'][j]-z['t'])>1e-6:continue
                assert d['QUALITY'][j]==z['q']
                a=np.load(root/(n+'.npy'),mmap_mode='r')[i]
                b=d['FLUX'][j,y-8:y+9,x-8:x+9]
                assert np.array_equal(a,b,equal_nan=True)
                match+=1
            rows.append(dict(id=r.id,scheduled=len(rec),matched_time_quality_pixels=match))
    atomic('crosscheck.json',json.dumps(rows,indent=2))
if __name__=='__main__':check()
