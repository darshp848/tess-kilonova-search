from cutout_reader import open_detector
from tiles import *
from detect import *
def read(ra,dec,s,det=None):
    from pixel_cache import location,restore
    if not P(f'cache/{s}_{ra}_{dec}_21.zip').exists() and location(ra,dec,s).exists():
        result=restore(ra,dec,s)
        if det and result[-1]["det"]!=det:raise ValueError("wrong detector in accepted cache")
        return result
    p,u=cut(ra,dec,s,21)
    with open_detector(p,det) as h:
        d=h[1].data
        xy=WCS(h[2].header).all_world2pix([[ra,dec]],0)[0]
        x,y=np.rint(xy).astype(int)
        a=d['FLUX'][:,y-8:y+9,x-8:x+9].astype('f')
        assert a.shape[1:]==(17,17) and h[0].header['SECTOR']==s
        ok=(d['QUALITY']==0)&np.isfinite(d['TIME'])&np.isfinite(a).all((1,2))
        t=d['TIME'][ok].astype(float)
        assert np.all(np.diff(t)>0)
        meta=dict(url=u,sha256=sha(p.read_bytes()),det=f"{h[0].header['CAMERA']}-{h[0].header['CCD']}",xy=xy.tolist(),total=len(a),good=len(t),start=t.min(),end=t.max(),background=float(np.median(d['FLUX_BKG'][ok])),sector=s)
        if hasattr(h,"cutout_member"):meta["member"]=h.cutout_member
        return t,a[ok],xy-[x,y],meta
def sn():
    t,a,xy,m=read(64.525621,-63.615744,1)
    r,d,u,b=score(t,a)
    base=t<t.min()+4
    peak=t>t.max()-4
    stamp=np.median(d[peak],0)-np.median(d[base],0)
    w=stamp[6:11,6:11].clip(0)
    y,x=np.indices(w.shape)-2
    pos=np.array([(x*w).sum(),(y*w).sum()])/w.sum()
    f=b[:,4]
    pre=f[u<t.min()+4]
    flux=np.median(f[u>t.max()-4])-np.median(pre)
    m.update(centroid=pos.tolist(),offset=float(np.linalg.norm(pos-xy)),delta=float(flux),sn=float(flux/mad(pre)),triggers=passed(r),photometry=list(zip(u.tolist(),f.tolist())),stamp=stamp.tolist())
    print({k:v for k,v in m.items() if k not in ['photometry','stamp']},flush=True)
    atomic('sn.json',json.dumps(m,indent=1))
    assert m['sn']>=5 and m['offset']<=1.5 and not m['triggers']
def initial():
    for row in targets().itertuples():
        path=f'initial/{row.id}.json'
        if P(path).exists():continue
        t,a,xy,m=read(row.ra,row.dec,33)
        assert row.det==m['det']
        r,d,u,b=score(t,a)
        m.update(id=row.id,results=r,bins=len(u),injections=list(validation(t,a,261226+row.id+3300000000,xy,passed(r))))
        atomic(path,json.dumps(m,indent=1))
        print(utc(),row.id,len(passed(r)),sum(i['hit'] for i in m['injections'][:24]),flush=True)
if __name__=='__main__':
    guard=lock('calibration')
    P('initial').mkdir(exist_ok=True)
    sn()
    initial()
