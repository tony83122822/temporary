M="""* Teaching models: simple Level 1, loosely 180 nm flavoured. NOT a real process.
.model N1 NMOS(Level=1 Vto=0.5 Kp=170u Lambda=0.1 Gamma=0.45 Phi=0.8 Tox=4n Cgso=0.3n Cgdo=0.3n Cj=1m Cjsw=0.2n)
.model P1 PMOS(Level=1 Vto=-0.5 Kp=60u Lambda=0.1 Gamma=0.45 Phi=0.8 Tox=4n Cgso=0.3n Cgdo=0.3n Cj=1m Cjsw=0.2n)
"""
N={}
N["03_rlc"]="""V1 in 0 AC 1 PULSE(0 1 1u 1n 1n 100u 200u)
R1 in a 200
L1 a out 1m
C1 out 0 1n
.tran 10n 60u 0 10n
.ac dec 400 10k 10Meg
.meas tran vpk MAX v(out)
.meas ac peak MAX vm(out)
"""
N["06_mos_curves"]=M+"""VG g 0 1
VD d 0 1.8
M1 d g 0 0 N1 W=10u L=1u
.dc VD 0 1.8 0.01 VG 0.6 1.2 0.2
"""
N["07_cs_dc_gain"]=M+"""VDD vdd 0 1.8
VG g 0 DC 0.7 AC 1
RD vdd d 20k
M1 d g 0 0 N1 W=10u L=1u
.op
.ac dec 10 1 1k
.meas ac gain FIND vm(d) AT=10
"""
N["08_cs_freq"]=M+"""VDD vdd 0 1.8
VS s 0 DC 0.7 AC 1
RS s g 10k
RD vdd d 20k
M1 d g 0 0 N1 W=10u L=1u
CM g d 100f
CL d 0 100f
.ac dec 100 10k 10G
.meas ac a0 FIND vm(d) AT=10k
.meas ac f3db WHEN vm(d)=A3DB FALL=1
"""
N["09_follower"]=M+"""VDD vdd 0 1.8
VG g 0 DC 1.4 AC 1
M1 vdd g s 0 N1 W=20u L=1u
I1 s 0 100u
CL s 0 1p
.op
.ac dec 100 1k 100G
.meas ac gain FIND vm(s) AT=1k
"""
N["10_mirrors"]=M+"""VDD vdd 0 1.8
I1 vdd a 50u
M1 a a 0 0 N1 W=10u L=1u
M2 o1 a 0 0 N1 W=10u L=1u
I2 vdd c 50u
M5 c c b 0 N1 W=10u L=1u
M3 b b 0 0 N1 W=10u L=1u
M4 e b 0 0 N1 W=10u L=1u
M6 o2 c e 0 N1 W=10u L=1u
VO o 0 1.5
V1 o o1 0
V2 o o2 0
.dc VO 0 1.8 0.01
.meas dc i1a FIND i(V1) AT=1.3
.meas dc i1b FIND i(V1) AT=1.7
.meas dc i2a FIND i(V2) AT=1.3
.meas dc i2b FIND i(V2) AT=1.7
"""
N["12_inverter_vtc"]=M+"""VDD vdd 0 1.8
VIN in 0 0.9
MP out in vdd vdd P1 W=5.67u L=1u
MN out in 0 0 N1 W=2u L=1u
.dc VIN 0 1.8 0.001
.meas dc vm WHEN v(out)=v(in)
.meas dc vil WHEN v(out)=1.62 FALL=1
.meas dc vih WHEN v(out)=0.18 FALL=1
"""
def ring(vdd=1.8,m=M,temp=27):
    s=m+f"VDD vdd 0 {vdd}\n"
    for i in range(5):
        a=f"n{i}";b=f"n{(i+1)%5}"
        s+=f"MP{i} {b} {a} vdd vdd P1 W=5.67u L=1u\nMN{i} {b} {a} 0 0 N1 W=2u L=1u\nC{i} {b} 0 10f\n"
    return s+f""".ic v(n0)=0
.options temp={temp}
.tran 10p 200n 0 10p uic
.meas tran t1 WHEN v(n0)=0.9 RISE=5
.meas tran t2 WHEN v(n0)=0.9 RISE=15
.meas tran iavg AVG i(VDD) FROM=20n TO=60n
"""
N["13_ring_osc"]=ring()
N["18_sram_read"]=M+"""VDD vdd 0 1.8
MP1 q qb vdd vdd P1 W=1u L=1u
MN1 q qb 0 0 N1 W=4u L=1u
MP2 qb q vdd vdd P1 W=1u L=1u
MN2 qb q 0 0 N1 W=4u L=1u
MA1 bl wl q 0 N1 W=2u L=1u
MA2 blb wl qb 0 N1 W=2u L=1u
VWL wl 0 PULSE(0 1.8 5n 0.1n 0.1n 10n 100n)
CBL bl 0 200f
CBLB blb 0 200f
.ic v(q)=0 v(qb)=1.8 v(bl)=1.8 v(blb)=1.8
.tran 10p 20n 0 10p uic
.meas tran qpk MAX v(q) FROM=5n TO=15n
.meas tran blend FIND v(bl) AT=15n
.meas tran blbend FIND v(blb) AT=15n
"""
OTA="""M1 x inp t 0 N1 W=20u L=1u
M2 o1 inn t 0 N1 W=20u L=1u
M3 x x vdd vdd P1 W=20u L=1u
M4 o1 x vdd vdd P1 W=20u L=1u
M5 t bn 0 0 N1 W=10u L=1u
MB bn bn 0 0 N1 W=10u L=1u
IB vdd bn 50u
"""
N["19_ota"]=M+"VDD vdd 0 1.8\n"+OTA+"""VP inp 0 DC 1.0 AC 1
VN inn 0 1.0
CL o1 0 2p
.op
.ac dec 100 1k 1G
.meas ac a0 FIND vm(o1) AT=1k
.meas ac gbw WHEN vm(o1)=1 FALL=1
"""
N["20_loop_gain"]="""* Loop gain of a two-pole amplifier, broken at the input
VIN in 0 AC 1
E1 a 0 in 0 1000
R1 a b 100k
C1 b 0 1.592n
E2 c 0 b 0 1
R2 c out 1k
C2 out 0 CLVAL
.ac dec 200 1 100Meg
.meas ac fu WHEN vm(out)=1 FALL=1
.meas ac ph FIND vp(out) WHEN vm(out)=1 FALL=1
"""
N["21_two_stage"]=M+"VDD vdd 0 1.8\n"+OTA+"""* first-stage inputs are swapped because the second stage inverts
M6 out o1 vdd vdd P1 W=80u L=1u
M7 out bn 0 0 N1 W=20u L=1u
CC o1 z 2p
RZ z out 1.5k
CL out 0 2p
* servo sets the DC point; the loop is open for AC
LFB out inp 1G
CFB inp 0 1
VN inn 0 DC 1.0 AC 1
.op
.ac dec 100 1 10G
.meas ac a0 FIND vm(out) AT=10
.meas ac gbw WHEN vm(out)=1 FALL=1
.meas ac ph FIND vp(out) WHEN vm(out)=1 FALL=1
"""
N["22_ktc_noise"]="""V1 in 0 AC 1
R1 in out 10k
C1 out 0 1p
.noise v(out) V1 dec 50 1 100G
"""
N["25_bandgap"]="""* Ideal amplifier (E1), junctions as diodes with 1:8 area
.model DBG D(Is=1e-17 N=1 Eg=1.12 Xti=3)
E1 vref 0 a b 100000
R1 vref a 20k
R2 vref b 20k
D1 a 0 DBG
R3 b c RPTAT
VDD vdd 0 1.8
RSTART vdd a 2Meg
D2 c 0 DBG m=8
.dc temp -40 125 1
"""
N["26_ldo"]=M+"""VDD vdd 0 1.8
VREF ref 0 0.6
EA e1 0 fb ref 1000
REA e1 g 100k
CEA g 0 0.1p
MP out g vdd vdd P1 W=20m L=1u
R1 out fb 100k
R2 fb 0 100k
CO out x 1u
RE x 0 0.1
IL out 0 PULSE(1m 21m 20u 0.1u 0.1u 100u 300u)
.tran 20n 100u 0 20n
.meas tran vbefore FIND v(out) AT=19u
.meas tran vmin MIN v(out) FROM=20u TO=100u
.meas tran vafter FIND v(out) AT=99u
"""
N["29_strongarm"]=M+"""VDD vdd 0 1.8
VCK ck 0 PULSE(0 1.8 2n 50p 50p 8n 20n)
VP inp 0 {1.0+DV/2}
VN inn 0 {1.0-DV/2}
M0 t ck 0 0 N1 W=20u L=0.2u
M1 x inp t 0 N1 W=10u L=0.2u
M2 y inn t 0 N1 W=10u L=0.2u
M3 on op x 0 N1 W=10u L=0.2u
M4 op on y 0 N1 W=10u L=0.2u
M5 on op vdd vdd P1 W=10u L=0.2u
M6 op on vdd vdd P1 W=10u L=0.2u
S1 on ck vdd vdd P1 W=5u L=0.2u
S2 op ck vdd vdd P1 W=5u L=0.2u
S3 x ck vdd vdd P1 W=5u L=0.2u
S4 y ck vdd vdd P1 W=5u L=0.2u
ED dif 0 op on 1
C1 on 0 20f
C2 op 0 20f
.tran 1p 10n 0 1p
.meas tran td TRIG v(ck) VAL=0.9 RISE=1 TARG v(dif) VAL=0.9 RISE=1
""".replace("\nS","\nMS")
if __name__=="__main__":
    import re,subprocess,sys
    def run(name,txt,ctl=None):
        t=f"* {name}\n"+txt
        if not ctl: t+=".save all\n"
        if ctl: t+=".control\n"+ctl+"\n.endc\n"
        t+=".end\n"
        p=f"/tmp/w/net/{name}.cir";open(p,"w").write(t)
        r=subprocess.run(["ngspice","-b",p],capture_output=True,text=True,timeout=100)
        o=r.stdout+r.stderr
        print("##",name);print("\n".join(l for l in o.splitlines() if re.search(r"=|rror|fail",l) and not re.search(r"Doing|Temp|TEMP|Note|CPU|DRAM|size|Total|pages|Stack|kf|  af",l))[:1500])
        return o
    def two(n,k,c): run(n+"_op",N[k],"op\nprint "+c); run(n+"_ac",N[k].replace(".op\n",""))
    run("03t",N["03_rlc"].replace(".ac","*ac").replace(".meas ac","*"))
    run("03a",N["03_rlc"].replace(".tran","*").replace(".meas tran","*"))
    for r in ("1.7k","1.9k","2.1k","2.3k","2.5k"): run("25_"+r,N["25_bandgap"].replace("RPTAT",r)+".meas dc hi MAX v(vref)\n.meas dc lo MIN v(vref)\n.meas dc r FIND v(vref) AT=27\n.meas dc va FIND v(a) AT=27\n")
    two("21","21_two_stage","v(out)")
