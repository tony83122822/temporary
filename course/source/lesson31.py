from tpl import *; from cjs import C; import cj,json
SL="full-adder"; D2=outdir(31,SL)
def fa(a=0,b=0,c=0):
    s=C(); s.L(96,96,a); s.L(96,128,b); s.L(96,224,c); S=None
    s.w((96,96),(128,96),(224,96)); s.w((96,128),(160,128),(224,128)); s.gate("XOR",224,112); s.w((336,112),(368,112),(432,112)) if 0 else None
    s.w((336,112),(368,112)); s.w((368,112),(448,112)); s.gate("XOR",448,128); s.w((96,224),(400,224)); s.w((400,224),(400,144),(448,144)); q=s.M(560,128)
    s.w((368,112),(368,192)); s.w((368,192),(448,192)); s.w((400,224),(448,224)); s.gate("AND",448,208); s.w((128,96),(128,272)); s.w((128,272),(448,272)); s.w((160,128),(160,304)); s.w((160,304),(448,304)); s.gate("AND",448,288)
    s.w((560,208),(592,208),(592,224)); s.w((592,224),(624,224)); s.w((560,288),(592,288),(592,256)); s.w((592,256),(624,256)); s.gate("OR",624,240); k=s.M(736,240)
    s.text(24,100,"A"); s.text(24,132,"B"); s.text(8,228,"Cin"); s.text(624,132,"sum"); s.text(800,244,"carry out"); return str(s),[q,k]
def add4(a=5,b=3,ci=0):
    s=C(); o=[]
    for i in range(4):
        y=64+i*128; s.L(160,y,a>>i&1); s.L(224,y+32,b>>i&1); s.w((160,y),(320,y)); s.w((224,y+32),(320,y+32)); s.add(f"196 320 {y} 352 {y} 0"); s.w((416,y+64),(560,y+64)); o.append(s.M(560,y+64)); s.text(80,y+5,f"A{i}"); s.text(144,y+37,f"B{i}"); s.text(624,y+68,f"S{i}")
        if i<3: s.w((416,y),(480,y),(480,y+96)); s.w((480,y+96),(288,y+96)); s.w((288,y+96),(288,y+192)); s.w((288,y+192),(320,y+192))
        else: s.w((416,y),(560,y)); o.append(s.M(560,y)); s.text(624,y+4,"carry out")
    s.L(224,128,ci); s.w((224,128),(320,128)); s.text(140,133,"Cin"); return str(s),o
open(D2+"/full_adder_circuitjs.txt","w").write(fa()[0]); open(D2+"/adder_4bit_circuitjs.txt","w").write(add4()[0])
cache=TMP+"/l31.json"
if __name__!="__main__": raise SystemExit
if not os.path.exists(cache):
    J={f"f{i}":fa(i&1,i>>1&1,i>>2&1) for i in range(8)}; J.update({f"a{a}_{b}_{c}":add4(a,b,c) for a,b,c in((5,3,0),(15,1,0),(9,6,1),(15,15,1),(10,5,0),(6,11,0))})
    r={}; ks=list(J)
    for g in(ks[:7],ks[7:]): r.update(cj.run({k:J[k] for k in g},ms=2500,shots=TMP))
    json.dump(r,open(cache,"w"))
J=json.load(open(cache)); v=lambda k:[int(x>2.5) for x in J[k]["S"][-1][1:]]
for i in range(8): t=(i&1)+(i>>1&1)+(i>>2&1); assert v(f"f{i}")==[t&1,t>>1],(i,v(f"f{i}"))
for k in J:
    if k[0]=="a": a,b,c=map(int,k[1:].split("_")); r=sum(x<<i for i,x in enumerate(v(k))); print(k,r); assert r==a+b+c
print("ok"); cj.pic("f3"); cj.pic("a5_3_0")

