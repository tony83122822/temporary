"""Small writer for circuitjs1 text files (gates, flip-flops, inputs, wires, scopes)."""
class C:
    def __init__(s,step="0.000005",speed="10.2"): s.h=f"$ 1 {step} {speed} 50 5 50 5e-11"; s.e=[]; s.sc=[]
    def add(s,t): s.e.append(t); return len(s.e)-1
    def w(s,*p):
        """wire through points, horizontal first when both change"""
        for a,b in zip(p,p[1:]):
            if a[0]!=b[0] and a[1]!=b[1]: s.w(a,(b[0],a[1]),b)
            elif a!=b: s.add("w %d %d %d %d 0"%(*a,*b))
    def gate(s,k,x,y,n=2,l=112): s.add(f"{dict(AND=150,NAND=151,OR=152,NOR=153,XOR=154)[k]} {x} {y} {x+l} {y} 0 {n} 0 5"); return x+l,y
    def inv(s,x,y,l=96): s.add(f"I {x} {y} {x+l} {y} 0 0.5 5"); return x+l,y
    def L(s,x,y,v=0): return s.add(f"L {x} {y} {x-48} {y} 0 {v} false 5 0")
    def M(s,x,y): return s.add(f"M {x} {y} {x+48} {y} 0 2.5")
    def text(s,x,y,t,z=16): s.add(f"x {x} {y} {x+9*len(t)} {y} 4 {z} "+t.replace(" ","\\s"))
    def clock(s,x,y,f,v=2.5,b=2.5,ph=0,duty=0.5): return s.add(f"R {x} {y} {x-48} {y} 1 2 {f} {v} {b} {ph} {duty}")
    def scope(s,el,row,speed=64,scale=5): s.sc.append(f"o {el} {speed} 0 4098 {scale} 0.1 {row} 1")
    def __str__(s): return "\n".join([s.h]+s.e+s.sc)+"\n"
