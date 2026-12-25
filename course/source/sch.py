"""One schematic description -> LTspice .asc, QSPICE .qsch, .cir netlist and a figure.
Coordinates are LTspice units (grid 16, y grows downwards)."""
import re
# name: (netlist prefix letter, qspice type, pins [(name,x,y)], lines, circles, arcs, polygons)
npnL=[(16,80,16,16),(16,32,64,0),(16,48,0,48)]
mosL=[(48,80,48,96),(16,80,48,80),(16,8,16,24),(16,40,16,56),(16,72,16,88),(0,80,8,80),(8,16,8,80),(48,16,16,16),(48,0,48,16)]
SYM={
"res":("R","R",[("A",16,16),("B",16,96)],[(16,88,16,96),(0,80,16,88),(32,64,0,80),(0,48,32,64),(32,32,0,48),(16,16,16,24),(16,24,32,32)],[],[]),
"cap":("C","C",[("A",16,0),("B",16,64)],[(16,36,16,64),(16,28,16,0),(0,28,32,28),(0,36,32,36)],[],[]),
"ind":("L","L",[("A",16,16),("B",16,96)],[(16,16,16,22),(16,90,16,96)],[],[(16,30.5,8.5),(16,47.5,8.5),(16,64.5,8.5),(16,81.5,8.5)]),
"voltage":("V","V",[("+",0,16),("-",0,96)],[(-8,36,8,36),(-8,76,8,76),(0,28,0,44),(0,96,0,88),(0,16,0,24)],[(0,56,32)],[]),
"current":("I","I",[("+",0,0),("-",0,80)],[(0,56,4,44),(0,56,-4,44),(-4,44,4,44),(0,24,0,44),(0,80,0,72),(0,0,0,8)],[(0,40,32)],[]),
"e":("E","E",[("+",0,16),("-",0,96),("P",-48,32),("N",-48,80)],[(-48,32,-32,32),(-32,32,-24,36),(-48,80,-32,80),(-32,80,-24,76),(0,16,0,24),(0,96,0,88),(-48,72,-40,72),(-48,40,-40,40),(-44,36,-44,44),(-4,72,4,72),(-4,40,4,40),(0,36,0,44)],[(0,56,32)],[]),
"diode":("D","D",[("+",16,0),("-",16,64)],[(0,44,32,44),(0,20,32,20),(32,20,16,44),(0,20,16,44),(16,0,16,20),(16,44,16,64)],[],[]),
"npn":("Q","QN",[("C",64,0),("B",0,48),("E",64,96)],npnL+[(44,76,36,84),(64,96,44,76),(64,96,36,84),(40,80,16,64)],[],[]),
"pnp":("Q","QP",[("C",64,0),("B",0,48),("E",64,96)],npnL+[(16,64,44,76),(44,76,36,84),(16,64,36,84),(40,80,64,96)],[],[]),
"nmos4":("M","MN",[("D",48,0),("G",0,80),("S",48,96),("B",48,48)],mosL+[(40,48,48,48),(16,48,40,44),(16,48,40,52),(40,44,40,52)],[],[]),
"pmos4":("M","MP",[("D",48,0),("G",0,80),("S",48,96),("B",48,48)],mosL+[(16,48,24,48),(48,48,24,44),(48,48,24,52),(24,44,24,52)],[],[]),
}
SYM["nmos"]=("M","MN",SYM["nmos4"][2][:3],SYM["nmos4"][3]+[(48,48,48,80)],[],[])
SYM["pmos"]=("M","MP",SYM["pmos4"][2][:3],SYM["pmos4"][3]+[(48,48,48,80)],[],[])
# figure only (not exported to SPICE)
SYM["opamp"]=("X","X",[("N",0,16),("P",0,64),("O",128,40)],[(16,-16,16,96),(16,-16,112,40),(16,96,112,40),(0,16,16,16),(0,64,16,64),(112,40,128,40),(24,16,36,16),(24,64,36,64),(30,58,30,70)],[],[])
LAB={"opamp":(74,2,90),"res":(36,40,76),"ind":(36,40,80),"cap":(24,8,56),"diode":(24,4,64),"voltage":(38,44,68),"current":(38,30,54),"e":(36,46,96)}
def tf(rot,x,y):
    a,b={"0":(x,y),"90":(-y,x),"180":(-x,-y),"270":(y,-x)}[rot[1:]]  # LTspice rotates first, then mirrors
    return (-a if rot[0]=="M" else a,b)
