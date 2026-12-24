from reportlab.lib import colors
from reportlab.graphics.shapes import *
from reportlab.lib.colors import HexColor as H
INK=H("#1c2733")
class Sch:
  def __init__(s,w,h): s.d=Drawing(w,h); s.lw=1
  def box(s,x0,y0,x1,y1,col,lab,lx=None,ly=None):
    s.d.add(Rect(x0,y0,x1-x0,y1-y0,rx=5,ry=5,fillColor=H(col),strokeColor=None))
    s.d.add(String(lx or (x0+x1)/2,ly or y1+4,lab,fontName="BB",fontSize=7.4,textAnchor="middle",fillColor=INK))
  def w(s,*p):
    s.d.add(PolyLine([c for q in p for c in q],strokeColor=INK,strokeWidth=s.lw))
  def dot(s,x,y): s.d.add(Circle(x,y,1.8,fillColor=INK,strokeColor=INK))
  def t(s,x,y,txt,a="start",f="B",z=7): s.d.add(String(x,y,txt,fontName=f,fontSize=z,textAnchor=a,fillColor=INK))
  def arrow(s,x,y,dx,dy):
    n=(dx*dx+dy*dy)**.5;dx/=n;dy/=n
    s.d.add(Polygon([x,y,x-6*dx+2.8*dy,y-6*dy-2.8*dx,x-6*dx-2.8*dy,y-6*dy+2.8*dx],fillColor=INK,strokeColor=INK,strokeWidth=.3))
  def mos(s,x,y,g=-1,p=False,name=""):
    # terminals: (x,y+16) (x,y-16), gate (x+g*20,y)
    c=x+g*8; s.w((x,y+16),(x,y+8),(c,y+8)); s.w((x,y-16),(x,y-8),(c,y-8)); s.w((c,y+11),(c,y-11)); s.w((c+g*4,y+9),(c+g*4,y-9))
    if p: s.d.add(Circle(c+g*6.5,y,2.2,fillColor=None,strokeColor=INK)); s.w((c+g*8.7,y),(x+g*20,y)); s.arrow(c+(-g)*1,y+8,g,0) if 0 else s.arrow(c,y+8,g,0)
    else: s.w((c+g*4,y),(x+g*20,y)); s.arrow(x,y-8,-g,0)
    s.t(x-g*4,y-2.5,name,"start" if g<0 else "end")
  def bjt(s,x,y,b=-1,p=False,name=""):
    c=x+b*9; s.w((c,y+9),(c,y-9)); s.w((c,y),(x+b*20,y)); s.w((c,y+4),(x,y+11),(x,y+16)); s.w((c,y-4),(x,y-11),(x,y-16))
    if p: s.arrow(c-b*2.5,y+6,b*9,-7)
    else: s.arrow(x+b*1.5,y-10,-b*9,-7)
    s.t(x-b*4,y-2.5,name,"start" if b<0 else "end")
  def isrc(s,x,y,lab,side=1):
    s.d.add(Circle(x,y,8,fillColor=colors.white,strokeColor=INK)); s.w((x,y+5),(x,y-2)); s.arrow(x,y-5.5,0,-1); s.w((x,y+8),(x,y+13)); s.w((x,y-8),(x,y-13)); s.t(x+side*11,y-2.5,lab,"start" if side>0 else "end")
  def cap(s,x,y,lab): s.w((x-2,y+6),(x-2,y-6)); s.w((x+2,y+6),(x+2,y-6)); s.t(x,y+9,lab,"middle")
  def res(s,x,y,vert=False,lab=""):
    s.d.add(Rect(x-(3.5 if vert else 9),y-(9 if vert else 3.5),7 if vert else 18,18 if vert else 7,fillColor=colors.white,strokeColor=INK)); s.t(x+(7 if vert else 0),y+(-2.5 if vert else 7),lab,"start" if vert else "middle")
  def dio(s,x,y): # down
    s.d.add(Polygon([x-5,y+4,x+5,y+4,x,y-4],fillColor=INK,strokeColor=INK)); s.w((x-5,y-4),(x+5,y-4))
