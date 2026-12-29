from scene import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'text.color':'#173650','axes.labelcolor':'#173650','axes.titleweight':'bold','svg.fonttype':'none','svg.hashsalt':'1261326'})
s=read('followup/1261326/series.json');a=read('followup/1261326/assessment.json')
r=read('followup/1261326/robust.json')
u=np.array(s['u'])
teal='#006e68';orange='#b34721';blue='#34558a'
fig,axs=plt.subplots(3,2,figsize=(10.4,7.2),sharex='col',sharey='row',layout='constrained')
for i,epoch in enumerate([2281.625,p]):
 dt=u-epoch
 use=(dt>=-3.1)&(dt<=4)
 for j,ax in enumerate(axs[:,i]):
  for start,end in a['good_gaps']:
   if start-epoch<4 and end-epoch>-3:ax.axvspan(start-epoch,end-epoch,color='#e3e8eb',lw=0)
  ax.axvline(0,color='#8c999e',lw=1,ls=':')
  ax.set_xlim((-1 if not i else -3.1),4.1)
  ax.grid(axis='y',alpha=.15)
  def show(z,label,color):
   for k,g in enumerate(np.split(np.where(use)[0],np.where(np.diff(dt[use])>.26)[0]+1)):
    ax.plot(dt[g],np.asarray(z)[g],'.-',lw=1.35,ms=6,c=color,label=label if k==0 else None)
  if j==0:
   ax.set_yscale('log');show(s['sky'],'45 × 45 median',teal);show(s['detector'],'CCD sky',orange)
   ax.set_title(['Earlier disturbance · 2281.625','Selected bin · 2294.875'][i])
  if j==1:
   show(s['raw'],'Selected',teal);show(np.array(s['displaced'])*r['transfer']['slope'],'Scaled offset',orange)
  if j==2:
   show(s['host_xy'],'Galaxy coordinate',blue);show(s['trigger'],'Selected location',orange)
   ax.set_xlabel('Days from marked bin')
  if i==0:ax.set_ylabel(['Sky (e⁻/s per pixel)','Aperture Δ (e⁻/s)','Point fit (e⁻/s)'][j])
  if j:ax.axhline(0,c='#809098',lw=.7)
  if i==1:ax.legend(loc='upper right',fontsize=8,framealpha=.8)
fig.savefig(out/'time.svg',metadata={'Date':None})
fig,axes=plt.subplots(1,3,figsize=(10.6,3.45),layout='constrained')
z=np.array(read(prefix+'_morphology.json')['delta'])[2:-2,2:-2]
for ax,image,title in zip(axes,[z,a['models']['shift']['stamp'],a['models']['kernel']['stamp']],['Survey correction','Wide gradient fit','Wide kernel fit']):
 im=ax.imshow(image,origin='lower',extent=[-6.5,6.5,-6.5,6.5],cmap='RdBu_r',norm=TwoSlopeNorm(0,-22,22))
 ax.add_patch(plt.Rectangle((-.5,-.5),3,3,fill=False,ec='#212638',lw=1.2))
 ax.plot(.097,.214,'+',color='#161914',ms=8);ax.set_title(title);ax.set_xlabel('Column offset (px)')
axes[0].set_ylabel('Row offset (px)')
fig.colorbar(im,ax=axes,label='Peak − baseline (e⁻/s per pixel)',shrink=.8)
fig.savefig(out/'stamps.svg',metadata={'Date':None})
for name in ['time.svg','stamps.svg']:
 path=out/name
 path.write_text('\n'.join(line.rstrip() for line in path.read_text().splitlines())+'\n')
