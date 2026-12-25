"""Make ngspice versions of the course netlists (NAME.cir -> NAME_ngspice.cir) and compare them with LTspice."""
import re,glob,os,subprocess,sys
T="/mnt/project-files/tutorials"
KFS=0.7676e-3**2*8.632e-3/7.868e-5
# NAME: plot commands that replace the automatic choice
PLOT=dict(
 pwm_filter=["plot v(out64) v(out128) v(out192)"], ldo_esr=["plot v(out)"], ldo_input_sweep=["plot v(out)"], ldo_load_step=["plot v(out)"],
 bjt_pair_dc=["plot @r1[i] @r2[i]"], mos_pair_dc=["plot @r1[i] @r2[i]"], opamp_input_range=["plot v(inp) v(out)"], ota_buffer_range=["plot v(inp) v(o1)"],
 opamp_slew=["plot v(inp) v(out)"], bjt_opamp_slew=["plot v(inp) v(out)"], folded_step=["plot v(inp) v(out)"], opamp_buffer_step=["plot v(inp) v(out)"],
 inverter_delay=["plot v(in) v(out)"], sample_hold=["plot v(in) v(out)"], sc_resistor=["plot v(x)","plot i(vout)"], sram_read=["plot v(q) v(bl) v(blb) v(wl)"],
 sram_read_sizes=["plot v(q)"], switch_error_nmos=["plot v(out)"], switch_error_tgate=["plot v(out)"], sc_filter=["plot v(out)"], comparator=["plot v(ck) v(op) v(on)"],
 comparator_speed=["plot v(op)-v(on)"], feedback_gain_error=[], nand2=["plot v(a) v(b)+2 v(out)+4"], nor2=["plot v(a) v(b)+2 v(out)+4"], nand2_worst=["plot v(a) v(b) v(out)"], nor2_worst=["plot v(a) v(out)"],
 sar_dac=["plot v(dac)"], class_b_feedback=["plot v(in) v(out)"], rlc_three_r=["plot v(out)"], closed_loop_step=["plot v(out)"], cs_sine=["plot v(out)"])
def vec(e):
    """LTspice expression -> ngspice expression"""
    e=re.sub(r"\bI\((R\w+)\)",lambda m:f"@{m[1].lower()}[i]",e,flags=re.I); e=re.sub(r"\bI\((V\w+)\)",lambda m:f"i({m[1].lower()})",e,flags=re.I)
    return re.sub(r"\bV\(onoise\)","onoise_spectrum",re.sub(r"\bph\(","180/pi*cph(",e),flags=re.I)
def pwl(folder,l):
    m=re.search(r"PWL file=(\S+)",l,re.I)
    if not m: return l
    p=[x.split() for x in open(f"{folder}/{m[1]}") if x.strip()]; o=l[:m.start()]+"PWL(\n"
    for i in range(0,len(p),5): o+="+ "+"  ".join(" ".join(x) for x in p[i:i+5])+"\n"
    return o+"+ )"