S=[P("Gates can make decisions, and they can also calculate. The circuit that adds two bits and a carry is the heart of every processor. Copy it 32 times and you can add numbers up to four billion."),
P("After this lesson you can add binary numbers by hand, build a full adder from gates, chain adders to any width, and say what limits their speed. You need lesson 28."),
P("1. The circuit",h2),img(TMP+"/cjp_f3.png",W*.86),P("<b>One full adder.</b> It has three inputs: the bits A and B, and the carry Cin from the column on the right. It has two outputs: the sum bit and the carry for the next column. The picture shows 1 + 1 + 0 = binary 10."),
P("2. How it works",h2),P("<b>Binary numbers.</b> Each digit is a bit, 0 or 1. From right to left the digits are worth 1, 2, 4, 8 and so on. So 0101 is 4 + 1 = 5, and 0011 is 2 + 1 = 3."),
P("<b>Adding by hand</b> works as in school, one column at a time. When a column gives 2 or more, a 1 is carried to the next column. The table counts the ones at the three inputs:")]
S+=tab([["Ones at A, B, Cin","Result","carry out","sum"],["none","0","0","0"],["one","1","0","1"],["two","2","1","0"],["three","3","1","1"]],(.31,.23,.23,.23))
S+=[P("<b>The sum</b> is 1 when the number of ones is odd. That is what XOR does, so two XOR gates in a row give the sum. <b>The carry</b> is 1 when at least two inputs are 1:")]
S+=eq(r"$S=A\oplus B\oplus C_{in}\qquad\qquad C_{out}=A\cdot B+C_{in}\cdot(A\oplus B)$",12)
S+=[P("The circle with a plus means XOR, the dot means AND, and the plus means OR. In words: a carry comes out when A and B are both 1, or when exactly one of them is 1 and a carry comes in."),
P("<b>More bits.</b> Connect the carry output of each adder to the carry input of the next. This is called a <b>ripple-carry adder</b>, because the carry runs through the chain like a wave."),
P("3. Worked example",h2),P("We add 5 + 3 with four bits, starting at the right:")]
S+=tab([["Column","A","B","Carry in","Sum","Carry out"],["bit 0 (worth 1)","1","1","0","0","1"],["bit 1 (worth 2)","0","1","1","0","1"],["bit 2 (worth 4)","1","0","1","0","1"],["bit 3 (worth 8)","0","0","1","1","0"]],(.27,.12,.12,.17,.14,.18))
S+=[P("The sum is 1000, which is 8. Here the carry ran through three adders. <b>Speed:</b> the carry passes two gates in each adder, about 2 × 0.25 ns with the gates of lesson 28. In a 32-bit adder the worst case is 32 × 0.5 = 16 ns, so the clock could not run faster than about 60 MHz."),
P("4. Simulate it",h2)]
S+=steps([f"Open the {link(cj.link(fa()[0]),'full adder')}. If the link fails, choose File, Import From Text, and paste `full_adder_circuitjs.txt`. Click the letters at A, B and Cin to change them. Try all eight combinations and compare with the first table.",f"Open the {link(cj.link(add4()[0]),'4-bit adder')} (`adder_4bit_circuitjs.txt`). It starts with 5 + 3. Bit 0 is at the top.","Set A = 15 and B = 1. The result is 0 with a carry out of 1, which means 16. Then switch B0 on and off and watch the carry run through all four adders."])
S+=[shot(TMP+"/cjp_a5_3_0.png",head=SEE,cap="<b>5 + 3 = 8.</b> Green wires carry a 1. Read the result from the bottom to the top: 1000.") if 0 else P("5. What you should see",h2),img(TMP+"/cjp_a5_3_0.png",W*.62),P("<b>5 + 3 = 8.</b> Green wires carry a 1. The blocks are the full adders from section 1. Read the result from bottom to top: S3 is 1 and the others are 0.")]
S+=tab([["A + B + Cin","Expected","Simulated (carry out, S3 to S0)"]]+[[f"{a} + {b} + {c}",str(a+b+c),f"{(a+b+c)>>4} {(a+b+c)&15:04b}"] for a,b,c in((5,3,0),(9,6,1),(15,1,0),(15,15,1))],(.3,.25,.45))
S+=[P("<b>Overflow.</b> Four bits can only show 0 to 15. If the result is larger, the carry out is 1. A program that ignores it gets a wrong answer: 15 + 1 = 0."),
P("<b>If your result is different:</b> if the sum is right but the next column is wrong, check the carry wire between the two adders. Also check which end is bit 0.")]
S+=ex(["Add 0110 and 0111 by hand. What are the two numbers and the result?","The first adder of the chain has no carry to receive. What do you do with its Cin?","To subtract, use A − B = A + (NOT B) + 1. Calculate 6 − 2 with four bits. How do you get the “+ 1” without another adder?","Which inputs of the 4-bit adder give the longest delay?","How many bits do you need to add two numbers up to 1000 each?","A faster adder calculates the carry of bit 3 directly from all inputs. What does it cost?"])
S+=[P("Key points",h2),P("XOR makes the sum, and “at least two ones” makes the carry. Adders in a chain add numbers of any size, but the carry needs time to run through. The slowest path sets the highest clock frequency.")]
A=["6 + 7 = 13, in binary <b>1101</b>.","Connect it to <b>0</b> (ground).","NOT 0010 = 1101. 0110 + 1101 + 1 = 1 0100. Without the carry this is 0100 = <b>4</b>. The + 1 comes from <b>setting Cin of the first adder to 1</b>.","Those where the carry runs through all stages, for example <b>A = 1111 and B = 0001</b>.","The sum can be 2000. 2^{11} = 2048, so <b>11 bits</b> for the result and 10 bits for each input.","<b>More gates and more wires.</b> This is called carry look-ahead. Fast processors use it in several levels."]
if __name__=="__main__": build(31,SL,"The full adder","Digital circuits. About 45 minutes.",S,A,["<b>circuitjs1:</b> both circuits were opened on falstad.com. The full adder gave the right result for all 8 input combinations, and the 4-bit adder for 6 different sums. The clicks in section 4 were not tried. The inputs were set in the file instead."])
