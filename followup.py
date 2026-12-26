from calibration import *
def examine():
    t,a,xy,m=read(72.279012,-72.495422,33)
    r,d,u,b=score(t,a)
    z=t[np.argmax(np.diff(t))+1]
    m.update(grid=r,center=b[:,4].tolist(),offset=b[:,6].tolist(),bins=u.tolist(),gap_end=z,gap_width=np.diff(t).max())
    ix=np.where(abs(t-2215.625)<.6)[0]
    m.update(aperture_samples=[[float(t[i]),float(d[i,8:11,6:9].sum())] for i in ix])
    atomic('vet/6767975_full.json',json.dumps(m))
    print(m['good'],passed(r),z,m['gap_width'])
if __name__=='__main__':examine()
