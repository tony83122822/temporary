"""Full-range measurement of the lesson 44 converter: many inputs, several LTspice runs in parallel."""
import lt,numpy as np,json,sys,time,os
from concurrent.futures import ThreadPoolExecutor as T
C="/mnt/project-files/tutorials/lesson-44-capstone-sar-adc/circuits/adc_one_sample.cir"; TS=450e-9
def pwl(vs): return "PWL("+" ".join(f"{k*450+(0 if k==0 else 1)}n {v:.6f} {(k+1)*450}n {v:.6f}" for k,v in enumerate(vs))+")"
def conv(vs,name,*subs):
    r=lt.alt(C,("VIN in 0 1.0","VIN in 0 "+pwl(vs)),(".tran 0 460n 0 0.2n",f".tran 0 {450*len(vs)+8}n 0 0.5n"),*subs,name=name); return [int(round(float(np.interp((k+1)*TS+5e-9,r.x,r["V(code)"])))) for k in range(len(vs))]
def sweep(vs,tag,*subs,n=8):
    vs=list(vs); P=[vs[i:i+n] for i in range(0,len(vs),n)]
    with T(4) as p: o=list(p.map(lambda a:conv(a[1],f"cap{tag}{a[0]}",*subs),enumerate(P)))
    return [c for q in o for c in q]
if __name__=="__main__":
    t=time.time(); k=np.arange(4,256,8); v=1.8*(k+.5)/256; print(np.array(sweep(v,"a"))-k, round(time.time()-t))
