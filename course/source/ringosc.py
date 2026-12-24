"""Ring oscillator drawing for lessons 29 and 30."""
from dig import *
def ring(title,*d,n=5,vdd="1.8",sh=None,models=(N1,P1),cl="10f"):
    s=Sch(title); X=lambda i:160+i*192
    for i in range(n):
        inv(s,X(i),48,str(i+1),rail=False); x=X(i); s.w((x,176),(X(i+1)-64 if i<n-1 else x+64,176)); s.w((x+64,176),(x+64,192)); cap(s,f"C{i+1}",x+64,192,cl); s.net((x+96,176) if i<n-1 else (x+64,176),f"n{i+1}","up")
    s.w((X(0),48),(X(n-1),48)); s.net((X(0)+96,48),"vdd","up"); s.w((X(n-1)+64,176),(X(n-1)+112,176),(X(n-1)+112,344),(64,344),(64,176),(96,176))
    src(s,"VDD",X(n-1)+192,112,"vdd",vdd,sh or f"{vdd} V"); s.d(*d,*models); return s
