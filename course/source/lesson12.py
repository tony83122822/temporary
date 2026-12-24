from tpl import *; from sch import Sch; from models import *; import lt,numpy as np
SL="bjt-mirrors"; D2=outdir(12,SL)
def mk(kind,title,*d):
    s=Sch(title); y=224; X={"helper":384,"wilson":336}.get(kind,336); h=(256+X)//2//16*16
    a=s.add("npn","Q1",256,y,"QN","M0",show=""); b=s.add("npn","Q2",X,y,"QN",show=""); s.w(a["B"],b["B"]); s.gnd(a["E"]); o=(X+64,y); it=(192,y-112)
    v=s.add("voltage","VCC",48,64,"5",show="5 V"); i=s.put("current","I1","-",(192,96),"100u",show="100 µA"); s.w(i["-"],a["C"]); s.w(v["+"],(48,0),(192,0),i["+"]); s.gnd(v["-"])
    if kind in("simple","widlar"): s.w((192,208),(h,208),(h,y+48))
    if kind=="helper": c=s.add("npn","Q3",h-64,112,"QN",show=""); s.w((192,160),c["B"]); s.w(c["C"],(h,0),(192,0)); s.w(c["E"],(h,y+48))
    if kind=="wilson": s.w((X+64,208),(h,208),(h,y+48)); s.w((X+64,208),b["C"]); c=s.add("npn","Q3",X,80,"QN",show=""); s.w((192,128),c["B"]); s.w(c["E"],(X+64,208)); o=c["C"]; s.net((X+64,208),"g","right")
    if kind=="widlar": r=s.put("res","RE","A",(X+64,336),"6k",show="6 kΩ"); s.w(b["E"],r["A"]); s.gnd(r["B"])
    else: s.gnd(b["E"])
    vo=s.add("voltage","VO",X+176,160,"2.5",show="output\nvoltage"); s.w(o,(X+64,64),(X+176,64),vo["+"]); s.gnd(vo["-"]); s.net((X+120-(X+120)%16,64),"out","up"); s.d(*d,QN); return s
K=["simple","helper","wilson","widlar"]; T4=["Simple","With helper","Wilson","Widlar"]; N=["bjt_"+k+"_mirror" for k in K]
DC=(".dc VO 0.05 5 0.01",".meas dc ia FIND -I(VO) AT=1.5",".meas dc ib FIND -I(VO) AT=4.5")
C=[mk(k,f"BJT mirror: {t}",*DC) for k,t in zip(K,T4)]
for s,n,k in zip(C,N,K): s.save(f"{D2}/{n}"); s.fig(f"{TMP}/l12{k}.png",3.8,fs=8.5)
R=lt.both(D2,N); M=[R[n].m for n in N]; I=[(q["ia"]*1e6,q["ib"]*1e6) for q in M]; ro=[3/(q["ib"]-q["ia"]) for q in M]; print(I,ro)
F,ax=plt.subplots(1,2,figsize=(6.7,2.8),gridspec_kw=dict(width_ratios=[1.7,1]))
for n,c,t,k in zip(N,(O,G,B,V),T4,range(4)):
    r=R[n]; y=-r["I(VO)"]*1e6; print(t,"97% at",r.x[np.where(y>.97*np.interp(2.5,r.x,y))[0][0]]); (ax[1] if k==3 else ax[0]).plot(r.x,y,color=c,lw=2)
