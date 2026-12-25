from tpl import *; from sch import Sch; from models import *; import lt,numpy as np
SL="mismatch-monte-carlo"; D2=outdir(14,SL)
def mk(title,vx,W,L,*d):
    s=Sch(title); y=176
    a=s.add("nmos","M1",224,y,f"N1 W={W} L={L}","M0",show="10/1"); b=s.add("nmos","M2",384,y,f"N1 W={W} L={L}",show="10/1"); vv=s.put("voltage","VX","+",(272,256),vx,rot="R270",show="")
    s.w(a["G"],vv["+"]); s.w(vv["-"],b["G"]); s.gnd(a["S"]); s.gnd(b["S"]); s.w((176,160),(256,160),(256,256)); s.w((176,160),a["D"]); s.net((256,160),"g","up")
    v=s.add("voltage","VDD",32,64,"1.8",show="1.8 V"); i=s.put("current","I1","-",(176,112),"50u",show="50 µA"); s.w(i["-"],(176,160)); s.w(v["+"],(32,16),(176,16),i["+"]); s.gnd(v["-"])
    vo=s.add("voltage","VO",560,176,"{VOUT}" if "VOUT" in " ".join(d) else "0.734",show="0.73 V"); s.w(b["D"],(432,112),(560,112),vo["+"]); s.gnd(vo["-"]); s.net((496,112),"out","up"); s.d(*d,N1); return s
