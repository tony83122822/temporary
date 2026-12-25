"""Shared page layout and plot style for all lessons (matches lesson 1)."""
import os,re
from PIL import Image as PI
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor as H
from reportlab.lib.styles import ParagraphStyle as PS
from reportlab.pdfbase import pdfmetrics; from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import *
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
T="/mnt/project-files/tutorials"; TMP="/tmp/w/figs"; os.makedirs(TMP,exist_ok=True)
D="/usr/share/fonts/truetype/liberation/Liberation"
for n,f in(("L","Sans-Regular"),("LB","Sans-Bold"),("LI","Sans-Italic"),("LM","Mono-Regular")): pdfmetrics.registerFont(TTFont(n,D+f+".ttf"))
pdfmetrics.registerFontFamily("L",normal="L",bold="LB",italic="LI",boldItalic="LB")
ink=H("#191919")
b=PS("b",fontName="L",fontSize=10.5,leading=15.5,textColor=ink,spaceAfter=7)
h1=PS("h1",parent=b,fontName="LB",fontSize=22,leading=27,spaceAfter=3)
h2=PS("h2",parent=b,fontName="LB",fontSize=14.5,leading=19,spaceBefore=12,spaceAfter=6,keepWithNext=1)
h3=PS("h3",parent=b,fontName="LB",fontSize=11,spaceBefore=6,spaceAfter=3,keepWithNext=1)
sm=PS("sm",parent=b,fontSize=9,leading=12.5,textColor=H("#555555")); cell=PS("c",parent=b,fontSize=9.3,leading=12.5,spaceAfter=0); ch=PS("ch",parent=cell,fontName="LB")
kn=PS("kn",parent=b,keepWithNext=1); W=A4[0]-44*mm-12
B,O,G,V,I,GR="#257de0","#f47230","#1f9d6b","#8a55c7","#191919","#666666"
plt.rcParams.update({"font.family":"Liberation Sans","font.size":9,"axes.edgecolor":"#cfcfcf","axes.labelcolor":"#444","xtick.color":"#666","ytick.color":"#666","axes.spines.top":False,"axes.spines.right":False,"mathtext.fontset":"cm"})
def fmt(t):
    # `code`, _sub_ via X_{ab}, ^{..}
    t=re.sub(r"`([^`]+)`",r'<font name="LM" size="9">\1</font>',t)
    t=re.sub(r"_\{([^}]*)\}",r'<sub rise="2" size="7">\1</sub>',t); t=re.sub(r"\^\{([^}]*)\}",r'<super rise="4" size="7">\1</super>',t)
    for u in("kHz","MHz","GHz","Hz","kΩ","MΩ","Ω","µA","mA","mV","µV","V/µs","pF","fF","nF","µF","mS","µS","µm","dB","ns","µs","ps","V","A"): t=re.sub(r"(\d) "+u+r"(?![A-Za-z])","\\1\u00a0"+u,t)
    return t
def P(t,s=b): return Paragraph(fmt(t),kn if s is b and t.rstrip().endswith(":") else s)
def img(f,w=None):
    x,y=PI.open(f).size; k=w or x*72/300; i=Image(f,k,k*y/x); i.hAlign="LEFT" if "eq_" in f else "CENTER"; return i
_e=[0]
def eq(s,fs=12.5):
    _e[0]+=1; fn=f"{TMP}/eq_{os.getpid()}_{_e[0]}.png"; F=plt.figure(figsize=(.1,.1)); F.text(0,0,s,fontsize=fs,color=I); F.savefig(fn,dpi=300,bbox_inches="tight",pad_inches=.03); plt.close(F)
    i=img(fn)
    if i.drawWidth>W: i=img(fn,W)
    return [i,Spacer(1,8)]
def tab(rows,ws):
    t=Table([[P(str(c),ch if i==0 else cell) for c in r] for i,r in enumerate(rows)],colWidths=[W*x for x in ws],repeatRows=1)
    t.setStyle(TableStyle([("VALIGN",(0,0),(-1,-1),"TOP"),("LINEBELOW",(0,0),(-1,0),.9,ink),("LINEBELOW",(0,1),(-1,-1),.4,H("#d5d5d5")),("LEFTPADDING",(0,0),(-1,-1),0),("TOPPADDING",(0,0),(-1,-1),4),("BOTTOMPADDING",(0,0),(-1,-1),4)])); return [KeepTogether([t]),Spacer(1,9)]
def steps(L): return [ListFlowable([ListItem(P(x,PS("s",parent=b,spaceAfter=3)),leftIndent=16) for x in L],bulletType="1",bulletFontName="L",bulletFontSize=10.5,leftIndent=16),Spacer(1,6)]
def fig(name,w=6.7,h=2.9,n=1,**k):
    f,a=plt.subplots(n,1,figsize=(w,h),**k)
    for x in (a if n>1 else [a]): x.grid(True,color="#ececec",lw=.8); x.set_axisbelow(True); x.tick_params(length=0)
    return f,a