ax[0].set_ylim(92,106); ax[0].text(2.9,103.0,"with helper",color=G,ha="right"); ax[0].text(3.6,100.3,"simple",color=O); ax[0].text(3.2,97.7,"Wilson",color=B); ax[1].set_ylim(9.2,10.6); ax[1].text(2,10.1,"Widlar",color=V)
for x in ax: x.grid(color="#ececec"); x.tick_params(length=0); x.set_xlim(0,5); x.set_xlabel("Output voltage (V)")
ax[0].set_ylabel("Output current (µA)"); p1=done(F,"l12p")
from concurrent.futures import ThreadPoolExecutor as TP
at=lambda r,v:float(np.interp(v,r.x,-r["I(VO)"]*1e6))
with TP(4) as p:
    J=[p.submit(lt.alt,f"{D2}/{N[0]}.cir",("Bf=150","Bf=20"),name="f1"),p.submit(lt.alt,f"{D2}/{N[1]}.cir",("Bf=150","Bf=20"),name="f2"),p.submit(lt.alt,f"{D2}/{N[3]}.cir",("@RE","RE * 30.2k"),name="f3"),p.submit(lt.alt,f"{D2}/{N[3]}.cir",("@I1","I1 * 200u"),name="f4")]
    print("EX",[(at(j.result(),.75),at(j.result(),1.5)) for j in J])
