from detect import *
def test_grid():
    t=np.arange(0,24,.25)
    f=np.zeros((len(t),9))
    f[:,4]=np.where(t<10,0,10*np.exp(-(t-10)/2))
    events=scan(t,f)['events']
    assert len(events)==1 and events[0]['reason']=='pass' and events[0]['t']==10
    assert not any(e['reason']=='pass' for e in scan(t,-f)['events'])
    keep=(t<9)|(t>=10)
    assert scan(t[keep],f[keep])['events'][0]['reason']=='slow_or_gap'
    keep=t<11
    assert scan(t[keep],f[keep])['events'][0]['reason']=='coverage'
def test_sky():
    t=np.arange(0,24,1/12)
    a=np.random.default_rng(7).normal(0,.05,(len(t),17,17))
    y,x=np.mgrid[-8:9,-8:9]
    a+=300+np.sin(t[:,None,None])*50
    a+=np.where(t<10,0,60*np.exp(-(t-10)/2))[:,None,None]*np.exp(-(x*x+y*y)/2)
    r=score(t,a)[0]
    assert passed(r) and abs(passed(r)[0]['t']-10)<.5
    # The aperture at x=4 includes the bright PSF wing at x=3.
    wing=r['displaced']['events'][0]
    assert wing['dx']==4 and 0<wing['flux']<.01*passed(r)[0]['flux']
def test_seed():
    t=np.arange(80)*.25
    a=np.zeros((80,17,17))
    assert next(inject(t,a,55,np.zeros(2)))[0]==next(inject(t,a,55,np.zeros(2)))[0]
def test_displaced_isolated():
    t=np.arange(0,24,1/12)
    a=np.ones((len(t),17,17))
    a[:,8,8]+=np.where(t<10,0,60*np.exp(-(t-10)/2))
    r=score(t,a)[0]
    assert passed(r) and not r['displaced']['events']
