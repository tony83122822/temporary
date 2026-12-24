import sys,re,os,subprocess,shutil
sys.path.insert(0,'/tmp/w')
import gen; from gen import N as O, M, ring
from nets import N as A
def strip(t): return "\n".join(l for l in t.split("\n") if not re.match(r"\.(meas|op$|options)",l))
o={k[3:]:strip(v) for k,v in O.items()}
MAG="mag(V({}))".format
slow=M.replace("Vto=0.5","Vto=0.55").replace("Vto=-0.5","Vto=-0.55").replace("170u","150u").replace("60u","53u")
fast=M.replace("Vto=0.5","Vto=0.45").replace("Vto=-0.5","Vto=-0.45").replace("170u","190u").replace("60u","67u")
ro=lambda v,m,t:strip(ring(v,m)).replace(".ic",f".temp {t}\n.ic")
half={1.8:"0.9",1.62:"0.81",1.98:"0.99"}
def rm(v): return {"t1":f"WHEN V(n0)={half[v]} RISE=5","t2":f"WHEN V(n0)={half[v]} RISE=15","iavg":"AVG i(VDD) FROM=20n TO=60n"}
a0=lambda n:{"a0":f"FIND mag(V({n})) AT=10","fu":f"WHEN mag(V({n}))=1 FALL=1","ph":f"FIND ph(V({n})) WHEN mag(V({n}))=1 FALL=1"}
bw={"a0":"FIND mag(V(d)) AT=10k","f3db":"WHEN mag(V(d))=4.974 FALL=1"}
F={ # file: (text, measures)
"02_rlc_step":(o["rlc"].split(".ac")[0],{"vpk":"MAX V(out)"}),
"02_rlc_ac":(re.sub(r"\.tran.*\n","",o["rlc"]),{"peak":"MAX mag(V(out))"}),
"04_mos_curves":(o["mos_curves"].replace(" VG 0.6 1.2 0.2",""),{"id":"FIND i(VD) AT=1.8","i1":"FIND i(VD) AT=1.7"}),
"05_bjt_curves":A["bjt_curves"],"05_bjt_early":A["bjt_output"],
"06_common_source":(o["cs_dc_gain"],{"gain":"FIND mag(V(d)) AT=10"}),
"07_common_emitter":A["ce_plain"],"07_emitter_degeneration":A["ce_degen"],
"08_miller":(o["cs_freq"],bw),"08_no_miller":(o["cs_freq"].replace("CM g d","CM g 0"),bw),
"09_source_follower":(o["follower"],{"gain":"FIND mag(V(s)) AT=1k"}),"09_emitter_follower":A["emitter_follower"],
"10_single_transistor":A["cs_isource"],"10_cascode":A["cascode_amp"],
"11_mos_mirrors":(o["mirrors"],{"i1a":"FIND i(V1) AT=1.3","i1b":"FIND i(V1) AT=1.7","i2a":"FIND i(V2) AT=1.3","i2b":"FIND i(V2) AT=1.7"}),
"12_bjt_mirrors":A["bjt_mirrors"],"13_wide_swing_mirror":A["wide_swing_mirror"],
"15_diff_pairs":A["diff_pair"],"16_mirror_load":A["active_load"],
"17_ota":(o["ota"],{"a0":"FIND mag(V(o1)) AT=1k","gbw":"WHEN mag(V(o1))=1 FALL=1"}),
"18_loop_gain":(o["loop_gain"].replace("CLVAL","159.2p"),{k:v for k,v in a0("out").items() if k!="a0"}),
"19_cmos_op_amp":(o["two_stage"].replace("* first-stage inputs are swapped because the second stage inverts\n",""),a0("out")),
"20_slew":A["cmos_opamp_slew"],"20_cmrr":A["cmos_opamp_cmrr"],"20_psrr":A["cmos_opamp_psrr"],
"21_class_b":A["output_class_b"],"21_class_ab":A["output_class_ab"],
"22_bjt_op_amp_ac":A["bjt_opamp_ac"],"22_bjt_op_amp_slew":A["bjt_opamp_slew"],
"23_folded_cascode":A["folded_cascode"],
"24_noise":(o["ktc_noise"],{}),
"25_bandgap":(o["bandgap"].replace("RPTAT","2.5k"),{"hi":"MAX V(vref)","lo":"MIN V(vref)","r":"FIND V(vref) AT=27"}),
"26_ldo":(o["ldo"],{"vbefore":"FIND V(out) AT=19u","vmin":"MIN V(out) FROM=20u TO=100u","vafter":"FIND V(out) AT=99u"}),
"27_inverter":(o["inverter_vtc"],{"vm":"WHEN V(out)=V(in)"}),
"29_ring_oscillator":(ro(1.8,M,27),rm(1.8)),"30_corner_slow":(ro(1.62,slow,125),rm(1.62)),"30_corner_fast":(ro(1.98,fast,-40),rm(1.98)),
"35_sram_read":(o["sram_read"],{"qpk":"MAX V(q) FROM=5n TO=15n"}),
"38_comparator":(".param DV=1m\n"+o["strongarm"],{"td":"TRIG V(ck) VAL=0.9 RISE=1 TARG V(dif) VAL=0.9 RISE=1"}),
}
MC=M+"""* Each run draws a new random threshold difference (sigma 5 mV)
V1 vdd 0 1.8
I1 vdd a 50u
M1 a a 0 0 N1 W=10u L=1u
VX g a {gauss(5m)}
M2 o g 0 0 N1 W=10u L=1u
VO vdd2 o 0
V2 vdd2 0 0.743
.op
.step param run 1 300 1
.meas op mean AVG i(VO)
.meas op rms RMS i(VO)
* 1.5 corrects for LTspice joining the 300 points with straight lines
.meas op sigma PARAM sqrt(1.5*(rms*rms-mean*mean))
.meas op spread PARAM 100*sigma/mean
"""
for k in ("19_cmos_op_amp","20_cmrr","20_psrr","20_slew"):
  t,m=F[k]; F[k]=(t.replace("CC o1 z",".nodeset V(o1)=1.1 V(out)=1.0 V(t)=0.31 V(x)=1.1\nCC o1 z"),m)
