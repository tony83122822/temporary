"""Run LTspice in batch mode (Wine on Linux) and read its .raw and .log files."""
import subprocess,os,shutil,re,numpy as np
W=os.path.expanduser("~/.wine/drive_c/lt"); EXE="/tmp/w/ltx/LTspice.exe"
os.makedirs(W,exist_ok=True)
def ensure_x():
    if subprocess.run(["pgrep","Xvfb"],capture_output=True).returncode: subprocess.Popen(["Xvfb",":77","-screen","0","1024x768x24"],stdout=-3,stderr=-3); import time; time.sleep(1)
def run(path):
    ensure_x(); b=os.path.basename(path); st,ext=os.path.splitext(b); st2=st+"_"+ext[1:]; p=f"{W}/{st2}{ext}"; shutil.copy(path,p)
    for e in("log","raw"): 
        if os.path.exists(f"{W}/{st2}.{e}"): os.remove(f"{W}/{st2}.{e}")
    subprocess.run(["wine",EXE,"-b",f"C:\\lt\\{st2}{ext}"],env={**os.environ,"DISPLAY":":77","WINEDEBUG":"-all"},stdin=-3,stdout=-3,stderr=-3,timeout=60)
    log=open(f"{W}/{st2}.log","rb").read(); log=(log.decode("utf-16le",errors="ignore") if b"\0" in log[:40] else log.decode("latin1")).replace("\r","")
    bad=[l for l in log.split("\n") if not re.match(r'Circuit|C:|Files|Direct Newton',l) and re.search(r"rror|FAIL|fatal|ailed|nknown|Convergence|Expected|\^\^\^",l)]
    if bad: print("LTSPICE:",b,bad[:4])
    return Res(log,f"{W}/{st2}.raw")
class Res:
    def __init__(s,log,raw):
        s.log=log; s.m={}
        for l in log.split("\n"):
            m=re.match(r"(\w+): .*?=\(?([-+\d.eE]+)(dB)?(?:,([-+\d.eE]+).)?",l)
            if m: s.m[m[1]]=float(m[2]) if not m[4] else (float(m[2]),float(m[4]))
            m=re.match(r"(\w+): .* AT ([-+\d.eE]+)\s*$",l)
            if m: s.m[m[1]]=float(m[2])
            m=re.match(r"(\w+)=([-+\d.eE]+) FROM",l)
            if m: s.m[m[1]]=float(m[2])
        s.read(raw)
    def read(s,fn):
        s.v={}
        if not os.path.exists(fn): return
        b=open(fn,"rb").read(); k="Binary:\n".encode("utf-16le"); i=b.find(k)
        if i<0: return
        h=b[:i].decode("utf-16le"); b=b[i+len(k):]; nv=int(re.search(r"No. Variables:\s*(\d+)",h)[1]); n=int(re.search(r"No. Points:\s*(\d+)",h)[1]); fl=re.search(r"Flags: (.*)",h)[1]
        names=[l.split("\t")[2].lower() for l in h.split("Variables:\n")[1].strip("\n").split("\n")][:nv]
        if "complex" in fl: d=np.frombuffer(b,"<c16",n*nv).reshape(n,nv); s.v={a:d[:,j] for j,a in enumerate(names)}; s.x=d[:,0].real
        elif "double" in fl: d=np.frombuffer(b,"<f8",n*nv).reshape(n,nv); s.v={a:d[:,j] for j,a in enumerate(names)}; s.x=d[:,0]
        else:
            d=np.frombuffer(b,np.dtype([("x","<f8"),("y","<f4",(nv-1,))]),n); s.v={a:d["y"][:,j] for j,a in enumerate(names[1:])}; s.x=np.abs(d["x"]) if names[0]=="time" else d["x"].copy(); s.v[names[0]]=s.x
        s.stepped="stepped" in fl
    def steps(s):
        """split a stepped sweep into a list of slices"""
        x=s.x; up=np.sign(x[1]-x[0]); c=[0]+[i for i in range(1,len(x)) if (x[i]-x[i-1])*up<0]+[len(x)]
        return [slice(a,b) for a,b in zip(c,c[1:])]
    def __getitem__(s,k): return s.v[k.lower()]
def op(r):
    """device operating points printed by '.options logopinfo': {'M1':{'Gm':..}}"""
    o={}; d=None
    for l in r.log.split("\n"):
        t=l.split()
        if not t: d=None
        elif t[0]=="Name:": ns=t[1:]; d=[o.setdefault(n,{}) for n in ns]
        elif d and t[0].endswith(":") and len(t)>len(d):
            for x,v in zip(d,t[1:]):
                try: x[t[0][:-1]]=float(v)
                except ValueError: pass
    return {k.upper():v for k,v in o.items()}
def both(d,names):
    """run the .asc and .cir of every name in parallel; stop if they disagree"""
    from concurrent.futures import ThreadPoolExecutor
    ensure_x(); fs=[f"{d}/{n}.{e}" for n in names for e in("asc","cir")]
    with ThreadPoolExecutor(4) as p: r=dict(zip(fs,p.map(run,fs)))
    for n in names:
        a,b=r[f"{d}/{n}.asc"],r[f"{d}/{n}.cir"];  assert a.v and b.v,("no result",n); nn=lambda r:{k for k in r.v if k.startswith("v(") and not re.match(r"v\(n\d+\)",k)}; assert nn(a)==nn(b),(n,nn(a)^nn(b))
        for k in a.m:
            x,y=np.atleast_1d(a.m[k]),np.atleast_1d(b.m[k])
            assert np.allclose(x,y,rtol=1e-3,atol=1e-12),(n,k,x,y)
        for k in a.v:
            if k in b.v and len(a.v[k])==len(b.v[k]): assert np.allclose(a.v[k],b.v[k],rtol=5e-3,atol=1e-6),(n,k)
        print(n,a.m,"asc=cir")
    return {n:r[f"{d}/{n}.asc"] for n in names}
def alt(path,*subs,name="alt"):
    """run a .cir after text replacements (used to check exercise answers)"""
    t=open(path).read()
    for a,b in subs:
        if a[0]=="@":   # ("@I1","R1 * 21k"): swap component I1, * keeps its first two nodes
            m=re.search(rf"^{a[1:]} (\S+ \S+) .*$",t,re.M); assert m,a; t=t.replace(m[0],b.replace("*",m[1]))
        else: assert a in t,a; t=t.replace(a,b)
    p=f"/tmp/w/{name}.cir"; open(p,"w").write(t); return run(p)
