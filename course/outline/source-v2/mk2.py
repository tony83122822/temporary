from reportlab.platypus import *
from reportlab.lib.styles import ParagraphStyle as PS
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.colors import HexColor as H
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.graphics.shapes import Drawing,Rect,String
import glob
from content2 import *
import fig
def reg(n,f): pdfmetrics.registerFont(TTFont(n,glob.glob("/usr/share/fonts/**/"+f,recursive=True)[0]))
for n,f in (("B","DejaVuSans.ttf"),("BB","DejaVuSans-Bold.ttf")): reg(n,f)
try: reg("BI","DejaVuSans-Oblique.ttf")
except IndexError: reg("BI","DejaVuSans.ttf")
pdfmetrics.registerFontFamily("B",normal="B",bold="BB",italic="BI",boldItalic="BB")
INK,MUT,LINE=H("#1c2733"),H("#5b6875"),H("#d5dbe1")
COL={C:H("#0b7a75"),L:H("#a8321f"),Q:H("#3b4ba8")}
b=PS("b",fontName="B",fontSize=8.6,leading=12.4,textColor=INK)
sm=PS("sm",parent=b,fontSize=7.8,leading=11)
lab=PS("lab",parent=sm,textColor=MUT)
h1=PS("h1",parent=b,fontName="BB",fontSize=20,leading=25)
h2=PS("h2",parent=b,fontName="BB",fontSize=13.5,leading=18,spaceBefore=12,spaceAfter=4)
h3=PS("h3",parent=b,fontName="BB",fontSize=10,leading=13)
p=PS("p",parent=b,spaceAfter=6)
P=Paragraph
W=A4[0]-96
def link(k): n,u,_=R[k]; return f'<a href="{u}" color="#1f5fbf">{n}</a>'
def tbl(rows,w,head=True):
  t=Table([[P(c,sm) if isinstance(c,str) else c for c in r] for r in rows],colWidths=w,repeatRows=1 if head else 0)
  st=[("VALIGN",(0,0),(-1,-1),"TOP"),("LINEBELOW",(0,0),(-1,-1),.5,LINE),("LEFTPADDING",(0,0),(-1,-1),0),("RIGHTPADDING",(0,0),(-1,-1),8),("TOPPADDING",(0,0),(-1,-1),4),("BOTTOMPADDING",(0,0),(-1,-1),5)]
  if head: st.append(("LINEBELOW",(0,0),(-1,0),1,INK))
  t.setStyle(TableStyle(st)); return t
def roadmap():
  rh=29; n=len(S); d=Drawing(W,rh*n+14)
  names=["Warm-up","Amplifiers","Current mirrors","Inside the op amp","References, supplies","Digital","Mixed-signal","Capstone"]
  x0=140; bw=27.5
  for i,(t,_,ls) in enumerate(S):
    y=rh*(n-1-i)+20
    d.add(String(0,y+7,names[i],fontName="BB",fontSize=8.6,fillColor=INK))
    for j,l in enumerate(ls):
      d.add(Rect(x0+j*(bw+5),y,bw,21,rx=3,ry=3,fillColor=COL[l[2]],strokeColor=None))
      d.add(String(x0+j*(bw+5)+bw/2,y+7,str(l[0]),fontName="BB",fontSize=9,fillColor=colors.white,textAnchor="middle"))
  x=x0
  for q in (C,L,Q):
    d.add(Rect(x,2,9,9,fillColor=COL[q],strokeColor=None)); d.add(String(x+13,3,q,fontName="B",fontSize=8,fillColor=INK)); x+=85
  return d
