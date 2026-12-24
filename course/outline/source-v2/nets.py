import sys;sys.path.insert(0,'/tmp/w')
import gen
M=gen.M
B="""* Teaching models: small integrated bipolar transistors. NOT a real process.
.model QN NPN(Is=1e-16 Bf=150 Vaf=80 Tf=0.3n Cje=0.5p Cjc=0.3p)
.model QP PNP(Is=1e-16 Bf=50 Vaf=50 Tf=5n Cje=0.5p Cjc=0.5p)
"""
N={}
N["bjt_curves"]=(B+"""VCE c 0 2.5
VBE b 0 0.65
Q1 c b 0 QN
.dc VBE 0.55 0.75 0.0005
""",{"ic1":"FIND i(VCE) AT=0.65","ic2":"FIND i(VCE) AT=0.71","ib":"FIND i(VBE) AT=0.65","g1":"FIND i(VCE) AT=0.6505","g2":"FIND i(VCE) AT=0.6495"})
N["bjt_output"]=(B+"""VCE c 0 2.5
IB 0 b 1u
Q1 c b 0 QN
.dc VCE 0 5 0.01
""",{"i1":"FIND i(VCE) AT=1","i4":"FIND i(VCE) AT=4"})
def ce(re): return (B+f"""VCC vcc 0 5
VB b 0 DC VBIAS AC 1
RC vcc c 5k
Q1 c b e QN
RE e 0 {re}
.ac dec 10 1 1k
""")
N["ce_plain"]=(ce("0.001").replace("VBIAS","0.7551"),{"g":"FIND V(c) AT=10"})
N["ce_degen"]=(ce("500").replace("VBIAS","1.0067"),{"g":"FIND V(c) AT=10"})
N["emitter_follower"]=(B+"""VCC vcc 0 5
VS s 0 DC 2.5 AC 1
RS s b 10k
Q1 vcc b e QN
I1 e 0 0.5m
RL e 0 10k
.ac dec 10 1 1k
""",{"g":"FIND V(e) AT=10"})
def casc(c): 
    if c: return M+"""VDD vdd 0 1.8
VG g 0 DC 0.7 AC 1
I1 vdd out 37.45u
LB out mid 1G
VM mid 0 1.2
VB gb 0 1.1
M1 x g 0 0 N1 W=10u L=1u
M2 out gb x 0 N1 W=10u L=1u
.ac dec 10 1 1k
"""
N["cascode_amp"]=(casc(1),{"g":"FIND V(out) AT=10"})
N["cs_isource"]=(M+"""VDD vdd 0 1.8
VG g 0 DC 0.7 AC 1
I1 vdd out 38.08u
LB out mid 1G
VM mid 0 1.2
M1 out g 0 0 N1 W=10u L=1u
.ac dec 10 1 1k
""",{"g":"FIND V(out) AT=10"})
# BJT mirrors
N["bjt_mirrors"]=(B+"""VCC vcc 0 5
* simple
I1 vcc a 100u
Q1 a a 0 QN
Q2 o1 a 0 QN
* with beta helper
I2 vcc c 100u
Q3 c d 0 QN
Q4 o2 d 0 QN
Q5 vcc c d QN
* Wilson
I3 vcc f 100u
Q6 f g 0 QN
Q7 g g 0 QN
Q8 o3 f g QN
* Widlar, 100 uA in, about 10 uA out
I4 vcc h 100u
Q9 h h 0 QN
Q10 o4 h k QN
RW k 0 6k
VO o 0 2.5
V1 o o1 0
V2 o o2 0
V3 o o3 0
V4 o o4 0
.dc VO 0.2 5 0.01
""",{f"{n}{t}":f"FIND i(V{n[1]}) AT={v}" for n in("i1","i2","i3","i4") for t,v in(("a",1.5),("b",4.5))})
# low-voltage cascode mirror: output compliance
N["wide_swing_mirror"]=(M+"""VDD vdd 0 1.8
I1 vdd a 50u
M1 a2 a 0 0 N1 W=10u L=1u
M3 a bc a2 0 N1 W=10u L=1u
M2 b2 a 0 0 N1 W=10u L=1u
M4 o1 bc b2 0 N1 W=10u L=1u
I3 vdd bc 50u
MB bc bc 0 0 N1 W=2u L=1u
* ordinary cascode for comparison
I2 vdd c 50u
M5 c c d 0 N1 W=10u L=1u
M6 d d 0 0 N1 W=10u L=1u
M7 e d 0 0 N1 W=10u L=1u
M8 o2 c e 0 N1 W=10u L=1u
VO o 0 1
V1 o o1 0
V2 o o2 0
.dc VO 0 1.8 0.001
""",{"i1":"FIND i(V1) AT=1.5","i2":"FIND i(V2) AT=1.5","i1b":"FIND i(V1) AT=1.7","v1":"WHEN i(V1)=49.64u RISE=1","v2":"WHEN i(V2)=49.495u RISE=1"})
N["diff_pair"]=(M+B+"""* the same 100 uA tail current in both pairs
VDD vdd 0 5
VD inp 0 0
VCM cm 0 2.5
E1 p cm inp 0 0.5
E2 n cm inp 0 -0.5
VA1 vdd a1 0
VA2 vdd a2 0
Q1 a1 p e QN
Q2 a2 n e QN
IE e 0 100u
VB1 vdd b1 0
VB2 vdd b2 0
M1 b1 p s 0 N1 W=20u L=1u
M2 b2 n s 0 N1 W=20u L=1u
IS s 0 100u
.dc VD -0.5 0.5 0.0005
""",{"qa":"FIND i(VA1) AT=0.0005","qb":"FIND i(VA1) AT=-0.0005","ma":"FIND i(VB1) AT=0.0005","mb":"FIND i(VB1) AT=-0.0005","vb":"WHEN i(VA1)=90u","vm":"WHEN i(VB1)=90u"})
N["active_load"]=(M+"""VDD vdd 0 1.8
VP inp 0 DC 1.0 AC 0.5
VN inn 0 DC 1.0 AC -0.5
* resistor-loaded pair, one output used
R1 vdd r1 32k
R2 vdd r2 32k
MR1 r1 inn tr 0 N1 W=20u L=1u
MR2 r2 inp tr 0 N1 W=20u L=1u
IR tr 0 48u
* the same pair with a current mirror as its load
MM1 x inp t 0 N1 W=20u L=1u
MM2 o1 inn t 0 N1 W=20u L=1u
MM3 x x vdd vdd P1 W=20u L=1u
MM4 o1 x vdd vdd P1 W=20u L=1u
IM t 0 48u
.ac dec 10 1 1k
""",{"gr":"FIND V(r1) AT=10","gm":"FIND V(o1) AT=10"})
# class AB vs class B output
def out(ab):
    core="""VCC vcc 0 5
VEE vee 0 -5
VIN in 0 SIN(0 1 1k)
Q1 vcc b1 out QN 20
Q2 vee b2 out QP 20
RL out 0 1k
"""
    b="""I1 vcc b1 0.5m
I2 b2 vee 0.5m
QD1 b1 b1 in QN 4
QD2 b2 b2 in QP 4
""" if ab else "RB1 in b1 1\nRB2 in b2 1\n"
    return B+core+b+".tran 0.2u 3m 0 0.2u\n.four 1k V(out)\n"