ST=(".op",".step param run 1 300 1",".meas op mean AVG -I(VO)",".meas op rms RMS -I(VO)",".meas op sigma PARAM sqrt(1.5*(rms*rms-mean*mean))",".meas op spread PARAM 100*sigma/mean")
N=["mismatch_mc_10_1","mismatch_mc_40_4","mismatch_worst_case"]
C=[mk("Mirror mismatch, 300 random runs, W/L = 10/1","{gauss(5m)}","10u","1u",*ST),mk("Mirror mismatch, 300 random runs, W/L = 40/4","{gauss(1.25m)}","40u","4u",*ST),mk("Mirror mismatch, worst cases","{DV}","10u","1u",".op",".step param DV list -15m -5m 0 5m 15m")]
for s,n in zip(C,N): s.save(f"{D2}/{n}")
C[0].fig(TMP+"/l14.png",5,fs=9)
R=lt.both(D2,N); Y=[-np.asarray(R[n]["I(VO)"])*1e6 for n in N]; sp=[R[n].m["spread"] for n in N[:2]]; print(sp,Y[2],[(y.min(),y.max()) for y in Y[:2]])
F,ax=plt.subplots(1,2,figsize=(6.7,2.5),sharey=True,sharex=True)
for x,y,c,t in zip(ax,Y,(O,B),("W/L = 10/1","W/L = 40/4, 16 times the area")): x.hist(y,bins=np.arange(42,58.6,.5),color=c); x.set_title(t,fontsize=9.5,loc="left"); x.grid(axis="y",color="#ececec"); x.set_axisbelow(True); x.tick_params(length=0); x.set_xlabel("Output current (µA)")
ax[0].set_ylabel("Runs out of 300"); p1=done(F,"l14h")
S=[P("Two transistors drawn exactly alike never come out exactly alike. This randomness, not the formulas, sets how accurate a mirror or an op amp can be. SPICE can show it by running the same circuit hundreds of times with random changes."),
P("After this lesson you can predict the spread of a mirror by hand, run a Monte Carlo simulation, and choose transistor sizes for accuracy. You need lesson 11."),
P("1. The circuit",h2),img(TMP+"/l14.png",W*.74),P("This is the simple mirror with one extra part. VX is a small voltage between the two gates that stands for the difference in threshold between M1 and M2. The output is held at 0.734 V, so the V_{DS} error of lesson 11 is zero and only the random error is left."),
P("2. How it works",h2),P("The number of dopant atoms under a gate is limited, and it varies at random from one transistor to the next. So V_{TH} varies as well. The spread follows a simple law found by measuring many chips:")]
S+=eq(r"$\sigma(\Delta V_{TH})=\dfrac{A_{VT}}{\sqrt{W\,L}}$")
S+=[P("σ (sigma) is the standard deviation. About 68% of samples lie within 1σ of the mean, and 99.7% within 3σ. A_{VT} is a constant of the process. Larger transistors average over more atoms, so they match better, but <b>halving the spread takes four times the area</b>."),
P("A threshold difference acts like a small signal on the gate, so g_{m} turns it into a current error:")]
S+=eq(r"$\dfrac{\sigma(I)}{I}=\dfrac{g_m}{I_D}\,\sigma(\Delta V_{TH})=\dfrac{2}{V_{OV}}\,\sigma(\Delta V_{TH})$")
S+=[P("So for accurate mirrors use a <b>large overdrive</b>. That is the opposite of what an amplifier transistor wants, where a small overdrive gives more g_{m}. Remember this pair of rules: amplifiers wide, mirrors long."),
P("3. Worked example",h2),P("The files use σ(ΔV_{TH}) = 5 mV for a 10 µm × 1 µm pair, a large value that makes the effect easy to see. A real 180 nm process has an A_{VT} near 5 mV·µm, which would give about 1.6 mV. At 50 µA the overdrive is 0.234 V:")]
S+=eq(r"$\dfrac{\sigma(I)}{I}=\dfrac{2}{0.234\ \mathrm{V}}\times5\ \mathrm{mV}=4.3\%$")
S+=[P("Now scale both W and L by 4. The W/L ratio, the current and the overdrive stay the same. The area is 16 times larger, so the spread should be 4 times smaller: 1.25 mV and <b>1.1%</b>."),
P("4. Simulate it",h2)]+files([(N[0],"300 random runs, small"),(N[1],"300 random runs, 16 times area"),(N[2],"Fixed differences up to 3σ")])
S+=steps(["Run `mismatch_mc_10_1.asc`. The line `.step param run 1 300 1` repeats the circuit 300 times. In each run `gauss(5m)` draws a new random number.","Plot `-I(VO)` against the run number. You see a noisy band around 50 µA.","Open the log and read `mean`, `sigma` and `spread`, which is in percent.","Run `mismatch_mc_40_4.asc` and compare `spread`.","Run `mismatch_worst_case.asc` for differences of −15, −5, 0, 5 and 15 mV."])
S+=[P("LTspice uses the same random series each time you run a file, so your numbers should be identical to those below. QSPICE and ngspice use other random numbers. In the `sigma` line, the factor 1.5 corrects for LTspice joining the 300 points with straight lines. QSPICE does not need this factor, so its file leaves it out."),
shot(p1,head=SEE,cap="<b>300 mirrors of each size.</b>")]
S+=tab([["Quantity","By hand","Simulated"],["Spread, 10/1","4.3%",f"{sp[0]:.2f}%"],["Spread, 40/4","1.1%",f"{sp[1]:.2f}%"],["Largest and smallest, 10/1","",f"{Y[0].min():.1f} to {Y[0].max():.1f} µA"],["Output for 15 mV (3σ)","−13%",f"−{(1-Y[2][4]/50)*100:.1f}%"]],(.4,.3,.3))
S+=[P("A measured spread is itself uncertain. With 300 runs, the error of sigma is about 4% of its value, so 4.2% and 4.3% agree."),
P("<b>In layout,</b> matched transistors must also have the same direction, the same surroundings and the same temperature. Designers split them into fingers and interleave them. SPICE cannot see these errors."),
P("<b>If your result is different:</b> if all runs are equal, `gauss` is not inside curly braces. It must be `{gauss(5m)}`.")]
S+=ex(["You need a spread of 0.5% with A_{VT} = 5 mV·µm and V_{OV} = 0.25 V. What gate area does each transistor need?","The same mirror runs at V_{OV} = 0.1 V. What is the spread now, for the same area?","A BJT pair has σ(ΔV_{BE}) = 0.3 mV. What is the current spread of the mirror?","Would you size a mirror for 1σ or for 3σ? What is the 3σ error of the 40/4 mirror?","Run only 20 steps instead of 300. How much can you trust the sigma you get?","A differential pair has the same threshold mismatch. How large an input offset voltage does it create?"])
S+=[P("Key points",h2),P("Random mismatch shrinks with the square root of gate area. In a mirror its effect is 2/V_{OV} times the threshold mismatch, so use large area and large overdrive. Monte Carlo runs show the spread before you build the chip.")]
A=["The threshold spread must be 0.5% × 0.25/2 = 0.625 mV. So √(WL) = 5/0.625 = 8 µm, and the area is <b>64 µm²</b>.","It is 2.5 times larger: <b>1.25%</b>. The price of low overdrive is poor matching.","0.3 mV/25.87 mV = <b>1.2%</b>. In a BJT the overdrive cannot be raised, but resistors in the emitters have the same effect.","For <b>3σ</b>, since about 1 chip in 3 lies outside 1σ. Here that is 3 × 1.06 = <b>3.2%</b>.","The error of sigma is about 1/√(2N) = 1/√40 = <b>16%</b>. It is only good enough for a rough check.","<b>The same 5 mV</b> (1σ), since the mismatch sits directly in series with the gates. This is the main source of op amp offset."]
if __name__=="__main__": build(14,SL,"Mismatch and Monte Carlo","Current mirrors. About 60 minutes.",S,A,[qs("all three schematics and their `.cir` copies ran and gave the same results. The histograms show the 300 runs of each file."),QS])
