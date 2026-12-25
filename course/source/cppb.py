"""helpers for the QSPICE C++ lessons 46 to 49"""
import subprocess,re,numpy as np
from tpl import *; from sch import Sch
CS=PS("cs",fontName="LM",fontSize=8,leading=10.3,leftIndent=8,textColor=ink,spaceAfter=8)
def code(t): return [Preformatted(t.strip("\n"),CS)]
def listing(l):
    """long listing that may break across pages"""
    L=l.strip("\n").split("\n"); return [Preformatted("\n".join(L[i:i+14]),CS if i+14>=len(L) else PS("cs2",parent=CS,spaceAfter=0)) for i in range(0,len(L),14)]
def part(fn,a,b,skip=0,drop=0):
    s=open(fn).read(); i=s.index(a); j=s.index(b,i); i=s.rfind("\n",0,i+1)+1 if s[i]!="\n" else i; L=s[i:j].rstrip().split("\n")[skip:]; L=L[:len(L)-drop]; k=min(len(x)-len(x.lstrip()) for x in L if x.strip()); return "\n".join(x[k:] for x in L)
def body(fn): return part(fn,"// Implement module","\n}\n",1)
def test(d,name,*a,csv=None):
    w=TMP+"/cpp"; os.makedirs(w,exist_ok=True); subprocess.run(["g++","-w","-O2","-o",f"{w}/test_{name}",f"{d}/test_{name}.cpp"],check=True)
    r=subprocess.run([f"{w}/test_{name}",*map(str,a)],cwd=w,capture_output=True,text=True).stdout.strip(); return r,np.loadtxt(f"{w}/{csv or name}.csv",delimiter=",")
def block(s,x,y,w,h,name,L,R):
    """draw the C++ block (figure only): L and R are lists of (pin name, net name)"""
    m=(x,y,x+w,y+h,"#e3eefb","C++ block "+name); pins=[]
    for side,Q in((0,L),(1,R)):
        for i,(p,n,*z) in enumerate(Q):
            yy=y+48+32*i; e=x+w*side; f=e+(48 if side else -48); s.w((e,yy),(f,yy)); pins.append((e,yy,side,p)); 
            if n: s.net((f,yy),n,z[0] if z else "right" if side else "left")
    return m,pins
def fig(s,fn,marks,pins,width=6.2):
    """Sch.fig with the pin names written inside the block"""
    import matplotlib.pyplot as plt; old=plt.close; keep=[]; plt.close=lambda f:keep.append(f); s.fig(fn,width,marks=marks); plt.close=old; f=keep[0]; a=f.axes[0]
    for x,y,side,p in pins: a.text(x+(-8 if side else 8),y,p,fontsize=9,ha="right" if side else "left",va="center",color="#191919",zorder=6)
    f.savefig(fn,dpi=300); plt.close(f)
def analog(s,base):
    """save only the QSPICE drawing: the C++ block has to be added by hand"""
    open(base+".qsch","w",newline="\r\n",encoding="cp1252").write(s.qsch())
NOTQ="<b>QSPICE:</b> the C++ code compiled with the compiler that comes with QSPICE and ran in QSPICE64 on a Windows 11 PC, in batch mode. There the block was added as a line of text, not drawn. So the drawing steps in section 4 were not tried. They come from the KSKelvin device guide and from the Qorvo forum."
def gpp(t): return "<b>C++ code:</b> it compiles with g++ as C++98 without errors. "+t+" The test program `qhost.h` is a simple stand-in for QSPICE, written for this course. Its PWM result equals the LTspice result of lesson 34."
def wsl(name,args,out): return [P("You can also test the code without QSPICE. In WSL, install the compiler once with `sudo apt install g++`. Then type this in the `circuits` folder:",kn)]+code(f"g++ -o test_{name} test_{name}.cpp\n./test_{name} {args}\n\n{out}")
G1=link("https://forum.qorvo.com/t/c-block-coding-basics/15697","C-Block Coding Basics"); G2=link("https://forum.qorvo.com/t/beginner-tutorial-for-qspice-community-sharing/25421","Beginner Tutorial for QSpice")