code=PS("code",parent=sm,backColor=H("#eef1f4"),borderPadding=5,leftIndent=5,spaceBefore=4,spaceAfter=10,fontName="B")
A=lambda t,u: f'<a href="{u}" color="#1f5fbf">{t}</a>'
f=[P("Analog and mixed-signal chip design: course outline",PS("t",parent=h1,fontSize=15.5,leading=21)),P("Version 2, 24 December 2026. 44 lessons for someone who already knows basic electronics, on Windows.",PS("x",parent=b,textColor=MUT,spaceAfter=10)),
P("More than half of the course is now analog. You build the same amplifiers with MOSFETs and BJTs, then the current mirrors, then a complete op amp of each kind, so you can say what every transistor in it does. Digital and mixed-signal lessons follow and use those parts.",p),
roadmap(),
P("What changed from version 1",h2),
P("New lessons cover the BJT amplifier (5, 7), the cascode (10), BJT and wide-swing mirrors (12, 13), the parts of an op amp (15, 16, 20, 21), a 741-style BJT op amp (22) and a folded-cascode op amp (23). The voltage divider and rectifier lessons are gone. Lesson numbers have changed.",p),
P("How the results were checked",h2),
tbl([["Lessons marked","What was actually run"],
["LTspice","Run in LTspice 26.2.1 for Windows. The program ran on a Linux machine through the Wine compatibility layer, not on a Windows PC."],
["QSPICE (26, 29, 30)","The same netlists run in LTspice. QSPICE itself could not be installed here, so nothing has been opened in it."],
["QSPICE with Verilog (34, 41)","The Verilog alone, in Icarus Verilog. The link into QSPICE is untested."],
["circuitjs1","The example circuits from sharpie7/circuitjs1, run in the engine of Paul Falstad's current version."],
["Capstone (44)","Nothing yet."]],[130,W-130]),
P("The transistor models are simple teaching models, not a real factory process. Absolute speeds and currents only have meaning inside this course.",PS("p2",parent=p,spaceBefore=8)),
PageBreak(),P("Setting up Windows",h2),
tbl([["Program","Get it from","Use it for"],
["LTspice",A("analog.com","https://www.analog.com/en/resources/design-tools-and-calculators/ltspice-simulator.html"),"Most analog lessons. Open a .cir file from the <b>windows</b> folder and press Run. Measured values are in the log (View menu)."],
["QSPICE",A("qorvo.com","https://www.qorvo.com/design-hub/design-tools/interactive/qspice"),"Verilog beside analog parts. Windows 10 or 11, 64-bit."],
["circuitjs1",A("falstad.com/circuit","https://www.falstad.com/circuit/"),"Any browser. Lesson examples are in its Circuits menu."],
["WSL (optional)","ngspice and Icarus Verilog","Runs all SPICE netlists and both Verilog blocks from one script."]],[85,120,W-205]),
P("In WSL (Ubuntu), from the unzipped <b>wsl</b> folder:",PS("p3",parent=p,spaceBefore=10)),
P("sudo apt update &amp;&amp; sudo apt install -y ngspice iverilog<br/>sh run_all.sh",code),
P("ngspice agrees closely with LTspice on bias, low-frequency gain and mirrors. Speeds differ more, because the two programs calculate MOSFET capacitance differently. The largest gap is lesson 29: 3.6 ns in LTspice and 5.0 ns in ngspice. Compare your numbers with the program you are using. Lesson 14 has no WSL file, because it uses LTspice's random functions.",p),
P("Which simulator, and why",h2),
tbl([["","circuitjs1","LTspice","QSPICE"],
["Good for here","Seeing current and logic move, live","Precise analog measurement","Verilog or C++ beside analog parts"],
["Analyses found","Time simulation, with a spectrum view. No AC sweep or noise analysis found in the source.",".op, .dc, .ac, .tran, .noise, .tf, .four, .step, .meas",".op, .dc, .ac, .tran, .noise, .four, .step, .temp, .meas, .bode"],
["MOSFET models","Threshold and beta only. Output resistance is missing, so gain and mirror results come out wrong.","Levels 1 to 6, BSIM3 (8), BSIMSOI (9), EKV (12), BSIM4 (14)","MOS1 to 3, BSIM3 (7, 8, 49, 53), BSIM4 (14, 54), EKV (5, 12, 55)"],
["Random mismatch","None found","mc(), gauss(), flat()","random(). A 2023 note says mc() must be defined by hand"]],[82,(W-82)/3,(W-82)/3,(W-82)/3]),
Spacer(1,6),
P("Sources: circuitjs1 "+A("source code","https://github.com/sharpie7/circuitjs1")+"; the help files installed with LTspice 26.2.1, plus a "+A("copy of its MOSFET page","https://ltwiki.org/LTspiceHelp/LTspiceHelp/M_MOSFET.htm")+" for the EKV entry; the community "+A("QSPICE Command and Device Reference guides","https://github.com/KSKelvin-Github/Qspice")+", since Qorvo's own help is inside the program.",lab),
PageBreak(),P("Two op amps you will build",h2),
P("Both have the same plan: a differential pair senses the input, a current mirror turns it into one signal, a second stage adds gain, and a capacitor keeps it stable. The BJT version also has an output stage strong enough for a heavy load. The numbers after each label are lessons.",p),
P("Two-stage CMOS op amp (lesson 19)",h3),Spacer(1,6),fig.cmos(W),Spacer(1,14),
P("BJT op amp in the style of the 741 (lesson 22)",h3),Spacer(1,6),fig.bip(W),Spacer(1,10),
P("Follow one signal through the BJT op amp",h3),
P("Raise “in +” slightly. Q2 carries less current and Q1 carries more. The mirror (Q3, Q4) copies Q1's current, so Q4 now pulls more than Q2 supplies, and the first-stage output falls. Q5 passes that fall to Q6, which carries less current, so its collector rises. Q7 and Q8 follow it, and the output rises.",p),
P("The 30 pF capacitor sets both speed limits. For small signals, the unity-gain frequency is g<sub>m</sub>/(2πC). For large signals, the output can only move as fast as 20 µA can charge 30 pF.",p),
P("This is a simplified 741. The real one adds protection circuits and more bias transistors.",p)]
def lesson(l):
  n,t,s,pre,aim,bu,me,res,rd=l
  hx="#%06x"%(COL[s].hexval() and int(COL[s].hexval(),16))
  head=Table([[P(f"{n}. {t}",h3),P(f'<font color="{hx}"><b>{s}</b></font>',PS("r",parent=b,alignment=2))]],colWidths=[W-90,90],style=[("LEFTPADDING",(0,0),(-1,-1),0),("RIGHTPADDING",(0,0),(-1,-1),0),("BOTTOMPADDING",(0,0),(-1,-1),2),("TOPPADDING",(0,0),(-1,-1),3),("LINEABOVE",(0,0),(-1,0),1.2,COL[s])])
  reads="; ".join(link(k)+(f", {x}" if x else "") for k,x in rd)
  need="None" if pre=="none" else ("Lesson " if "," not in pre else "Lessons ")+pre
  rows=[["Aim",aim],["Needs",need],["Build",bu],["Measure",me],["Result",res],["Read",reads]]
  t=Table([[P(a,lab),P(c,sm)] for a,c in rows],colWidths=[52,W-52],style=[("VALIGN",(0,0),(-1,-1),"TOP"),("LEFTPADDING",(0,0),(-1,-1),0),("RIGHTPADDING",(0,0),(-1,-1),0),("TOPPADDING",(0,0),(-1,-1),1),("BOTTOMPADDING",(0,0),(-1,-1),1)])
  return KeepTogether([head,t,Spacer(1,9)])
