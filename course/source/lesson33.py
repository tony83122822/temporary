from tpl import *; from cjs import C; import cj,json,numpy as np
SL="counter"; D2=outdir(33,SL)
def rip(f=200):
    s=C(speed="60"); y=160; k=s.clock(48,y+32,f); s.w((48,y+32),(128,y+32)); q=[]
    for i in range(4):
        x=128+i*192; s.add(f"155 {x} {y} {x+32} {y} 0 0"); s.w((x+96,y+64),(x+96,y+112)); s.w((x+96,y+112),(x-32,y+112)); s.w((x-32,y+112),(x-32,y)); s.w((x-32,y),(x,y)); s.w((x+96,y),(x+96,y-64)); q.append(s.M(x+96,y-64)); s.text(x+100,y-84,f"Q{i}")
        if i<3: s.w((x+96,y+64),(x+128,y+64)); s.w((x+128,y+64),(x+128,y+32)); s.w((x+128,y+32),(x+192,y+32))
    s.text(0,y+66,"clock"); s.scope(k,0)
    for i,e in enumerate(q): s.scope(e,i+1)
    return str(s),[k]+q
def dec(f=200):
    s=C(speed="60"); y=128; k=s.clock(96,y,f); s.w((96,y),(224,y)); s.add(f"164 224 {y} 256 {y} 0 4 0 0 0 0 false 10"); s.L(176,y+96,0); s.w((176,y+96),(224,y+96)); q=[]
    for i in range(4): s.w((320,y+32*i),(384,y+32*i)); q.append(s.M(384,y+32*i)); s.text(448,y+32*i+4,f"Q{3-i}")
    s.text(40,y+30,"clock"); s.text(64,y+101,"reset"); s.scope(k,0)
    for i,e in enumerate(q[::-1]): s.scope(e,i+1)
    return str(s),[k]+q[::-1]
open(D2+"/ripple_counter_circuitjs.txt","w").write(rip()[0]); open(D2+"/decade_counter_circuitjs.txt","w").write(dec()[0])
if __name__!="__main__": raise SystemExit
cache=TMP+"/l33.json"
if not os.path.exists(cache): json.dump(cj.run({"rip":rip(),"dec":dec()},ms=9000,shots=TMP),open(cache,"w"))
J=json.load(open(cache)); D={}
for k in J:
    a=np.array(J[k]["S"]); t=a[:,0]; b=(a[:,1:]>2.5).astype(int); ed=np.where((b[:-1,0]==0)&(b[1:,0]==1))[0]+1; v=b[:,1:]@[1,2,4,8]; q=[int(v[min(i+60,len(v)-1)]) for i in ed]; D[k]=(t,b,ed,v,q); print(k,len(q),q[:24],J[k]["types"][:3]); n=16 if k=="rip" else 10; print("ok",all((q[i+1]-q[i])%n==1 for i in range(1,len(q)-2)))
cj.pic("rip",box=(8,62,1850,1200)); cj.pic("dec",box=(8,62,1850,1200))
t,b,ed,v,q=D["rip"]; F,x=fig("s",h=2.9); t0=t[ed[q.index(0,1)]]-.004; m=(t>t0)&(t<t0+.088)
for i,(j,l,c) in enumerate(((0,"clock",GR),(1,"Q0",O),(2,"Q1",G),(3,"Q2",V),(4,"Q3",B))): x.plot((t[m]-t0)*1e3,b[m,j]*.7+(4-i),color=c,lw=1.8); x.text(-1.2,4-i+.25,l,color=c,ha="right")
for e,k in zip(ed,q):
    if t0<t[e]<t0+.084: x.text((t[e]-t0)*1e3+2.5,-.55,str(k),ha="center",color=I,fontsize=8)
