import subprocess,re,json,math,numpy as np
O='/mnt/project-files/lesson-01-rc-low-pass/circuits/'
def ng(deck,name):
    open(name,'w').write(deck); r=subprocess.run(['ngspice','-b',name],capture_output=True,text=True); return r.stdout+r.stderr
res={}
# delivered .cir files unmodified, driven by a control block appended for data export
for n,cmd in(('ac',"wrdata ac.txt vdb(out) cph(out)\nmeas ac fc when vdb(out)=-3.0103 fall=1\nmeas ac d1k find vdb(out) at=1k\nmeas ac d10k find vdb(out) at=10k\nmeas ac d100k find vdb(out) at=100k\nmeas ac d100 find vdb(out) at=100"),
 ('step',"wrdata step.txt v(in) v(out)\nmeas tran t63 when v(out)=0.632121 rise=1\nmeas tran vtau find v(out) at=100.5u\nmeas tran v5 find v(out) at=500.5u\nmeas tran t10 when v(out)=0.1 rise=1\nmeas tran t90 when v(out)=0.9 rise=1")):
    d=open(O+f'rc_lowpass_{n}.cir').read().replace('\r','')
    r0=subprocess.run(['ngspice','-b',O+f'rc_lowpass_{n}.cir'],capture_output=True,text=True); print(n,'as delivered rc',r0.returncode,(r0.stdout+r0.stderr)[-300:])
    out=ng(d.replace('.end',f'.control\nrun\n{cmd}\n.endc\n.end'),n+'_t.cir'); print(out[-900:])
def acpt(R,C,f,RL=None,dc=False):
    d=f"* t\nV1 in 0 AC 1\nR1 in out {R}\nC1 out 0 {C}\n"+(f"RL out 0 {RL}\n" if RL else '')+f".control\nac dec 1000 1 10Meg\nmeas ac m find vm(out) at={f}\nmeas ac p find vp(out) at={f}\nmeas ac g0 find vm(out) at=1\nlet h=vm(out)/vm(out)[0]\nmeas ac fc when h=0.70710678 fall=1\n.endc\n.end\n"
    o=ng(d,'p.cir'); return {k:float(v) for k,v in re.findall(r'^(m|p|g0|fc)\s*=\s*(\S+)',o,re.M)}
for f in (100,159.15,500,1000,1591.5,5000,10000,15915,100000):
    m=acpt(1e3,1e-7,f); x=f/1591.5494
    print(f,m['m'],20*math.log10(m['m']),math.degrees(m['p']),'| theory',1/math.sqrt(1+x*x),-10*math.log10(1+x*x),-math.degrees(math.atan(x)))
for a in ((10e3,1e-7,1),(1e3,15e-9,1),(1e3,16e-9,1),(1e3,1e-7,1,1e3),(160e3,1e-12,1)): print(a,acpt(*a))
# circuitjs1 sources: sine at three frequencies, 1 us trapezoidal steps like the browser version; and 500 Hz square
for f in (159.15,1591.5,15915):
    T=1/f; print('sine',f,re.findall(r'^pk\s*=\s*(\S+)',ng(f"* s\nV1 in 0 SIN(0 1 {f})\nR1 in out 1k\nC1 out 0 100n\n.control\ntran 1u {12*T+1e-3} 0 1u\nmeas tran pk max v(out) from={8*T+1e-3} to={12*T+1e-3}\n.endc\n.end\n",'s.cir'),re.M))