N["output_class_b"]=(out(0),{"pk":"MAX V(out)"})
N["output_class_ab"]=(out(1),{"pk":"MAX V(out)"})
# 741-style op amp
def opamp(inn,extra): return B+"""VCC vcc 0 15
VEE vee 0 -15
* 1. input pair, PNP, with NPN mirror load
IT vcc t 20u
Q1 m1 inn t QP
Q2 a1 inp t QP
Q3 m1 m1 vee QN
Q4 a1 m1 vee QN
* 2. voltage gain stage: follower then common emitter, with Miller capacitor
Q5 vcc a1 f QN
R5 f vee 50k
Q6 b2 f vee QN 2
CC b2 a1 30p
* 3. class AB output
I6 vcc b1 0.5m
QD1 b1 b1 bm QN 4
QD2 b2 b2 bm QP 4
Q7 vcc b1 out QN 20
Q8 vee b2 out QP 20
"""+extra
N["bjt_opamp_ac"]=(opamp(0,"""LFB out inn 1G
CFB inn 0 1
VP inp 0 DC 0 AC 1
RL out 0 10k
.ac dec 50 0.1 100Meg
"""),{"a0":"FIND mag(V(out)) AT=1","fu":"WHEN mag(V(out))=1 FALL=1","ph":"FIND ph(V(out)) WHEN mag(V(out))=1 FALL=1"})
N["bjt_opamp_slew"]=(opamp(0,"""RF out inn 1
VP inp 0 PULSE(-5 5 5u 10n 10n 60u 200u)
RL out 0 10k
CL out 0 20p
.tran 10n 60u 0 10n
"""),{"t1":"WHEN V(out)=-3 RISE=1","t2":"WHEN V(out)=3 RISE=1"})
# CMOS two-stage opamp closed loop slew + offset
two=M+"VDD vdd 0 1.8\n"+gen.OTA.replace("50u","50u")+"""M6 out o1 vdd vdd P1 W=80u L=1u
M7 out bn 0 0 N1 W=20u L=1u
CC o1 z 2p
RZ z out 1.5k
CL out 0 2p
"""
N["cmos_opamp_slew"]=(two+"""RF out inp 1
VN inn 0 PULSE(0.8 1.2 50n 0.1n 0.1n 200n 1u)
.tran 0.05n 200n 0 0.05n
""",{"t1":"WHEN V(out)=0.9 RISE=1","t2":"WHEN V(out)=1.1 RISE=1","mx":"MAX V(out)"})
N["cmos_opamp_cmrr"]=(two+"""LFB out inp 1G
CFB inp cmn 1
VCM cmn 0 DC 0 AC 1
VN inn 0 DC 1.0 AC 1
.ac dec 20 1 1G
""",{"acm":"FIND V(out) AT=10"})
N["cmos_opamp_psrr"]=(two.replace("VDD vdd 0 1.8","VDD vdd 0 DC 1.8 AC 1")+"""LFB out inp 1G
CFB inp 0 1
VN inn 0 DC 1.0
.ac dec 20 1 1G
""",{"add":"FIND V(out) AT=10"})
# telescopic-free: folded cascode OTA, PMOS input
N["folded_cascode"]=(M+"""VDD vdd 0 1.8
* PMOS input pair, 50 uA tail
ITP vdd t 50u
M1 f1 inp t vdd P1 W=60u L=1u
M2 f2 inn t vdd P1 W=60u L=1u
* bottom current sources, 50 uA each
IB1 vdd bn 50u
MB1 bn bn 0 0 N1 W=20u L=1u
M3 f1 bn 0 0 N1 W=20u L=1u
M4 f2 bn 0 0 N1 W=20u L=1u
* NMOS cascodes
VC1 bc 0 1.0
M5 x bc f1 0 N1 W=20u L=1u
M6 out bc f2 0 N1 W=20u L=1u
* PMOS cascode mirror, wide swing
VC2 bp 0 0.75
M7 y1 x vdd vdd P1 W=60u L=1u
M8 y2 x vdd vdd P1 W=60u L=1u
M9 x bp y1 vdd P1 W=60u L=1u
M10 out bp y2 vdd P1 W=60u L=1u
CL out 0 2p
LFB out inn 1G
CFB inn 0 1
VP inp 0 DC 0.7 AC 1
.ac dec 50 1 1G
""",{"a0":"FIND mag(V(out)) AT=10","fu":"WHEN mag(V(out))=1 FALL=1","ph":"FIND ph(V(out)) WHEN mag(V(out))=1 FALL=1"})