def convert(fn):
    name=os.path.basename(fn)[:-4]; L=open(fn).read().split("\n"); title=L[0]; out=[title+" (ngspice)"]; meas=[]; step=[]; an=None; four=None; mc=False
    if any("DFLOP" in l or ".include" in l for l in L): return None
    for l in L[1:]:
        k=l.split()[0].lower() if l.split() else ""
        if k==".end" or not k: continue
        if k==".meas": meas.append(l.split(None,3)[2:]); continue
        if k==".step": step=l.split()[1:]; continue
        if k==".four": four=l.split(None,3)[1:]; continue
        if k==".options":
            continue
        if k in(".tran",".ac",".dc",".op",".noise"): an=l.split()[0][1:].lower(); al=l; 
        if k==".tran":
            p=l.split()[1:]; u=[x for x in p if x.lower()=="uic"]; p=[x for x in p if x.lower()!="uic"]; p=(["0"]+p if len(p)==1 else p); step_=p[3] if len(p)>3 else "@@"; l=".tran "+" ".join([step_,p[1]]+(p[2:4] if len(p)>3 else [])+u)
            if step_=="@@":
                q=re.match(r"\{?([\d.]+)([a-z]*)",p[1]); l=l.replace("@@",f"{float(q[1])/2000:g}{q[2]}")
        m=re.match(r"(E\w+) (\S+ \S+) (\S+) (\S+) table=\((.*)\)",l)
        if m: q=m[5].split(","); l=f"{m[1]} {m[2]} TABLE {{V({m[3]},{m[4]})}} = "+" ".join(f"({a},{b})" for a,b in zip(q[::2],q[1::2]))
        l=l.replace("Ø","")
        if "gauss(" in l: mc=True; l=re.sub(r"\{gauss\(([^)]*)\)\}",r"{agauss(0,\1,1)}",l)
        out.append(pwl(os.path.dirname(fn),l))
    if name=="corner_slow": out=[re.sub(r"^(\.tran \S+) 80n",r"\1 140n",l) for l in out]   # the slow ring needs a longer run in ngspice
    nets={x.lower() for l in out if re.match(r"[A-Za-z]",l) for x in l.split()[1:5]}
    if any(re.match(r"M",l) for l in out) and nets&{"n1","p1"}:   # a net may not share its name with a model
        out=[re.sub(r"\bP1(?= W=| PMOS)","PCH",re.sub(r"\bN1(?= W=| NMOS)","NCH",l)) for l in out]
    if step and step[1]=="KF":   # ngspice divides flicker noise by Cox twice and uses ID, LTspice uses gm; this KF gives equal noise
        step=[f"{float(x)*KFS:.3g}" if re.match(r"[\d.]+e-",x) else x for x in step]; out.insert(1,"* KF is smaller than in the LTspice file, because ngspice uses another flicker noise formula")
    var=None; vals=[]
    if step and not mc:
        if step[0]=="dec": raise SystemExit("dec step")
        i=1 if step[0]!="param" else 0
        var=step[i] if step[0]!="param" else step[1]; r=step[step.index(var)+1:]
        if r[0]=="list": vals=r[1:]
        else:
            num=lambda x:float(re.sub(r"([\d.]+)([a-zA-Z]*)",lambda m:m[1]+dict(k="e3",m="e-3",u="e-6",n="e-9",p="e-12",meg="e6").get(m[2].lower(),""),x)) if not re.search(r"e-?\d",x) else float(x)
            a,b,d=map(num,r[:3]); vals=[f"{a+j*d:g}" for j in range(int(round((b-a)/d))+1)]
        if not any(re.match(rf"\.param {var}=",o) for o in out): out.insert(1,f".param {var}={vals[0]}")
    txt="\n".join(out); nets=set(re.findall(r"[a-z]\w*",txt.lower()))
    save=sorted(set(re.findall(r"\bI\((R\w+)\)"," ".join(" ".join(m) for m in meas),re.I))|({"R1","R2"} if name.endswith("pair_dc") else set()))
    if save: out.append(".save all "+" ".join(f"@{x.lower()}[i]" for x in save))
    # ---- control block
    C=[]; body=[]; pr=[]; n=0
    def helper():
        """next free helper vector name that is not a node of the circuit"""
        nonlocal n
        n+=1
        while f"y{n}" in nets: n+=1
        return f"y{n}"
    def ex(e):
        e=vec(e.strip())
        if re.fullmatch(r"(v|i)\(\w+\)",e.lower()): return e.lower()
        v=helper(); body.append(f"let {v} = {e}"); return v
    known=[]
    def num_(e):
        """right-hand side: number or expression of earlier results"""
        nonlocal n
        e=e.strip()
        if re.fullmatch(r"[-+\d.eE]+[a-zA-Z]*",e): return e
        n+=1
        for v in re.findall(r"\{(\w+)",e): e=re.sub(rf"\{{([^}}]*)\}}",r"(\1)",e)
        if var: e=re.sub(rf"\b{var}\b","$val",e)
        body.append(f"let t{n} = {e}"); return f"$&t{n}"
    for nm,rest in [(m[0],m[1]) for m in [(" ".join(m)).split(None,1) for m in meas]]:
        rest=rest.strip(); u=rest.split()[0].upper(); r=rest.split(None,1)[1] if " " in rest else ""
        cond=lambda s:re.sub(r"\b(FROM|TO)=([A-Za-z]\w*)",r"\1=$&\2",re.sub(r"FROM (\S)",r"FROM=\1",re.sub(r"TO (\S)",r"TO=\1",s))).lower()
        if u=="PARAM": body.append(f"let {nm} = "+(re.sub(rf"\b{var}\b","$val",r) if var else r))
        elif an=="noise": body.append(f"let {nm} = onoise_total")
        elif u=="FIND" and " AT=" in r.upper(): a,b=re.split(r" AT=",r,flags=re.I); body.append(f"meas {an} {nm} FIND {ex(a)} AT={num_(b)}")
        elif u=="DERIV": a,b=re.split(r" AT=",r,flags=re.I); v=helper(); body+=[f"let {v} = deriv({vec(a)})"]; body.append(f"meas {an} {nm} FIND {v} AT={b}")
        elif u in("FIND","WHEN"):
            a,w=(re.split(r" WHEN ",r,flags=re.I) if u=="FIND" else (None,r)); m=re.match(r"(.+?)=(\S+)(.*)$",w); lh,rh,tl=m.groups()
            if re.search(r"[VI]\(",rh): lh=f"{lh}-({rh})"; rh="0"
            f=(f"FIND {ex(a)} " if a else ""); y=ex(lh); body.append(f"meas {an} {nm} {f}WHEN {y}={num_(rh)}{tl}")
        elif u=="TRIG":
            m=re.match(r"(.+) VAL=(\S+) (\w+=\d+) TARG (.+) VAL=(\S+) (\w+=\d+)",r); body.append(f"meas {an} {nm} TRIG {ex(m[1])} VAL={num_(m[2])} {m[3]} TARG {ex(m[4])} VAL={num_(m[5])} {m[6]}")
        else:
            m=re.match(r"(.+?)( FROM.*)?$",r); body.append(f"meas {an} {nm} {u} {ex(m[1])}{cond(m[2] or '')}")
        pr.append(nm)
    if name=="feedback_gain_error": body.append("let gain = mag(v(out))"); pr.append("gain")
    out2="\n".join(out); logn=lambda e:e
    P=PLOT.get(name)
    if P is None:
        v=[x for x in("in","inp","ck","wl","out","o1","op","on","n5","vref","bl","q","qb","dac") if re.search(rf"\b{x}\b",out2.lower())]
        iv=[x for x in("vo","vds","vce") if re.search(rf"^{x} ",out2,re.I|re.M)]
        if an=="ac": o_=[x for x in v if x in("out","o1")][:1] or v[-1:]; P=[f"plot db(v({o_[0]}))",f"plot 180/pi*cph(v({o_[0]}))"]
        elif an=="dc": P=["plot "+" ".join(f"-i({x})" for x in iv)] if iv else ["plot "+" ".join(f"v({x})" for x in v if x not in("in","inp"))]
        elif an=="noise": P=["plot onoise_spectrum loglog"]
        elif an=="tran": P=["plot "+" ".join(f"v({x})" for x in v)]
        else: P=[]
    D={"vx":""}
    if mc:
        C+=["let mean = 0","let sq = 0","let k = 0","set curplotmc = $curplot","dowhile k < 300","  reset","  op","  let x = -i(vo)","  set value = $&x","  setplot $curplotmc","  let mean = mean + $value/300","  let sq = sq + $value^2/300","  let k = k + 1","end","let sigma = sqrt(sq - mean^2)","let spread = 100*sigma/mean","print mean sigma spread"]; P=[]
    elif var:
        C+=[f"foreach val {' '.join(vals)}",f"  alterparam {var.lower()}=$val","  reset","  run"]+["  "+x for x in body]
        if pr: C.append("  echo {0} = $val: ".format(var)+"  ".join(f"{x} = $&{x}" for x in pr))
        elif an=="op": C.append("  print "+" ".join(re.findall(r"^(V\w+) ",out2,re.M) and [f"-i({x.lower()})" for x in re.findall(r"^(VO|VX)\b",out2,re.M|re.I)][-1:] or ["all"]))
        C.append("end")
        if P: P=[re.sub(r"(v\(\w+\)|-?i\(\w+\)|onoise_spectrum)(?!\w)",r"@@\1",p) for p in P]
    else:
        C+=["run"]+body
        own=[x for x in pr if not any(re.match(rf"meas \w+ {x} ",b) for b in body)]   # meas prints its own result
        if own: C.append("print "+" ".join(own))
        if an=="op": C+=["print all"]+[f"show {k} : {q}" for k,q in (("m","id vgs vds von vdsat gm gds"),("q","ic ib vbe gm")) if re.search(rf"^{k}\w* ",out2,re.I|re.M)]
        if four: C.append(f"fourier {four[0]} {four[2].lower()}")
    if var and P:
        k=len(vals); pre={"tran":"tran","ac":"ac","dc":"dc","op":"op","noise":"noise"}[an]
        num=lambda j:2*j+1 if an=="noise" else j+1
        PP=[]
        for p in P:
            items=[x for x in p.split()[1:]]; core=[x for x in items if "@@" in x]; tail=[x for x in items if "@@" not in x]
            if len(core)>2 and k>1: core=core[-2:]
            PP.append("plot "+" ".join(re.sub("@@(-?)",lambda m:"@@"+m[1],x).replace("@@-i(",f"-{pre}{num(j)}.i(").replace("@@",f"{pre}{num(j)}.") for j in range(k) for x in core)+(" " if tail else "")+" ".join(tail))
        P=PP
    if not P: C+=["if $?batchmode","  quit","end"]
    if P: C+=["if $?batchmode","  quit","else"]+["  "+p+(" xlog" if an=="ac" and "xlog" not in p else "") for p in P]+["end"]
    return "\n".join(out+["",".control"]+C+[".endc",".end",""])
