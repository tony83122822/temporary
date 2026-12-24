"""Shared drawing for lessons 16 to 20: differential pair, mirror load, bias, second stage."""
from sch import Sch; from models import *
def ota(title,*d,load="mirror",tail="ideal",IT="48u",ib="50u",vdd="1.8",vp="1.0 AC 1",vn="1.0",stage2=False,rz="1.5k",cc="2p",cl="2p",m6="80u",m7="20u",fb=None,src=True,showp="1.0 V\n+ signal",shown="1.0 V"):
    s=Sch(title); n=lambda w:f"{w} L=1u"; sz=lambda w:w.replace("u","")+"/1"
    a=s.add("nmos4","M1",176,176,"N1 W=20u L=1u",show=""); b=s.add("nmos4","M2",464,176,"N1 W=20u L=1u","M0",show="")
    LP,LN=("inn","inp") if stage2 else ("inp","inn")
    R=16; xr=[224,416]
    if load=="mirror":
        c=s.add("pmos","M3",272,144,"P1 W=20u L=1u","R180",show="20/1"); e=s.add("pmos","M4",368,144,"P1 W=20u L=1u","M180",show="20/1")
        s.w(c["G"],e["G"]); s.w((224,160),(320,160),(320,64)); s.net((320,160),"x","right")
        for q,o in((c,a),(e,b)): s.w(q["S"],(q["S"][0],R)); s.w(q["D"],o["D"])
    else:
        for q,x,o in(("R1",224,a),("R2",416,b)): r=s.put("res",q,"B",(x,128),"32k",show="32 kΩ"); s.w(r["A"],(x,R)); s.w(r["B"],o["D"])
    s.net((416,160),"o1","left" if stage2 else "right" if not cl else "left"); s.w(a["B"],b["B"]); s.w((320,224),(320,232)); s.flags.append(((320,232),"0"))
    s.w(a["G"],(144,256)); s.net((144,256),LP,"left"); s.w(b["G"],(496,256)); s.net((496,256),LN,"right")
    s.w(a["S"],(224,288),(416,288),b["S"]); s.net((272,288),"t","up"); left=224
    if tail=="ideal": i=s.put("current","IT","+",(320,304),IT,show=IT.replace("u"," µA")); s.w((320,288),i["+"]); s.gnd(i["-"])
    else:
        m=s.add("nmos","M5",272,320,"N1 W=10u L=1u",show="10/1"); k=s.add("nmos","MB",112,320,"N1 W=10u L=1u","M0",show="10/1"); s.w((320,288),m["D"]); s.gnd(m["S"]); s.gnd(k["S"]); s.w(k["G"],m["G"]); s.w((64,304),k["D"]); s.w((64,304),(144,304),(144,400)); s.net((144,304),"bn","up")
        i=s.put("current","IB","-",(64,176),ib,show=ib.replace("u"," µA")); s.w(i["-"],(64,304)); s.w(i["+"],(64,R)); left=64
    right=416; X=640
    if stage2:
        p=s.add("pmos","M6",656,144,f"P1 W={n(m6)}","M180",show=sz(m6)); q=s.add("nmos","M7",656,320,f"N1 W={n(m7)}",show=sz(m7)); s.w((416,160),(496,160),(496,64),p["G"]); s.w(p["S"],(704,R)); s.w(p["D"],q["D"]); s.gnd(q["S"]); s.w(q["G"],(624,400)); s.net((624,400),"bn","left"); right=704
        s.w((496,160),(496,192)); C=s.put("cap","CC","B",(496,192),cc,rot="R90",show=("CC" if "{" in cc else cc.replace("p"," pF")))
        if rz: r=s.put("res","RZ","B",(576,192),rz,rot="R90",show=("RZ" if "{" in rz else rz.replace("k"," kΩ"))); s.w(C["A"],r["B"]); s.w(r["A"],(704,192)); s.net((568,192),"z","hide")
        else: s.w(C["A"],(704,192))
        if cl: L=s.put("cap","CL","A",(784,208),cl,show=cl.replace("p"," pF")); s.w((704,192),(784,192),L["A"]); s.gnd(L["B"]); s.w((784,192),(832,192))
        else: s.w((704,192),(832,192))
        s.net((832,192),"out"); X=960
    elif cl: L=s.put("cap","CL","A",(560,176),cl,show=cl.replace("p"," pF")); s.w((416,160),(560,160),L["A"]); s.gnd(L["B"])
    s.w((left,R),(right,R)); s.net((left+48 if left==64 else 320,R),"vdd","up"); s.X=X
    if src:
        for j,(nm,v,net,sh) in enumerate((("VDD",vdd,"vdd",vdd.split()[0]+" V"),("VP",vp,"inp",showp),("VN",vn,"inn",shown))):
            if v is None: continue
            v_=s.add("voltage",nm,X,32+j*144,v,show=sh); s.net(v_["+"],net,"up"); s.gnd(v_["-"])
    if fb:
        cm=fb=="cm"; fb="servo" if cm else fb
        x=X+176
        if fb=="servo":   # closes the loop at DC only
            l=s.put("ind","LFB","A",(x,48),"1G",show="1 GH"); s.net(l["A"],"out","up"); c=s.put("cap","CFB","A",(x,176),"1",show="1 F"); s.w(l["B"],c["A"]); s.net((x,160),"inn","right"); y=(x,c["B"][1]+32); s.w(c["B"],y); s.net(y,"inp","down") if cm else s.gnd(y)
        else: r=s.put("res","RF","A",(x,48),"1",show="1 Ω"); s.net(r["A"],"out","up"); s.net(r["B"],"inn","down")
    s.d(*d,N1,P1); return s
