from tpl import *; from cjs import C; import cj,json,numpy as np
SL="flip-flop"; D2=outdir(32,SL)
def latch(s,x,y):
    s.gate("NAND",x,y+16); s.gate("NAND",x,y+144); s.gate("NAND",x+192,y+32); s.gate("NAND",x+192,y+128)
    s.w((x+112,y+16),(x+128,y+16),(x+192,y+16)); s.w((x+128,y+16),(x+128,y+80)); s.w((x+128,y+80),(x-16,y+80)); s.w((x-16,y+80),(x-16,y+128)); s.w((x-16,y+128),(x,y+128)); s.w((x+112,y+144),(x+192,y+144))
    s.w((x+304,y+32),(x+304,y+64)); s.w((x+304,y+64),(x+176,y+64)); s.w((x+176,y+64),(x+176,y+112)); s.w((x+176,y+112),(x+192,y+112))
    s.w((x+304,y+128),(x+304,y+96)); s.w((x+304,y+96),(x+160,y+96)); s.w((x+160,y+96),(x+160,y+48)); s.w((x+160,y+48),(x+192,y+48)); s.w((x-32,y+32),(x,y+32)); s.w((x-32,y+32),(x-32,y+160)); s.w((x-32,y+160),(x,y+160))
def ltc(d=1,e=1):
    s=C(); s.L(64,96,d); s.w((64,96),(160,96)); s.L(64,256,e); s.w((64,256),(128,256)); latch(s,160,96); s.w((464,128),(512,128)); q=s.M(512,128); s.text(-8,100,"D"); s.text(-64,260,"enable"); s.text(576,132,"Q"); return str(s),[q]
def ff(fd=170):
    s=C(speed="60"); y=96; d=s.clock(48,y,fd,ph=1); s.w((48,y),(160,y)); k=s.clock(48,y+224,100,ph=0); s.w((48,y+224),(528,y+224)); s.w((528,y+224),(528,y+160)); s.w((48,y+224),(48,y+192)); s.inv(48,y+192,64); s.w((112,y+192),(128,y+192)); s.w((128,y+192),(128,y+160))
    latch(s,160,y); latch(s,560,y); s.w((464,y+32),(512,y+32)); m=s.M(512,y+32+0) if 0 else None; s.w((512,y+32),(512,y),(560,y)); q=s.M(912,y+32); s.w((864,y+32),(912,y+32)); mm=s.M(512,y-32); s.w((512,y),(512,y-32)); s.text(-40,y-24,"data D"); s.text(-40,y+252,"clock"); s.text(576,y-28,"master"); s.text(976,y+36,"Q")
    for i,e in enumerate((k,d,mm,q)): s.scope(e,i)
    return str(s),[k,d,mm,q]
open(D2+"/d_latch_circuitjs.txt","w").write(ltc()[0]); open(D2+"/flip_flop_circuitjs.txt","w").write(ff()[0])
if __name__!="__main__": raise SystemExit
cache=TMP+"/l32.json"
if not os.path.exists(cache): json.dump(cj.run({"lat":ltc(),"lat0":ltc(0,1),"ff":ff()},ms=9000,shots=TMP),open(cache,"w"))
J=json.load(open(cache)); print(J["lat"]["S"][-1],J["lat0"]["S"][-1]); a=np.array(J["ff"]["S"]); print(a.shape,a[0,0],a[-1,0]); t=a[:,0]; b=a[:,1:]>2.5
ed=np.where(~b[:-1,0]&b[1:,0])[0]+1; ok=sum(b[min(i+20,len(b)-1),3]==b[i-2,1] for i in ed[1:-1]); ch=np.where(b[:-1,3]!=b[1:,3])[0]+1; print("edges",len(ed),"right",ok,"Q changes",len(ch),"max distance to edge ms",max(min(abs(t[c]-t[e]) for e in ed) for c in ch[1:])*1e3)
cj.pic("lat"); cj.pic("ff",box=(8,62,1850,1200))
assert ok==len(ed)-2
F,x=fig("s",h=2.7); t0=t[ed[3]]-.004; m=(t>t0)&(t<t0+.062)
for i,(j,l,c) in enumerate(((0,"clock",GR),(1,"D",O),(2,"master",G),(3,"Q",B))): x.plot((t[m]-t0)*1e3,b[m,j]*.7+(3-i),color=c,lw=1.8); x.text(-1,3-i+.25,l,color=c,ha="right")
for e in ed:
    if t0<t[e]<t0+.062: x.axvline((t[e]-t0)*1e3,color=GR,lw=.7,ls=":")