def ng(txt,cwd="/tmp/w/ng",raw=False,name="x",to=50):
    if raw: txt=txt.replace("if $?batchmode",f"write {cwd}/{name}.raw all\nif $?batchmode",1)
    f=f"{cwd}/{name}.cir"; open(f,"w").write(txt); r=subprocess.run(["ngspice","-b",f],capture_output=True,text=True,timeout=to,errors="replace",cwd=cwd); return r.stdout+r.stderr
SKIP=r"^\s*$|^Note|^Circuit|^Reset|^Doing|^No\. of|^Using|^Warning|^\s*[Mm]odel issue|^Initial|^-+$|^Node|^\S+\s+[-+\d.e]+$|not a standard|^Total|^Maximum|^Current|^Shared|^Text|^Stack|^Library|^DRAM"
def result(out):
    """lines that a reader looks for in the output"""
    return [l.rstrip() for l in out.split("\n") if not re.search(SKIP,l)]
CAP="In its MOSFET model, a transistor that is off has more gate capacitance than in LTspice. Lesson 45 measures this."
CAPQ=" QSPICE gives values close to those of ngspice."
NOTES={14:"Each run uses other random numbers, so the spread changes a little from run to run, as it does in LTspice.",
 10:"The bandwidth of the cascode is 42 MHz here and 41 MHz in LTspice. The two programs model the gate capacitance a little differently.",
 19:"The unity-gain frequency is 29.4 MHz here and 28.6 MHz in LTspice, because the capacitance models differ a little.",
 20:"High-frequency values can differ from LTspice by a few percent, because the capacitance models differ a little.",
 23:"The unity-gain frequency is 33.5 MHz here and 32.5 MHz in LTspice, because the capacitance models differ a little.",
 24:"The two programs also use different flicker noise formulas. With the same KF, ngspice would give far more noise. So KF is 6.46e-30 in this file instead of 1e-25, and the noise is then equal.",
 26:"The peak `vmax` is 1.247 V here and 1.223 V in LTspice. During the peak the big PMOS is off, and "+CAP[0].lower()+CAP[1:],
 27:"The delays are longer than in LTspice: 0.44 and 0.36 ns instead of 0.32 and 0.34 ns. "+CAP,
 28:"The delays are longer than in LTspice, most of all for the NOR gate: 0.61 ns instead of 0.23 ns for the falling edge. "+CAP+" The wide PMOS transistors of a NOR gate make this large."+CAPQ,
 29:"The period is 25 ns here and 18 ns in LTspice. "+CAP+" In a ring oscillator half of the transistors are off at any time."+CAPQ,
 30:"All periods are 1.3 to 1.5 times those in LTspice, but the corners change them by similar factors. "+CAP+" The slow corner also needs a longer run, 140 ns.",
 35:"The disturbed node reaches 0.26 V here for the 4u transistor and 0.27 V in LTspice.",
 36:"The error of the NMOS switch agrees with LTspice within 1 mV. The transmission gate differs more at high inputs, up to 11 mV, because the capacitance of the transistors that are off differs.",
 38:"The decision takes about 5 to 10% longer than in LTspice, because the capacitance models differ."}