for i,(t,d,ls) in enumerate(S):
  if i==0: f.append(PageBreak())
  x=lesson(ls[0])
  f.append(CondPageBreak(190)); f+=[P("Stage "+t.replace(". ",": ",1),h2),P(d,p),x]+[lesson(l) for l in ls[1:]]
f+=[CondPageBreak(300),P("Free tutorials used",h2),P("Licences are what each source states. Linking is always fine. Only copy the files into a public repository when the licence allows it.",p),
tbl([["Source","Used in lessons","Licence stated"]]+[[link(k),", ".join(str(l[0]) for s in S for l in s[2] if k in [r[0] for r in l[8]]),v[2]] for k,v in R.items()],[W*.44,W*.24,W*.32]),
P("What these three simulators cannot teach",h2),
P("They do not draw or check chip layout, and they do not turn Verilog into a layout. Both matter for a real chip. After lesson 44, the natural next step is a free factory design kit with open tools. SkyWater SKY130 and IHP SG13G2 are both Apache-2.0. The IHP kit's transistors use the PSP model, which is not in the LTspice or QSPICE lists on page 2, so plan to use ngspice in WSL for it. The JKU course above already works that way.",p),
P("Guesses to confirm",h2),
tbl([["Guess","What changes if it is wrong"],
["You know Ohm's law, RC circuits, diodes and ideal op amps, but not transistor amplifiers in depth.","If you already design with transistors, start at lesson 11."],
["You still want digital and mixed-signal lessons after the analog part.","For analog only, stop after lesson 26."],
["The simple teaching models are enough until the capstone.","A real design kit could come in from lesson 17, with harder numbers and slower progress."]],[W*.46,W*.54])]
def foot(c,d):
  c.setFont("B",7.5);c.setFillColor(MUT);c.drawString(48,28,"Analog and mixed-signal chip design: course outline, version 2");c.drawRightString(A4[0]-48,28,str(d.page))
SimpleDocTemplate("outline.pdf",pagesize=A4,leftMargin=42,rightMargin=42,topMargin=46,bottomMargin=48,title="Analog and mixed-signal chip design: course outline",author="").build(f,onFirstPage=foot,onLaterPages=foot)