t,m=F["23_folded_cascode"]; F["23_folded_cascode"]=(t.replace("CL out",".nodeset V(out)=0.7 V(inn)=0.7 V(f1)=0.31 V(f2)=0.31 V(x)=1.19 V(y1)=1.44 V(y2)=1.44 V(t)=1.4\nCL out"),m)
for k in ("29_ring_oscillator","30_corner_slow","30_corner_fast"): F[k]=(F[k][0].replace("0 10p uic","0 20p uic"),F[k][1])
t,m=F["35_sram_read"]; F["35_sram_read"]=(t.replace(" uic",""),m)
for k,v in (("29_ring_oscillator",1.8),("30_corner_slow",1.62),("30_corner_fast",1.98)):
  t,m=F[k]; F[k]=(re.sub(r"\.ic.*",f".ic V(n0)=0 V(n1)={v} V(n2)=0 V(n3)={v} V(n4)=0",t),{**m,"hi":"MAX V(n0) FROM=20n TO=200n","lo":"MIN V(n0) FROM=20n TO=200n"})
def kind(t): return re.search(r"^\.(ac|dc|tran|noise)",t,re.M)[1]
def area(t): return re.sub(r"^(Q\w+ .*Q[NP]) (\d+)$",r"\1 area=\2",t,flags=re.M)
def lt(k):
  t,ms=F[k]; kd=kind(t); return f"* Lesson {k[:2]}: {k[3:].replace('_',' ')}\n"+area(t)+"".join(f".meas {kd} {n} {e}\n" for n,e in ms.items())+(".meas noise total INTEG V(onoise)\n" if kd=="noise" else "")+".end\n"
def ng(k):
  t,ms=F[k]; kd=kind(t); s=f"* Lesson {k[:2]} for ngspice: {k[3:].replace('_',' ')}\n"+area(t).replace(".four","*.four")
  if kd=="noise": return s+".control\nrun\nprint onoise_total\n.endc\n.end\n"
  s=re.sub(r"^\.temp (.*)$",r".options temp=\1",s,flags=re.M)
  for n,e in ms.items():
    e=re.sub(r"mag\(V\((\w+)\)\)",r"vm(\1)",e);e=re.sub(r"ph\(V\((\w+)\)\)",r"vp(\1)",e)
    if kd=="ac": e=re.sub(r"\bV\((\w+)\)",r"vm(\1)",e)
    s+=f".meas {kd} {n} {e}\n"
  return s+".save all\n.end\n"
Z="/tmp/w/v2/zip";W=os.path.expanduser("~/.wine/drive_c/lt")
if __name__=="__main__":
  for d in ("windows","wsl"): os.makedirs(f"{Z}/{d}",exist_ok=True)
  for k in F:
    open(f"{Z}/windows/{k}.cir","w",newline="\r\n").write(lt(k)); open(f"{Z}/wsl/{k}.cir","w").write(ng(k))
  open(f"{Z}/windows/14_mismatch.cir","w",newline="\r\n").write("* Lesson 14: mismatch\n"+MC+".end\n")
  for f in os.listdir(f"{Z}/windows"):
    if f.endswith(".cir"): shutil.copy(f"{Z}/windows/{f}",W)
