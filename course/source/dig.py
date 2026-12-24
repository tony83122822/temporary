"""Shared drawing for the digital lessons (27 to 35): CMOS inverter and supply."""
from sch import Sch; from models import *
WP,WN="5.67u","2u"
sz=lambda w,l="1u":f"{float(w[:-1]):.2g}/{l[:-1]}" if w[-1]=="u" else w
def inv(s,x,y,n="",wp=WP,wn=WN,l="1u",inp=None,out=None,showp=None,shown=None,rail=True,gs="left"):
    """inverter column: P source at (x,y), output node (x,y+128), N source (x,y+256); input node (x-64,y+128)"""
    p=s.put("pmos","MP"+n,"S",(x,y),f"P1 W={wp} L={l}","M180",show=showp or sz(wp,l)); m=s.put("nmos","MN"+n,"D",(x,y+160),f"N1 W={wn} L={l}",show=shown or sz(wn,l))
    s.w(p["D"],m["D"]); g=x-64; s.w(p["G"],(g,y+16)); s.w((g,y+16),(g,y+240)); s.w((g,y+240),m["G"]); s.gnd(m["S"])
    if rail: s.net((x,y),"vdd","up")
    if inp: s.net((g,y+128),inp,gs)
    if out: s.net((x,y+128),out,"right")
    return p,m
def src(s,name,x,y,net,val,show): v=s.put("voltage",name,"+",(x,y),val,show=show); s.net((x,y),net,"up"); s.gnd(v["-"]); return v
def cap(s,name,x,y,val,show=None): c=s.put("cap",name,"A",(x,y),val,show=show or val.replace("f"," fF").replace("p"," pF")); s.gnd(c["B"]); return c