KFQ=3.747e-4   # QSPICE needs this much smaller flicker noise KF than LTspice (measured for lesson 24, at its bias point)
def qspice(dirs):
    """directives as QSPICE needs them; see course/VERIFICATION.md"""
    out=[]
    for d in dirs:
        if re.match(r"\.meas.*\bTRIG\b",d,re.I): d=re.sub(r"\s+VAL=","=",d)   # QPOST does not read VAL=
        d=d.replace("sqrt(1.5*(","sqrt((")                                   # the factor 1.5 is right for LTspice only
        if d.startswith(".step param KF list"): d=re.sub(r"[\d.]+e-\d+",lambda m:f"{float(m[0])*KFQ:.4g}",d)
        if d.startswith(".nodeset V(vref)"): d+=" V(c)=0.6 V(vdd)=1.8"       # bandgap: finds no operating point without these
        out.append(d)
    # QPOST gives FIND the value of DERIV if the DERIV line comes after it: write DERIV first
    meas=iter(sorted((d for d in out if re.match(r"\.meas",d,re.I)),key=lambda d:not re.search(r"\bDERIV\b",d)))
    return [next(meas) if re.match(r"\.meas",d,re.I) else d for d in out]
class Comp:
    def __init__(s,k,n,x,y,rot,val,show,nm): s.k,s.n,s.x,s.y,s.rot,s.val,s.show,s.nm=k,n,x,y,rot,val,show,nm
    def pt(s,x,y): a,b=tf(s.rot,x,y); return (s.x+a,s.y+b)
    def __getitem__(s,p): return next(s.pt(x,y) for n,x,y in SYM[s.k][2] if n==p)
