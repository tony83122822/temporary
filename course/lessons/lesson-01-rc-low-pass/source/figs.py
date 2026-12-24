import numpy as np, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt, schemdraw, schemdraw.elements as e
plt.rcParams.update({'font.family':'Liberation Sans','font.size':9,'axes.edgecolor':'#cfcfcf','axes.labelcolor':'#444','xtick.color':'#666','ytick.color':'#666','axes.spines.top':False,'axes.spines.right':False,'mathtext.fontset':'cm'})
B,Or,I,S='#257de0','#f47230','#191919','#666666'
def grid(a): a.grid(True,color='#ececec',lw=.8); a.set_axisbelow(True); a.tick_params(length=0)
d=np.loadtxt('ac.txt'); f,db,ph=d[:,0],d[:,1],np.degrees(d[:,3])
fig,(a,b)=plt.subplots(2,1,figsize=(6.7,3.8),sharex=True,height_ratios=[1.35,1])
a.semilogx(f,db,color=B,lw=2); grid(a); a.set_ylabel('Gain (dB)'); a.set_ylim(-60,6); a.set_yticks([0,-20,-40,-60]); a.set_xlim(10,1e6)
b.semilogx(f,ph,color=B,lw=2); grid(b); b.set_ylabel('Phase (degrees)'); b.set_yticks([0,-45,-90]); b.set_ylim(-95,5); b.set_xlabel('Frequency (Hz)')
for x,y,ax,t in((1591.5,-3.01,a,'Cutoff: 1.59 kHz, −3 dB'),(1591.5,-45,b,'−45° at cutoff')):
    ax.axvline(1591.5,color=S,lw=1.2,ls=(0,(6,4)),zorder=1); ax.plot(x,y,'o',ms=8,color=B,mec='w',mew=2); ax.annotate(t,(x,y),(10,5),textcoords='offset points',color=I)
a.text(6e4,-24,'falls 20 dB per decade',color=I,ha='left')
b.set_xticks([10,100,1e3,1e4,1e5,1e6],['10','100','1k','10k','100k','1M'])
fig.tight_layout(); fig.savefig('bode.png',dpi=300); plt.close()
s=np.loadtxt('step.txt'); t=s[:,0]*1e3
fig,a=plt.subplots(figsize=(6.7,2.7)); grid(a)
a.plot(t,s[:,1],color=Or,lw=2,label='V(in)'); a.plot(t,s[:,3],color=B,lw=2,label='V(out)')
a.plot(.1005,.632,'o',ms=8,color=B,mec='w',mew=2); a.annotate('0.632 V after 0.1 ms (one τ)',(.1005,.632),(12,-8),textcoords='offset points',color=I)
a.set_xlim(0,2.6); a.set_ylim(-.05,1.1); a.set_xlabel('Time (ms)'); a.set_ylabel('Voltage (V)')
a.legend(loc='upper center',bbox_to_anchor=(.5,1.2),ncol=2,frameon=False,fontsize=9); fig.tight_layout(); fig.savefig('step.png',dpi=300); plt.close()
schemdraw.config(fontsize=12,lw=1.5,font='Liberation Sans')
with schemdraw.Drawing(file='sch.png',dpi=300,show=False) as D:
    D+=(v:=e.SourceV().up().label('V1\ninput',loc='top')); D+=e.Dot().label('in',loc='left')
    D+=e.Resistor().right().length(4).label('R1\n1 kΩ'); D+=(o:=e.Dot())
    D+=e.Capacitor().down().toy(v.start).label('C1\n100 nF',loc='bottom'); D+=e.Line().left().tox(v.start); D+=e.Ground()
    D+=e.Line().right().at(o.center).length(1.2); D+=e.Dot(open=True).label('out',loc='right')
def eq(n,s,fs=12.5):
    F=plt.figure(figsize=(.1,.1)); F.text(0,0,s,fontsize=fs,color=I); F.savefig(f'eq_{n}.png',dpi=300,bbox_inches='tight',pad_inches=.03); plt.close(F)
eq('z',r'$Z_C=\dfrac{1}{j\,2\pi f C}\qquad\qquad H(f)=\dfrac{V_{out}}{V_{in}}=\dfrac{Z_C}{R+Z_C}=\dfrac{1}{1+j\,2\pi f RC}$')
eq('fc',r'$f_c=\dfrac{1}{2\pi RC}$'); eq('mag',r'$|H(f)|=\dfrac{1}{\sqrt{1+(f/f_c)^2}}\qquad\qquad \mathrm{phase}=-\arctan(f/f_c)$')
eq('tau',r'$\tau=RC\qquad\qquad V_{out}(t)=V_{step}\,(1-e^{-t/\tau})$')
eq('calc',r'$f_c=\dfrac{1}{2\pi\times 1000\times 100\times10^{-9}}=\dfrac{1}{6.283\times10^{-4}}=1591.5\ \mathrm{Hz}\approx 1.59\ \mathrm{kHz}$')