x.set_yticks([]); x.set_xlim(0,62); x.set_xlabel("Time (ms)"); x.grid(False); x.spines["left"].set_visible(False); p1=done(F,"l32t")
S=[P("The circuits so far forget everything as soon as the input changes. A processor must remember numbers, count, and take one step after another. For that it needs a circuit that stores a bit and changes only when the clock tells it to."),
P("After this lesson you can explain a latch and a flip-flop, read their waveforms, and calculate the highest clock frequency of a digital circuit. You need lesson 28."),
P("1. The circuit",h2),img(TMP+"/cjp_lat.png",W*.6),P("<b>D latch.</b> The two NAND gates on the right hold the bit. The two on the left let new data in."),img(TMP+"/cjp_ff.png",W*.96),P("<b>D flip-flop.</b> Two latches in a row, called master and slave. They get opposite clocks because of the inverter."),
P("2. How it works",h2),P("<b>Memory from feedback.</b> The two gates on the right feed each other. When both of their outer inputs are 1, each gate confirms the state of the other, and the bit stays. This is positive feedback, the opposite of what we wanted in an op amp."),
P("<b>The latch.</b> While <i>enable</i> is 1, Q follows D. When <i>enable</i> goes to 0, Q keeps its last value. The problem: during the whole time <i>enable</i> is 1, every change at D runs straight through."),
P("<b>The flip-flop</b> solves this with two doors that are never open together. While the clock is 0, the master is open and follows D, and the slave holds Q. At the moment the clock rises, the master closes and the slave opens. So Q takes the value that D had <b>at the rising edge</b>, and nothing else."),
P("<b>Setup and hold time.</b> D must be stable a short time before the edge (setup) and after it (hold). If D changes just at the edge, the latch can hang between 0 and 1 for a while. This is called <b>metastability</b>. Signals from another clock can always do this, so designers pass them through two flip-flops in a row."),
P("3. Worked example",h2),P("Between two flip-flops there is some logic. In one clock period the signal must leave the first flip-flop, pass the logic, and arrive a setup time before the next edge:")]
S+=eq(r"$T_{clk}\geq t_{clk-Q}+t_{logic}+t_{setup}$",12)
S+=[P("Take t_{clk-Q} = 0.5 ns, the 4-bit adder of lesson 31 with about 2 ns, and a setup time of 0.3 ns. The sum is 2.8 ns, so the highest clock frequency is 1/2.8 ns = <b>357 MHz</b>."),
P("4. Simulate it",h2)]
S+=steps([f"Open the {link(cj.link(ltc()[0]),'D latch')}. If the link fails, choose File, Import From Text, and paste `d_latch_circuitjs.txt`. Click D and see Q follow. Set <i>enable</i> to L, change D again, and see Q stay.",f"Open the {link(cj.link(ff()[0]),'flip-flop')} (`flip_flop_circuitjs.txt`). The scopes at the bottom show clock, D, master and Q.","Stop the simulation just after a rising clock edge. Compare Q with D."])
S+=[shot(p1,head=SEE,cap="<b>The flip-flop at work.</b> The dotted lines are the rising clock edges. Q changes only there. The master moves whenever the clock is low."),
P(f"We compared Q with D at {ok} rising edges in a row. Q took the value of D every time, and never changed anywhere else."),
P("<b>If your result is different:</b> if Q follows D all the time, both latches have the same clock. Check that the inverter is in the line of the master."),]
S+=tab([["","Latch","Flip-flop"],["Reacts to","the level of the clock","the rising edge of the clock"],["NAND gates in our version","4","8, plus one inverter"],["Typical use","small memories","registers, counters, state machines"]],(.3,.33,.37))
S+=ex(["D changes three times while the clock is high. How often does Q change?","How would you make a flip-flop that reacts to the falling edge?","Connect the inverted output back to D. What does Q do at each clock edge? What is its frequency?","The logic between two flip-flops takes 7 ns, t_{clk-Q} is 0.5 ns and the setup time is 0.5 ns. What is the highest clock frequency?","A chip is too slow at 1 GHz. Someone adds a row of flip-flops in the middle of the logic. Why does that help, and what does it cost?","A push button is connected to a chip with a 100 MHz clock. Why does it need two flip-flops at the input?"])
S+=[P("Key points",h2),P("A latch is open while the clock is high. A flip-flop takes one sample at the clock edge. The clock period must be longer than the delay of the flip-flop, the logic and the setup time together.")]
A=["<b>Not at all</b> while the clock is high. The master is closed.","Move the inverter: connect the clock directly to the master and the <b>inverted clock to the slave</b>.","It changes at every rising edge, so Q has <b>half the clock frequency</b>. The counter in the next lesson uses this.","0.5 + 7 + 0.5 = 8 ns, so <b>125 MHz</b>.","Each half of the logic needs only half the time, so the clock can be nearly twice as fast. This is called <b>pipelining</b>. The result comes one clock cycle later, and the flip-flops need area and power.","The button can change <b>at any moment</b>, also just at the clock edge. The first flip-flop may become metastable. It then has a full clock period to settle before the second one reads it."]
if __name__=="__main__": build(32,SL,"Latch and flip-flop","Digital circuits. About 45 minutes.",S,A,[f"<b>circuitjs1:</b> both circuits were opened on falstad.com. The latch was checked with D = 0 and D = 1. The flip-flop was compared with D at {ok} clock edges. The clicks in section 4 were not tried."])
