from vet import probes,query
from calibration import *
from astropy.coordinates import SkyCoord
def probe(d):
    file=P('vet/8901961_catalogs.json')
    m=json.loads(file.read_text()) if file.exists() else {}
    for name,u in probes(d['ra'],d['dec'],2219.125):
        if name=='GraceDB' or 'sha' in m.get(name,{}):continue
        if name=='Gaia':u=u.replace('rs=75','rs=30')
        try:
            result=query(name,u)
            if name=='SkyBoT' and 'Flag: -1' in str(result):result['unavailable']='epoch unsupported'
        except Exception as ex:result=dict(unavailable=str(ex) or 'empty response')
        m[name]=dict(url=u,**result)
        atomic(file,json.dumps(m,indent=1))
        print(utc(),name,result.get('count'),flush=True)
def recurrence(d,s):
    dest=P(f'vet/recurrence/8901961_{s}.json')
    if dest.exists():return
    p,u=cut(round(d['ra'],6),round(d['dec'],6),s,11)
    with fits.open(p) as h:
        assert h[0].header['SECTOR']==s
        data=h[1].data
        x,y=np.rint(WCS(h[2].header).all_world2pix([[d['ra'],d['dec']]],0)[0]).astype(int)
        t=data['TIME'].astype(float)
        a=data['FLUX'][:,y-4:y+5,x-4:x+5].astype('f')
        ok=(data['QUALITY']==0)&np.isfinite(t)&np.isfinite(a).all((1,2))
        if a.shape[1:]!=(9,9) or sum(ok)<=30:
            atomic(dest,json.dumps(dict(sector=s,url=u,sha=sha(p.read_bytes()),good=int(sum(ok)),state="insufficient full 9x9 support")))
            return
        t,a=t[ok],a[ok]
        delta=a-np.median(a,axis=0)
        grid=np.arange(-4,5)
        outer=np.maximum(abs(grid[:,None]),abs(grid))>=4
        delta-=np.median(delta[:,outer],axis=1)[:,None,None]
        f=delta[:,2:7,2:7].sum(axis=(1,2))
        times,b=bins(t,f)
        i=np.argmax(b)
        im=np.median(delta[abs(t-times[i])<=.125],axis=0)
        r=dict(sector=s,url=u,sha=sha(p.read_bytes()),good=len(t),mad=float(mad(b)),peak=float(b[i]),epoch=float(times[i]),bins=times.tolist(),flux=b.tolist(),stamp=im.tolist())
        atomic(dest,json.dumps(r))
        print(utc(),s,len(t),times[i],b[i],mad(b),flush=True)
if __name__=='__main__':
    guard=lock('source')
    d=json.loads(P('vet/8901961_position.json').read_text())
    sectors=json.loads(P('vet/33_4-4_8901961_0_diagnostics.json').read_text())['repeats']
    P('vet/recurrence').mkdir(exist_ok=True)
    queue=sorted([s for s in sectors if s!=33],key=lambda s:abs(s-33))
    while queue:
        probe(d)
        for s in queue.copy():
            try:recurrence(d,s)
            except Exception as ex:
                print(utc(),s,repr(ex),flush=True)
                time.sleep(180)
                break
            queue.remove(s)
