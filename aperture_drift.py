"""Post-selection native aperture and photocenter diagnostic for 1351595."""
from calibration import read,P,np,json,atomic,sha,WCS,fits
from scipy.stats import spearmanr
import csv,io
def run():
    m=json.loads(P('ledger/37/2-4/1351595.json').read_text())
    f=io.StringIO()
    w=csv.writer(f,lineterminator='\n')
    w.writerow(['sector','btjd','frames','center','one_row_up','five_square','x','y','sky','sha256'])
    for s in (10,36,37,63,90,100,101):
        if s==37:
            t,a,_,h=read(m['ra'],m['dec'],s,'2-4')
            a=a[:,4:13,4:13].astype(float)
            digest=h['sha256']
            assert digest==json.loads(P('vet/37_2-4_1351595_dense.json').read_text())['sha256']
        else:
            p=P(f'cache/{s}_{m["ra"]}_{m["dec"]}_11.zip')
            src=P(f'vet/recurrence/1351595_{s}.json')
            if not p.exists() or not src.exists():raise FileNotFoundError(f'Restore the verified sector {s} 11 by 11 cutout from its recurrence URL before rerunning')
            d=json.loads(src.read_text())
            digest=sha(p.read_bytes())
            assert digest==d['sha']
            with fits.open(p) as h:
                x,y=np.rint(WCS(h[2].header).all_world2pix([[m['ra'],m['dec']]],0)[0]).astype(int)
                data=h[1].data
                t=data['TIME'].astype(float)
                a=data['FLUX'][:,y-4:y+5,x-4:x+5].astype(float)
                keep=(data['QUALITY']==0)&np.isfinite(t)&np.isfinite(a).all((1,2))
                t,a=t[keep],a[keep]
                assert len(t)==d['good']
        sky=np.median(a,axis=(1,2))
        z=a-sky[:,None,None]
        im=z[:,2:7,2:7]
        total=im.sum((1,2))
        y,x=np.mgrid[-2:3,-2:3]
        v=np.column_stack([z[:,3:6,3:6].sum((1,2)),z[:,4:7,3:6].sum((1,2)),total,(im*x).sum((1,2))/total,(im*y).sum((1,2))/total,sky])
        bins=(np.floor(t*4)+.5)/4
        b=[]
        for u in np.unique(bins):
            row=np.median(v[bins==u],axis=0)
            b.append(row)
            w.writerow([s,u,sum(bins==u),*row.round(6),digest])
        b=np.array(b)
        print(s,len(t),np.round([spearmanr(b[:,1],b[:,i]).statistic for i in (2,3,4,5)],3))
    atomic('vet/1351595_drift.csv',f.getvalue())
if __name__=='__main__':run()