class Sch:
    def __init__(s,title): s.title=title; s.c=[]; s.wires=[]; s.flags=[]; s.dirs=[]; s.notes=[]
    def add(s,k,n,x,y,val,rot="R0",show=None,nm=None):
        """k symbol, n name, val netlist value, show = label printed in the figure, nm = figure name"""
        c=Comp(k,n,x,y,rot,val,val if show is None else show,n if nm is None else nm); s.c.append(c); return c
    def put(s,k,n,pin,at,val,rot="R0",**kw):
        """place so that the given pin lands on point `at`"""
        px,py=next((x,y) for q,x,y in SYM[k][2] if q==pin); a,b=tf(rot,px,py)
        return s.add(k,n,at[0]-a,at[1]-b,val,rot,**kw)
    def w(s,*p):
        p=[tuple(q) for q in p]
        for a,b in zip(p,p[1:]):
            if a[0]!=b[0] and a[1]!=b[1]: s.w(a,(b[0],a[1]),b)
            elif a!=b: s.wires.append((a,b))
    def gnd(s,p): s.flags.append((tuple(p),"0"))
    def net(s,p,n,side=None): s.flags.append((tuple(p),n,side))
    def d(s,*t): s.dirs+=t
    # ---- connectivity
    def nets(s):
        par={}
        def f(a):
            par.setdefault(a,a)
            while par[a]!=a: a=par[a]
            return a
        def u(a,b): par[f(a)]=f(b)
        on=lambda p,a,b: min(a[0],b[0])<=p[0]<=max(a[0],b[0]) and min(a[1],b[1])<=p[1]<=max(a[1],b[1])
        pts=[c[p[0]] for c in s.c for p in SYM[c.k][2]]+[g[0] for g in s.flags]+[q for w in s.wires for q in w]
        for a,b in s.wires:
            for p in pts:
                if on(p,a,b): u(p,a)
        for p in pts: f(p)
        byname={}
        for g in s.flags:
            if g[1] in byname: u(g[0],byname[g[1]])
            byname[g[1]]=g[0]
        nm={f(g[0]):g[1] for g in reversed(s.flags)}; i=0
        for g in s.flags:
            if g[1]=="0": nm[f(g[0])]="0"
        for c in s.c:
            for p in SYM[c.k][2]:
                r=f(c[p[0]])
                if r not in nm: i+=1; nm[r]=f"n{i}"
        s._nm=lambda p:nm[f(tuple(p))]
        # sanity: every pin must share its net with something
        cnt={}
        for c in s.c:
            for p in SYM[c.k][2]: cnt.setdefault(s._nm(c[p[0]]),[]).append(c.n+"."+p[0])
        for n,l in cnt.items():
            if len(l)<2 and not any(g[1]==n for g in s.flags): raise SystemExit(f"{s.title}: floating net {n} {l}")
        return s._nm
    def lines(s):
        nm=s.nets(); o=[]
        for c in s.c:
            ns=[nm(c[p[0]]) for p in SYM[c.k][2]]
            if c.k in("nmos","pmos"): ns.append(ns[2])
            n=c.n if c.n[0].upper()==SYM[c.k][0] else SYM[c.k][0]+c.n
            o.append(f"{n} {' '.join(ns)} {c.val}")
        return o
    def cir(s): return "* "+s.title+"\n"+"\n".join(s.lines()+s.dirs)+"\n.end\n"
    def box(s):
        X=[p[0] for w in s.wires for p in w]+[c[p[0]][0] for c in s.c for p in SYM[c.k][2]];Y=[p[1] for w in s.wires for p in w]+[c[p[0]][1] for c in s.c for p in SYM[c.k][2]]
        return min(X),min(Y),max(X),max(Y)
    def asc(s):
        o=["Version 4","SHEET 1 1600 1100"]
        for a,b in s.wires: o.append(f"WIRE {b[0]} {b[1]} {a[0]} {a[1]}")
        for g in s.flags: o.append(f"FLAG {g[0][0]} {g[0][1]} {g[1]}")
        for c in s.c:
            o.append(f"SYMBOL {c.k} {c.x} {c.y} {c.rot}")
            if c.k in("res","ind") and c.rot in("R90",): o+=["WINDOW 0 0 56 VBottom 2","WINDOW 3 32 56 VTop 2"]
            if c.k=="cap" and c.rot=="R90": o+=["WINDOW 0 0 32 VBottom 2","WINDOW 3 32 32 VTop 2"]
            o+=[f"SYMATTR InstName {c.n}",f"SYMATTR Value {c.val}"]
        x0,y0,x1,y1=s.box(); y=y1+64
        o.append(f"TEXT {x0} {y0-88} Left 2 ;{s.title}")
        for grp in s.groups():
            o.append(f"TEXT {x0} {y} Left 2 !"+"\\n".join(grp)); y+=28*len(grp)+20
        return "\n".join(o)+"\n"
    def groups(s):
        g=[[],[],[]]
        for d in s.dirs: g[0 if re.match(r"\.model",d,re.I) else 2 if re.match(r"\.meas",d,re.I) else 1].append(d)
        return [x for x in (g[1],g[2],g[0]) if x]
    def qsch(s):
        nm=s.nets(); C="0x1000000 -1 -1"; F="0x1000000 0x1000000 -1 -1"; K=12.5
        q=lambda v: int(round(v*K))
        o="«schematic\n"
        for c in s.c:
            pre,ty,pins,lines,circ,arcs=SYM[c.k]; R=lambda x,y:(q(tf(c.rot,x,y)[0]),-q(tf(c.rot,x,y)[1]))
            o+=f"  «component ({q(c.x)},{-q(c.y)}) 0 0\n    «symbol {c.k}\n      «type: {ty}»\n      «description: {c.k}»\n      «shorted pins: false»\n"
            for a,b,x,y in lines: p,r=R(a,b),R(x,y); o+=f"      «line ({p[0]},{p[1]}) ({r[0]},{r[1]}) 0 0 {C}»\n"
            for x,y,rr in circ+arcs:
                p=R(x,y); r=q(rr); o+=f"      «ellipse ({p[0]-r},{p[1]+r}) ({p[0]+r},{p[1]-r}) 0 0 0 {F}»\n"
            (ax,ay,al),(bx,by,bl)=s.labels(c); 
            for (x,y,al,t) in ((ax,ay,al,c.n),(bx,by,bl,c.val)):
                o+=f"      «text ({q(x-c.x)},{-q(y-c.y)}) 1.6 {dict(left=7,right=11,center=7)[al]} 0 {C} \"{t}\"»\n"
            pl=[(n,R(x,y)) for n,x,y in pins]
            if c.k in("nmos","pmos"): pl.append(("B",pl[2][1]))
            for n,p in pl: o+=f"      «pin ({p[0]},{p[1]}) (0,0) 1 0 0 0x0 -1 \"{n}\"»\n"
            o+="    »\n  »\n"
        qn=lambda n:"GND" if n=="0" else n
        for a,b in s.wires: o+=f"  «wire ({q(a[0])},{-q(a[1])}) ({q(b[0])},{-q(b[1])}) \"{qn(nm(a))}\"»\n"
        for g in s.flags: o+=f"  «net ({q(g[0][0])},{-q(g[0][1])}) 1 {13 if g[1]=='0' else 14} 0 \"{qn(g[1])}\"»\n"
        for p in s.dots(): o+=f"  «junction ({q(p[0])},{-q(p[1])})»\n"
        x0,y0,x1,y1=s.box(); y=y1+64
        for grp in s.groups():
            for d in qspice(grp): o+=f"  «text ({q(x0)},{-q(y)}) 1.6 7 0 {C} \"ï»¿{d}\"»\n"; y+=24
            y+=12
        o+=f"  «text ({q(x0)},{-q(y0-72)}) 1.6 7 1 {C} \"{s.title}\"»\n»\n"
        return "ÿØÿÛ"+o
    def dots(s):
        cnt={}
        ends=[p for w in s.wires for p in w]+[c[p[0]] for c in s.c for p in SYM[c.k][2]]
        for p in ends: cnt[p]=cnt.get(p,0)+1
        for a,b in s.wires:
            for p in set(ends):
                if p not in(a,b) and min(a[0],b[0])<=p[0]<=max(a[0],b[0]) and min(a[1],b[1])<=p[1]<=max(a[1],b[1]): cnt[p]+=2
        return [p for p,n in cnt.items() if n>=3]
    def labels(s,c):
        horiz=c.rot in("R90","M90","R270","M270")
        if horiz and c.k in("res","ind","cap","diode"):
            ps=[c[p[0]] for p in SYM[c.k][2]]; mx=sum(p[0] for p in ps)/2; my=ps[0][1]
            return (mx,my-30,"center"),(mx,my+32,"center")
        if horiz and c.k=="voltage": m=c.pt(0,56); return (m[0],m[1]-46,"center"),(m[0],m[1]+48,"center")
        if c.k in LAB: x,y1,y2=LAB[c.k]; a,b=c.pt(x,y1),c.pt(x,y2)
        elif c.k in("nmos4","pmos4"): a,b=c.pt(92,24),c.pt(92,64)
        else: a,b=c.pt(58,36),c.pt(58,60)
        if a[1]>b[1]: a,b=(a[0],b[1]),(b[0],a[1])
        al="left" if a[0]>=c.pt(16 if c.k in("res","ind","cap","diode") else 0,0)[0] else "right"
        return (a[0],a[1]+4,al),(b[0],b[1]+4,al)
    def fig(s,fn,width=6.3,fs=9.5,marks=()):
        import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
        from matplotlib.patches import Circle,Rectangle,Arc
        plt.rcParams["font.family"]="Liberation Sans"
        x0,y0,x1,y1=s.box(); x0-=90;x1+=110;y0-=50;y1+=50
        f=plt.figure(figsize=(width,width*(y1-y0)/(x1-x0))); a=f.add_axes([0,0,1,1]); a.set_xlim(x0,x1); a.set_ylim(y1,y0); a.axis("off"); I="#191919"
        for m in marks: a.add_patch(Rectangle((m[0],m[1]),m[2]-m[0],m[3]-m[1],fc=m[4],ec="none",zorder=0)); a.text(m[0]+6,m[1]+15,m[5],fontsize=fs-.5,color="#444",va="center",zorder=5)
        L=dict(color=I,lw=1.25,solid_capstyle="round",zorder=2)
        for p,r in s.wires: a.plot([p[0],r[0]],[p[1],r[1]],**L)
        for c in s.c:
            _,_,pins,lines,circ,arcs=SYM[c.k]
            for l in lines: p,r=c.pt(l[0],l[1]),c.pt(l[2],l[3]); a.plot([p[0],r[0]],[p[1],r[1]],**L)
            for x,y,r in circ: a.add_patch(Circle(c.pt(x,y),r,fc="none",ec=I,lw=1.25,zorder=2))
            for x,y,r in arcs:
                p=c.pt(x,y); ang={"0":0,"90":90,"180":180,"270":270}[c.rot[1:]]; a.add_patch(Arc(p,2*r*1.6 if c.rot[1:] in("0","180") else 2*r,2*r if c.rot[1:] in("0","180") else 2*r*1.6,theta1={"0":-90,"90":0,"180":90,"270":180}[c.rot[1:]],theta2={"0":90,"90":180,"180":270,"270":360}[c.rot[1:]],ec=I,lw=1.25))
            u,v=s.labels(c)
            if c.nm: a.text(u[0],u[1],c.nm,fontsize=fs,ha=u[2],va="center",color=I,fontweight="bold",zorder=6)
            if c.show: a.text(v[0],v[1]-(11 if "\n" in c.show else 0),c.show,fontsize=fs-.5,ha=v[2],va="top" if "\n" in c.show else "center",color="#444",zorder=6,linespacing=1.15)
        for p in s.dots(): a.add_patch(Circle(p,4,fc=I,ec=I,zorder=3))
        for g in s.flags:
            x,y=g[0]
            if g[1]=="0":
                for i,h in enumerate((14,9,4)): a.plot([x-h,x+h],[y+i*5+4]*2,**L)
                a.plot([x,x],[y,y+4],**L)
            else:
                sd=g[2] or "right"
                if sd=="hide": continue
                a.add_patch(Circle((x,y),4.5,fc="white",ec="#1b64be",lw=1.4,zorder=4))
                dx,dy,ha=dict(right=(11,0,"left"),left=(-11,0,"right"),up=(0,-15,"center"),down=(0,16,"center"))[sd]
                a.text(x+dx,y+dy,g[1],fontsize=fs,ha=ha,va="center",color="#1b64be",fontweight="bold",zorder=6)
        f.savefig(fn,dpi=300); plt.close(f)
    def save(s,base):
        open(base+".asc","w",newline="\r\n",encoding="cp1252").write(s.asc()); open(base+".cir","w",newline="\r\n").write(s.cir()); open(base+".qsch","w",newline="\r\n",encoding="cp1252").write(s.qsch())