def num_fmt(l):
    return re.sub(r"(?<![\w.])-?\d+\.\d{3,}(?:[eE][-+]\d+)?",lambda m:(lambda x:f"{x:.3e}" if x and not 1e-2<=abs(x)<1e5 else f"{x:.4g}")(float(m[0])),l)
def lesson(num,d):
    """write and run the ngspice files of a lesson folder; returns (names, printed lines, has_plots) """
    import json,hashlib; cf=f"{T}/source/ngspice-results.json"; C=json.load(open(cf)) if os.path.exists(cf) else {}; R=[]; names=[]; plots=False
    for f in sorted(glob.glob(d+"/circuits/*.cir")):
        if f.endswith("_ngspice.cir"): continue
        n=os.path.basename(f)[:-4]; t=convert(f)
        if t is None: continue
        open(f[:-4]+"_ngspice.cir","w").write(t); names.append(n); plots|="  plot " in t; h=hashlib.md5(t.encode()).hexdigest()
        if C.get(n,{}).get("h")!=h:
            os.makedirs("/tmp/w/ng",exist_ok=True); o=ng(t,name="lesson_"+n,to=100); C[n]=dict(h=h,out=[re.sub(r"\s+(targ|trig|from|to|at)=\s*\S+","",x) for x in result(o)]); bad=[x for x in C[n]["out"] if re.search("rror|failed",x)]
            if bad: print("NGSPICE",n,bad[:3])
            import fcntl
            with open("/tmp/w/ng/lock","w") as k_:
                fcntl.flock(k_,2); A=json.load(open(cf)) if os.path.exists(cf) else {}; A[n]=C[n]; C=A; json.dump(C,open(cf,"w"),indent=1)
        o=C[n]["out"]; v=[x for x in o if re.match(r"\w+ = \S+: ",x)] or [x for x in o if re.match(r"\w+ +=",x) and "/" not in x and not re.match(r"\w+#|-i",x)]
        if re.search(r"(?mi)^\.op",t) and "agauss" not in t: continue
        v=[re.sub(r" +="," =",re.sub(r"\s{2,}"," ",x)) for x in v]; v=[num_fmt(x) for x in v]
        if ": " not in " ".join(v): v=["  ".join(v[i:i+3]) for i in range(0,len(v),3)]
        if v: R+=[n]+["   "+x for x in v]
    return names,R,plots
