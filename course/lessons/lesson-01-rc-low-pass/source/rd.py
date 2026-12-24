import sys,numpy as np
from spicelib import RawRead
for d in ('.','c'):
    r=RawRead(d+'/rc_lowpass_ac.raw',verbose=False) if 0 else RawRead(d+'/rc_lowpass_ac.raw')
    f=np.real(r.get_trace('frequency').get_wave()); h=r.get_trace('V(out)').get_wave(); db=20*np.log10(abs(h)); g=lambda x:np.interp(np.log10(x),np.log10(f),db)
    print(d,'fc',10**np.interp(3.0103,-db,np.log10(f)),[round(float(g(x)),3) for x in(1e3,1e4,1e5)],'ph',np.interp(1591.5,f,np.degrees(np.angle(h))))
    s=RawRead(d+'/rc_lowpass_step.raw'); t=np.abs(s.get_trace('time').get_wave()); v=s.get_trace('V(out)').get_wave(); print([float(np.interp(x,t,v)) for x in(1.005e-4,5.005e-4)])