x.set_ylim(-.8,4.9); x.set_yticks([]); x.set_xlim(0,88); x.set_xlabel("Time (ms)"); x.grid(False); x.spines["left"].set_visible(False); p1=done(F,"l33t")
S=[P("Counting is the simplest useful thing that flip-flops do together. A counter measures time, divides a clock, and addresses a memory. You will use one in the pulse-width modulator of lesson 34 and in the PLL of lesson 43."),
P("After this lesson you can build a counter from flip-flops, make it stop at any number, and explain why fast designs use a synchronous counter. You need lesson 32."),
P("1. The circuit",h2),img(TMP+"/cjp_rip.png",W*.95),P("<b>4-bit ripple counter.</b> Each flip-flop has its inverted output connected back to D. The same output is the clock of the next flip-flop. The picture shows the number 0101, which is 5."),
P("2. How it works",h2),P("<b>Divide by two.</b> When D is the opposite of Q, the flip-flop changes at every rising clock edge. So Q0 has half the frequency of the clock. The second flip-flop halves it again, and so on. After N flip-flops the frequency is f/2^{N}."),
P("<b>Counting.</b> The inverted output rises when Q falls from 1 to 0. That is just the moment when a 1 must be carried to the next digit. So the four outputs together count in binary: 0000, 0001, 0010, up to 1111, which is 15. Then it starts again at 0."),
P("<b>Ripple or synchronous.</b> In a ripple counter each flip-flop waits for the one before it. From 0111 to 1000 the change runs through all four, and for a short time the outputs show wrong numbers. In a <b>synchronous</b> counter all flip-flops share one clock and change together. A little logic, in effect the adder of lesson 31, calculates the next number:")]
S+=eq(r"$D_0=\\overline{Q_0}\\qquad D_1=Q_1\\oplus Q_0\\qquad D_2=Q_2\\oplus(Q_1 Q_0)\\qquad D_3=Q_3\\oplus(Q_2Q_1Q_0)$".replace("\\\\","\\"),11.5)
S+=[P("<b>Any number.</b> To count 0 to 9, the logic checks for 9 and sends the counter back to 0. The number of steps is called the modulus, here 10."),
P("3. Worked example",h2),P("A watch crystal runs at 32 768 Hz = 2^{15} Hz. After 15 flip-flops the frequency is 32 768/2^{15} = <b>1 Hz</b>, one step per second. That is why this strange number is used."),
P("<b>Ripple delay:</b> with 0.5 ns per flip-flop, a 16-bit ripple counter needs up to 8 ns until all outputs are right. A synchronous one needs only one flip-flop delay after the clock."),
P("4. Simulate it",h2)]
S+=steps([f"Open the {link(cj.link(rip()[0]),'ripple counter')}. If the link fails, choose File, Import From Text, and paste `ripple_counter_circuitjs.txt`. The scopes show the clock and Q0 to Q3.","Use the slider “Simulation Speed” to slow it down until you can read the numbers.",f"Open the {link(cj.link(dec()[0]),'decade counter')} (`decade_counter_circuitjs.txt`). This one is synchronous and counts from 0 to 9. Click the L at <i>reset</i> to hold it at 0.","Right-click the counter block, choose Edit, and change the modulus to 6."])
S+=[shot(p1,head=SEE,cap="<b>The ripple counter.</b> Each output changes half as often as the one before it. The numbers at the bottom are Q3 to Q0 read as a binary number."),
KeepTogether([img(TMP+"/cjp_dec.png",W*.5),P("<b>The decade counter</b> as one block.")])]
S+=tab([["Counter","Sequence we saw","Q3 changes once every"],["Ripple, 4 bits","0, 1, 2 … 14, 15, 0, 1","8 clocks"],["Decade","0, 1, 2 … 8, 9, 0, 1","up at 8, down after 9"]],(.27,.4,.33))
S+=[P("<b>If your result is different:</b> if the ripple counter counts down (15, 14, 13), the next clock is taken from Q instead of the inverted output. This is also how you build a down counter on purpose.")]
S+=ex(["The clock is 200 Hz. What is the frequency of Q3 in the ripple counter?","How many flip-flops do you need to count to 1000?","You take a pulse from the counter when it shows 0110. Which synchronous circuit do you need for that?","Why can the test “is the number 0?” give a short false pulse with a ripple counter?","A 100 MHz clock must be divided to 1 kHz. What modulus do you need, and how many flip-flops?","The decade counter outputs Q3 as a divided clock. What fraction of the time is Q3 high?"])
S+=[P("Key points",h2),P("A flip-flop with its inverted output at D divides by two. N of them count to 2^{N} − 1. Synchronous counters change all bits together, so they are the right choice for everything fast.")]
A=["200/16 = <b>12.5 Hz</b>.","2^{10} = 1024, so <b>10</b>.","A gate that checks all four bits: <b>NOT Q3 AND Q2 AND Q1 AND NOT Q0</b>. Such a circuit is called a decoder.","From 0111 to 1000 the bits fall one after the other: 0111, 0110, 0100, <b>0000</b>, 1000. For a moment the number really is 0. These short pulses are <b>glitches</b>.","100 MHz/1 kHz = <b>100 000</b>. 2^{17} = 131 072, so you need <b>17 flip-flops</b>.","Q3 is 1 for the numbers 8 and 9: <b>20%</b>. If you need 50%, divide by 5 first and then by 2."]
if __name__=="__main__": build(33,SL,"Counters","Digital circuits. About 45 minutes.",S,A,[f"<b>circuitjs1:</b> both circuits were opened on falstad.com. The ripple counter counted correctly over {len(D['rip'][4])} clock pulses and the decade counter over {len(D['dec'][4])}. The clicks and the change of the modulus in section 4 were not tried."])