S=[P("Older and high-precision op amps are full of BJT mirrors. The BJT brings one new problem, base current, and four classic circuits answer it in different ways. You will meet two of them inside the 741-style op amp in lesson 22."),
P("After this lesson you can recognise the four mirrors, predict their errors, and choose one. You need lessons 5 and 11."),
P("1. The circuits",h2),Table([[img(f"{TMP}/l12simple.png",W*.49),img(f"{TMP}/l12helper.png",W*.49)],[P("<b>Simple mirror</b>",cell),P("<b>Mirror with beta helper</b> (Q3)",cell)],[img(f"{TMP}/l12wilson.png",W*.49),img(f"{TMP}/l12widlar.png",W*.49)],[P("<b>Wilson mirror</b>",cell),P("<b>Widlar source</b>, makes a small current",cell)]],colWidths=[W*.5]*2,style=[("VALIGN",(0,0),(-1,-1),"BOTTOM"),("LEFTPADDING",(0,0),(-1,-1),0),("RIGHTPADDING",(0,0),(-1,-1),0),("LEFTPADDING",(0,1),(-1,1),40),("LEFTPADDING",(0,3),(-1,3),40),("BOTTOMPADDING",(0,1),(-1,1),8)]),
P("2. How it works",h2),P("<b>Simple.</b> Equal V_{BE} gives equal collector current, as with MOSFETs. But both bases take their current from I1. So Q1 gets less than I1, and the copy is too small:")]
S+=eq(r"$\dfrac{I_{out}}{I_1}=\dfrac{1}{1+2/\beta}\approx 1-\dfrac{2}{\beta}$")
S+=[P("<b>With helper.</b> Q3 supplies the two base currents from V_{CC}. Only its own base current, β times smaller, comes from I1. The error drops from 2/β to about 2/β^{2}. The output resistance is still only r_{o}."),
P("<b>Wilson.</b> Q3 carries the output current and Q2 measures it. If the output rises, Q2 and Q1 carry more. Q1 then pulls down the base of Q3, which lowers the output again. This feedback cancels the base currents and also raises the output resistance to about βr_{o}/2."),
P("<b>Widlar.</b> R_{E} takes part of the base voltage away from Q2. Because the BJT is exponential, a drop of only 60 mV cuts the current ten times. Chips use it to get microamperes without megohm resistors:")]
S+=eq(r"$V_T\,\ln\dfrac{I_1}{I_{out}}=I_{out}R_E\qquad\qquad R_{out}\approx r_o\left[1+g_m(R_E\,\|\,r_\pi)\right]$")
S+=[P("3. Worked example",h2),P("Take I1 = 100 µA, β = 150 and V_{A} = 80 V."),
P("<b>Simple:</b> the base currents cost 1.3%, giving 98.7 µA at equal V_{CE}. The Early effect adds (1.5 − 0.72)/80 = 1.0% at 1.5 V. Together that makes 99.7 µA. R_{out} = r_{o} = about 81 V/100 µA = 0.81 MΩ."),
P("<b>Wilson:</b> R_{out} = 150 × 0.81 MΩ/2 = 61 MΩ. The output needs V_{BE} + 0.1 to 0.2 V, about 0.9 V."),
P("<b>Widlar for 10 µA:</b> R_{E} = 25.87 mV × ln(10)/10 µA = 5.96 kΩ, so use 6 kΩ. A plain resistor from 5 V would need 430 kΩ. With g_{m} = 0.387 mS, R_{out} is about 8.1 MΩ × 3.3 = 27 MΩ."),
P("4. Simulate it",h2)]+files([(N[0],"Simple"),(N[1],"With beta helper"),(N[2],"Wilson"),(N[3],"Widlar, 10 µA")])
S+=steps(["Run each file and plot `-I(VO)`. Zoom in vertically to see the slopes.","The log gives the output current at 1.5 V (`ia`) and at 4.5 V (`ib`). R_{out} is 3 V divided by their difference.","Move VO down and find where each mirror gives up."])
f1=lambda q:f"{q[0]:.1f} / {q[1]:.1f} µA"
S+=[shot(p1,head=SEE,cap="<b>Output current.</b> The vertical axes do not start at zero.")]
S+=tab([["Mirror","Output at 1.5 V / 4.5 V","R_{out} by hand","R_{out} simulated","Works above"],["Simple",f1(I[0]),"0.81 MΩ",f"{ro[0]/1e6:.2f} MΩ","0.2 V"],["Helper",f1(I[1]),"0.81 MΩ",f"{ro[1]/1e6:.2f} MΩ","0.2 V"],["Wilson",f1(I[2]),"61 MΩ",f"{ro[2]/1e6:.0f} MΩ","0.85 V"],["Widlar",f"{I[3][0]:.2f} / {I[3][1]:.2f} µA","27 MΩ",f"{ro[3]/1e6:.0f} MΩ","0.2 V"]],(.15,.27,.2,.22,.16))
S+=[P("The Wilson mirror is flat but 0.9% low. Its Q1 has V_{CE} = 1.45 V while Q2 has 0.73 V, and the Early effect turns the 0.72 V difference into 0.9%. A fourth transistor in the collector of Q1 makes them equal and removes the offset."),
P("<b>If your result is different:</b> the Widlar output equals 100 µA when R_{E} is shorted, and is hundreds of times too small when `6k` was typed as `6Meg`.")]
S+=ex(["A PNP has β = 20. What is the base-current error of a simple mirror and of one with a helper?","Design a Widlar source for 3 µA from 100 µA.","Double I1 of the 10 µA Widlar source to 200 µA. By how much does the output rise? Why is that useful?","Which mirror would you choose for a 100 µA load on an op amp gain stage with a ±15 V supply? Which with a 1.8 V supply?","A simple mirror feeds five outputs from one Q1. What is the base-current error now?","MOSFET mirrors have no base-current error. Give one reason to still use BJTs."])
S+=[P("Key points",h2),P("The simple BJT mirror loses 2/β. A helper removes that loss. A Wilson mirror also raises the output resistance to βr_{o}/2 but needs about 0.9 V. A Widlar source makes small currents with small resistors.")]

A=["Simple: 1/(1 + 2/20) = 0.91, so <b>9% low</b>. With helper: about 2/(20 × 21) = <b>0.5% low</b>. LTspice confirms both. PNP mirrors need the helper most.","25.87 mV × ln(33.3)/3 µA = <b>30.2 kΩ</b>.","It rises only to <b>12.0 µA</b>, or 21%. The logarithm squeezes changes, so the small current barely follows supply changes.","At ±15 V a <b>Wilson</b> (or cascode), for its high output resistance. At 1.8 V, 0.9 V is too much, so a <b>simple mirror with helper</b>. The helper needs 1.5 V on the input side, which just fits.","Six bases now load I1, so the error is 6/β = <b>4%</b>. With a helper it is negligible again.","Any one of these: V_{BE} matches better than V_{TH}, g_{m} and gain are higher for the same current, and the exponential law makes Widlar sources and bandgap references possible."]
if __name__=="__main__": build(12,SL,"BJT mirrors: simple, helper, Wilson, Widlar","Current mirrors. About 60 minutes.",S,A,[qs("all four schematics and their `.cir` copies ran and gave the same results. The answers to exercises 1 to 3 were checked with extra runs."),QS])