def cmos(W):
  s=Sch(W,215); V,G=180,14
  s.box(28,6,82,190,"#eceff3","Bias: lesson 11"); s.box(90,6,240,115,"#dcefe9","Differential pair: 15",ly=119,lx=165) if 0 else None
  s.box(92,72,238,118,"#d9efe9","",0,0); s.box(92,122,238,190,"#fbe5d9","Mirror load: 16",165)
  s.box(92,6,238,68,"#eceff3","",0,0); s.box(248,6,420,190,"#e2e6f8","Second stage and Miller capacitor: 18, 19")
  s.w((30,V),(410,V)); s.w((30,G),(410,G)); s.t(412,V-2,"1.8 V"); s.t(412,G-2,"0 V")
  s.isrc(50,140,"50 µA"); s.w((50,153),(50,V)); s.w((50,127),(50,56)); s.mos(50,40,1,name="MB"); s.w((50,24),(50,G))
  s.w((50,62),(74,62),(74,40)); s.dot(50,62); s.dot(74,40)
  s.w((70,40),(145,40)); s.mos(165,40,-1,name="M5"); s.w((165,24),(165,G))
  s.w((165,56),(165,72)); s.w((130,72),(200,72)); s.dot(165,72); s.mos(130,88,-1,name="M1"); s.mos(200,88,1,name="M2")
  s.t(108,85.5,"in −","end"); s.t(222,85.5,"in +")
  s.w((130,104),(130,134)); s.w((200,104),(200,134)); s.mos(130,150,1,True,"M3"); s.mos(200,150,-1,True,"M4"); s.w((150,150),(180,150)); s.w((130,166),(130,V)); s.w((200,166),(200,V))
  s.w((130,126),(160,126),(160,150)); s.dot(130,126); s.dot(160,150)
  s.w((200,126),(268,126),(268,150),(300,150)); s.dot(200,126); s.dot(268,126); s.mos(320,150,-1,True,"M6"); s.w((320,166),(320,V)); s.w((320,134),(320,56)); s.mos(320,40,-1,name="M7"); s.w((320,24),(320,G))
  s.w((110,40),(110,24),(285,24),(285,40),(300,40)); s.dot(110,40)
  s.w((268,126),(268,96),(279,96)); s.cap(281,96,"2 pF"); s.w((283,96),(320,96)); s.res(301,96,lab="1.5 kΩ"); s.dot(320,96); s.w((320,96),(370,96)); s.t(374,93.5,"out",f="BB")
  return s.d
def bip(W):
  s=Sch(W,225); V,G=190,14
  s.box(28,124,170,200,"#d9efe9","Differential pair: 15",99); s.box(28,6,170,78,"#fbe5d9","",0,0); s.t(100,82,"Mirror: 12, 16","middle","BB",7)
  s.box(178,6,300,200,"#e2e6f8","Gain stage: 7, 9",239); s.box(308,6,420,200,"#f6e8c8","Class AB output: 21",364)
  s.w((30,V),(425,V)); s.w((30,G),(425,G)); s.t(427,V-2,"+15 V"); s.t(427,G-2,"−15 V")
  s.isrc(100,177,"20 µA"); s.w((100,164),(100,160)); s.w((65,160),(135,160)); s.dot(100,160)
  s.bjt(65,144,-1,True,"Q1"); s.bjt(135,144,1,True,"Q2"); s.t(43,141.5,"in −","end"); s.t(157,141.5,"in +")
  s.w((65,128),(65,56)); s.w((135,128),(135,56)); s.bjt(65,40,1,name="Q3"); s.bjt(135,40,-1,name="Q4"); s.w((85,40),(115,40)); s.w((65,24),(65,G)); s.w((135,24),(135,G))
  s.w((65,66),(95,66),(95,40)); s.dot(65,66); s.dot(95,40)
  s.w((135,104),(190,104)); s.dot(135,104); s.bjt(210,104,-1,name="Q5"); s.w((210,120),(210,V)); s.w((210,88),(210,40),(250,40)); s.dot(210,40); s.res(210,26,True); s.w((210,40),(210,35)); s.w((210,17),(210,G)); s.t(199,24,"50 kΩ","end",z=6.4) 
  s.bjt(270,40,-1,name="Q6"); s.w((270,24),(270,G)); s.w((270,56),(270,164)); s.isrc(270,177,"0.5 mA",-1)
  s.dio(270,146); s.dio(270,122)
  s.w((183,104),(183,70),(236,70)); s.dot(183,104); s.cap(238,70,"30 pF"); s.w((240,70),(270,70)); s.dot(270,70)
  s.w((270,158),(330,158)); s.dot(270,158); s.bjt(350,158,-1,name="Q7"); s.w((350,174),(350,V))
  s.w((270,104),(330,104)); s.dot(270,104); s.bjt(350,104,-1,True,"Q8"); s.w((350,88),(350,G)); s.w((350,142),(350,120)); s.dot(350,131); s.w((350,131),(392,131)); s.t(396,128.5,"out",f="BB")
  return s.d
