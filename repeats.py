from source_check import *
from repeat_check import bins
def check(m,s):
    gid=m['id']
    name=P(f'vet/recurrence/{gid}_{s}.json')
    if name.exists():return
    p,url=cut(m['ra'],m['dec'],s,11)
    with fits.open(p) as h:
        assert h[0].header['SECTOR']==s
        data=h[1].data
        x,y=np.rint(WCS(h[2].header).all_world2pix([[m['ra'],m['dec']]],0)[0]).astype(int)
        a=data['FLUX'][:,y-4:y+5,x-4:x+5].astype('f')
        t=data['TIME'].astype(float)
        finite=(data['QUALITY']==0)&np.isfinite(t)&np.isfinite(a).all((1,2))
        result=dict(gid=gid,sector=s,url=url,sha=sha(p.read_bytes()),good=int(sum(finite)))
        if not sum(finite)>30 or a.shape[1:]!=(9,9):result.update(state='insufficient finite field')
        else:
            a=a[finite]
            a-=np.median(a,axis=0)
            # Independent diagnostic with the same time reference and a uniform sky.
            uniform=a[:,3:6,3:6].sum((1,2))-9*np.median(a,axis=(1,2))
            alt_t,alt_flux=bins(t[finite],uniform)
            a-=np.median(a[:,[0,1,7,8],:],axis=1)[:,None,:]
            u,b=bins(t[finite],a)
            assert np.array_equal(alt_t,u)
            result.update(uniform_sky_flux=alt_flux.tolist())
            f=b[:,3:6,3:6].sum((1,2))
            smooth=np.array([np.median(f[abs(u-x)<=.25]) for x in u])
            i=np.argmax(smooth)
            image=np.median(b[abs(u-u[i])<=.25],axis=0)
            result.update(epoch=float(u[i]),peak=float(smooth[i]),mad=float(mad(f)),stamp=image.tolist(),bins=u.tolist(),flux=f.tolist())
        atomic(name,json.dumps(result))
        print(utc(),gid,s,result.get('peak'),result.get('mad'),flush=True)
if __name__=='__main__':
    guard=lock('source')
    pending=[]
    for p in P('ledger').glob('*/*/[0-9]*.json'):
        if p.stem=='8901961':continue
        m=json.loads(p.read_text())
        for index in P('index').glob('*.fields'):
            if index.stem!=p.parent.parent.name and re.search(r'^'+p.stem+',',index.read_text(),re.M):pending.append((m,int(index.stem)))
    while pending:
        m,s=pending.pop(0)
        try:check(m,s)
        except Exception as ex:
            print(utc(),repr(ex),flush=True)
            pending.append((m,s))
            time.sleep(180)