def done(f,name): f.tight_layout(); p=f"{TMP}/{name}.png"; f.savefig(p,dpi=300); plt.close(f); return p
def mark(a,x,y,t,off=(10,5),c=B): a.plot(x,y,"o",ms=7.5,color=c,mec="w",mew=1.8,zorder=5); a.annotate(t,(x,y),off,textcoords="offset points",color=I)
def shot(p,cap=None,w=.93,head=None): return KeepTogether(([P(head,h2)] if head else [])+([P(cap)] if cap else [])+[img(p,W*w),Spacer(1,6)])
def ex(items,intro="Calculate first, then check by editing the files. Answers are on the last page."): return [CondPageBreak(130),P("6. Exercises",h2),P(intro,kn)]+steps(items)
SEE="5. What you should see"
def link(u,t): return f'<link href="{u.replace("&","&amp;")}" color="#1b64be"><u>{t}</u></link>'
CODE=PS("code",fontName="LM",fontSize=8.2,leading=10.6,leftIndent=8,textColor=ink,spaceAfter=6)
def ngbox(num,names,R,plots):
    import ngs; ex_=max(names,key=lambda n:(n in [r for r in R],-names.index(n)))
    a=f"<b>With ngspice.</b> Every `.cir` file has a second version for ngspice, with `_ngspice` in its name. Open a terminal in the `circuits` folder and run, for example, `ngspice {ex_}_ngspice.cir`."+(" The plots open in their own windows." if plots else "")+(" The `.op` files print the node voltages and the currents of each device." if any("op" in n.split("_") or "operating" in n for n in names) else "")+" Lesson 45 shows how to install ngspice."
    o=[P(a)]
    if R: o+=[P("The runs print these results:",kn)]+[Preformatted("\n".join(R[i:i+12]),CODE if i+12>=len(R) else PS("c2",parent=CODE,spaceAfter=0)) for i in range(0,len(R),12)]
    if num in ngs.NOTES: o.append(P(ngs.NOTES[num]))
    return o
def build(num,slug,title,level,S,answers,checked):
    d=f"{T}/lesson-{num:02d}-{slug}"; os.makedirs(d,exist_ok=True)
    import ngs; names,R,plots=ngs.lesson(num,d) if num<45 else ([],[],0)
    if names:
        i=next(k for k,x in enumerate(S) if (isinstance(x,Paragraph) and x.text.startswith("5. ")) or (isinstance(x,KeepTogether) and any(isinstance(y,Paragraph) and y.text.startswith("5. ") for y in x._content)))
        while i and isinstance(S[i-1],CondPageBreak): i-=1
        S=S[:i]+ngbox(num,names,R,plots)+S[i:]
        checked=checked+[f"<b>ngspice 42:</b> the `_ngspice.cir` files ran on Linux. The results were compared with LTspice."+(" The differences are described at the end of section 4." if num in ngs.NOTES else " The measured values agree within 2%.")+" They also ran in ngspice 47 on Windows 11. The plot commands were tried without a screen, by writing the plots to files."]
    S=[P(title,h1),P(f"Lesson {num}. {level}",sm)]+S+[CondPageBreak(480),P("Answers",h2)]+steps(answers)+[P("How this lesson was checked",h2)]+[P(c) for c in checked]
    S=[y for x in S for y in (x if isinstance(x,list) else [x])]
    assert "@@" not in " ".join(answers)
    def foot(c,dd):
        c.setFont("L",8.5); c.setFillColor(H("#666666")); c.drawString(22*mm+6,12*mm,f"Lesson {num}: {title}"); c.drawRightString(A4[0]-22*mm-6,12*mm,str(dd.page))
    fn=f"{d}/lesson-{num:02d}-{slug}.pdf"
    SimpleDocTemplate(fn,pagesize=A4,leftMargin=22*mm,rightMargin=22*mm,topMargin=20*mm,bottomMargin=22*mm,title=f"Lesson {num}: {title}",author="").build(S,onFirstPage=foot,onLaterPages=foot)
    print(fn); return fn
def files(L): return tab([["LTspice","QSPICE","What it shows"]]+[[f"`{n}.asc`",f"`{n}.qsch`",d] for n,d in L],(.34,.34,.32))
def outdir(num,slug): d=f"{T}/lesson-{num:02d}-{slug}/circuits"; os.makedirs(d,exist_ok=True); return d
QS="<b>QSPICE:</b> the `.qsch` files ran in QSPICE64 on a Windows 11 PC, in batch mode. The mouse steps were not tried. If a schematic does not open, drag the `.cir` file into QSPICE instead."
def qs(sims): return "<b>LTspice 26.2.1 for Windows:</b> "+sims+" It ran in batch mode through Wine on Linux, so the mouse steps in section 4 were not tried."
