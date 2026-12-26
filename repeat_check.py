from calibration import *
def evaluate(p):
    m=json.loads(p.read_text())
    s=m['sector']
    source=json.loads(P('vet/8901961_position.json').read_text())
    ra,dec=round(source['ra'],6),round(source['dec'],6)
    path,_=cut(ra,dec,s,11)
    assert sha(path.read_bytes())==m['sha']
    with fits.open(path) as h:
        d=h[1].data
        x,y=np.rint(WCS(h[2].header).all_world2pix([[ra,dec]],0)[0]).astype(int)
        a=d['FLUX'][:,y-4:y+5,x-4:x+5].astype('f')
        t=d['TIME'].astype(float)
        ok=(d['QUALITY']==0)&np.isfinite(t)&np.isfinite(a).all((1,2))
        t,a=t[ok],a[ok]
        a-=np.median(a,axis=0)
        a-=np.median(a[:,[0,1,7,8],:],axis=1)[:,None,:]
        gy,gx=np.mgrid[-4:5,-4:5]
        core=(abs(gx)<=1)&(abs(gy)<=1)
        u,b=bins(t,a)
        f=b[:,core].sum(axis=1)
        smooth=np.array([np.median(f[abs(u-x)<=.25]) for x in u])
        i=np.argmax(smooth)
        image=np.median(b[abs(u-u[i])<=.25],axis=0)
        yy,xx=np.unravel_index(image.argmax(),image.shape)
        return dict(s=s,epoch=float(u[i]),maximum=float(smooth[i]),mad=float(mad(f)),x=int(xx)-4,y=int(yy)-4,low=float(image.min()),high=float(image.max()),stamp=image.tolist(),curve=f.tolist())
if __name__=='__main__':
    for p in sorted(P('vet/recurrence').glob('8901961_*.json')):
        q=p.with_name('columns_'+p.name)
        if q.exists() or "state" in json.loads(p.read_text()):continue
        m=evaluate(p)
        print(*[round(v,2) for v in list(m.values())[:8]],flush=True)
        atomic(q,json.dumps(m))
