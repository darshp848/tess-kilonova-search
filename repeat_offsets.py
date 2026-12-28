"""Check the brightest pixel of a repeat against the projected bright star."""
from calibration import P,json,sha,fits,WCS,np,atomic
from urllib.parse import urlparse,parse_qs
import sys
def offsets(key,src):
    m=json.loads(P('vet/recurrence/'+key+'.json').read_text())
    rows=json.loads(P('vet/repeat_'+key+'_pixels.json').read_text())
    q=parse_qs(urlparse(m['url']).query)
    ra,dec=float(q['ra'][0]),float(q['dec'][0])
    p=P(f"cache/{m['sector']}_{ra}_{dec}_11.zip")
    assert sha(p.read_bytes())==m['sha']==rows['sha']
    info=json.loads(P('vet/'+src+'_stellar.json').read_text())
    star=list(map(float,info['source'][2:4]))
    with fits.open(p) as h:
        w=WCS(h[2].header)
        origin=np.rint(w.all_world2pix([[ra,dec]],0)[0])
        pix=w.all_world2pix([star],0)[0]-origin
    peak=max(rows['rows'],key=lambda a:a['central'])
    result=dict(sha=m['sha'],gaia=info['source'][1],star=pix.tolist(),brightest=peak['maximum'],btjd=peak['btjd'],samples=peak['n'],pixels=float(np.linalg.norm(pix-peak['maximum'])))
    print(key,result)
    atomic('vet/repeat_'+key+'_offset.json',json.dumps(result,indent=1))
if __name__=='__main__':
    for arg in sys.argv[1:]:offsets(arg,'36_4-4_7222587')
