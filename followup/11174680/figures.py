from measure import *
from difference import frames
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
from matplotlib.patches import Circle
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.labelcolor':'#183449','axes.titlecolor':'#183449','font.family':'DejaVu Sans'})
teal='#007669';red='#c14927';blue='#2e4b86'
def finish(fig,name):
    fig.savefig(out/(name+'.png'),dpi=150,bbox_inches='tight')
    plt.close(fig)
def sequence():
    b,z,c=model(a)
    # Display in-sample reference residuals using the corresponding branch.
    c[fall]=z[fall]-b[fall,None,None]*np.tensordot(b[fall],z[fall],axes=1)/sum(b[fall]**2)
    fig,ax=plt.subplots(3,2,figsize=(10,6),sharex='col',sharey='row',layout='constrained')
    for j,origin in enumerate([2281,2294]):
        dt=t-origin
        use=(dt>-.42)&(dt<2)
        for i in range(3):
            panel=ax[i,j]
            panel.grid(alpha=.13)
            for k in [g,~g]:
                sel=use&k
                if i==0:
                    panel.scatter(dt[sel],np.median(a[sel][:,outer],1),s=5,c=blue if k is g else '#bbbbbb')
                    panel.set_yscale('log')
                elif i==1:
                    for dx,col in [(0,red),(-1,teal)]:
                        panel.scatter(dt[sel],z[sel,7,8+dx],s=5,c=col if k is g else '#cccccc')
                    panel.set_ylim(-20,157)
                elif k is g:
                    if j==0:sel=sel&(rise|fall)
                    for dx,col in [(0,red),(-1,teal)]:
                        panel.scatter(dt[sel],c[sel,7,8+dx],s=5,c=col)
                    panel.axhline(0,c='#333333',lw=.6)
                    panel.set_ylim(-15,15)
            panel.set_xlim(-.42,2)
        ax[2,j].set_xlabel('BTJD − '+str(origin)+' (days)')
    ax[0,0].set_title('Earlier control · same detector pixels',loc='left',fontweight='bold')
    ax[0,1].set_title('Trigger interval · 13 days later',loc='left',fontweight='bold')
    ax[1,1].axvspan(-.25,0,color=blue,alpha=.08)
    for i,l in enumerate(['Sky proxy (log)','Excess (e⁻/s)','Residual (e⁻/s)']):ax[i,0].set_ylabel(l)
    # No predictions for the training interval are evidence of independent validation.
    finish(fig,'sequence')
def stamps():
    b,z,c=model(a)
    fig,axes=plt.subplots(2,3,figsize=(10,6),layout='constrained')
    for row,(sel,ctrl) in enumerate([(peak,rise),(blocks[2][1],fall)]):
        observed=contrast(z,sel)
        expected=observed-contrast(c,sel)
        for col,(im,label) in enumerate([(observed,'Observed'),(expected,'Earlier sky model'),(observed-expected,'Residual')]):
            panel=axes[row,col]
            limit=[80,80,10][col]
            m=panel.imshow(im[4:13,4:13],origin='lower',extent=(-4.5,4.5,-4.5,4.5),cmap='RdBu_r',vmin=-limit,vmax=limit)
            panel.plot(*host,'k+',ms=11,mew=1.6)
            panel.plot(*star,'o',mec='#a65100',mfc='none',ms=10,mew=1.5)
            if col==0:panel.set_ylabel(('Peak' if row==0 else 'Return')+' · detector y')
            if row==0:panel.set_title(label,loc='left',fontweight='bold')
            if row==1:panel.set_xlabel('Detector x')
            if row==1:fig.colorbar(m,ax=axes[:,col],orientation='horizontal',fraction=.06,label='e⁻/s per pixel')
    finish(fig,'stamps')
def independent():
    fig,axes=plt.subplots(2,3,figsize=(9,6),layout='constrained')
    for row,band in enumerate(['zg','zr']):
        xy,post,before,_,_,_=frames(band)
        for col,(im,label) in enumerate([(before,'Before'),(post,'After'),(post-before,'Difference')]):
            panel=axes[row,col]
            if col==2:
                panel.imshow(im,origin='lower',extent=(-52.5,52.5,-52.5,52.5),cmap='RdBu_r',vmin=-.001,vmax=.001)
            else:
                panel.imshow(np.arcsinh(im/.0002),origin='lower',extent=(-52.5,52.5,-52.5,52.5),cmap='gray_r',vmin=-1,vmax=4)
            for k,color in [('host',teal),('feature',red),('star','#b98203')]:
                panel.add_patch(Circle(xy[k],4.5,edgecolor=color,facecolor='none',lw=1.4))
            panel.set_xlim(-36,36);panel.set_ylim(-36,36)
            panel.set_xticks([]);panel.set_yticks([])
            if row==0:panel.set_title(label,fontweight='bold',loc='left')
            if col==0:panel.set_ylabel('ZTF '+band[-1])
    finish(fig,'optical')
if __name__=='__main__':sequence();stamps();independent()
