from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from verify import simulate, CIR
P=Path(__file__).parent/"figures";P.mkdir(exist_ok=True)
fig,ax=plt.subplots(2,1,figsize=(9,6),sharex=True)
for case,color in [('single_2a','#c24e40'),('dual_2a','#087e78'),('dual_overload','#873c91'),('dual_slow_small_c','#d38a20')]:
    t,v,ia,ib=simulate(CIR/(case+"_ngspice.cir"),["v(bus)","i(vma)","i(vmb)"],True).T
    ax[0].plot(t*1000,v,label=case,color=color,lw=1.4)
    if case=='dual_2a':
        ax[1].plot(t*1000,ia,label='A',color='#087e78',lw=1.0)
        ax[1].plot(t*1000,ib,label='B',color='#d38a20',lw=1.0,alpha=.8)
for a in ax:a.grid(alpha=.2);a.legend(loc='best',fontsize=8)
ax[0].set_ylabel("DC bus (V)");ax[0].set_title("Measured in simulation: synthetic regeneration pulse")
ax[1].set_ylabel("Branch current (A)");ax[1].set_xlabel("Time (ms)")
fig.tight_layout();fig.savefig(P/'waveforms.svg');plt.close(fig)
