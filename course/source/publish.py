"""Rebuild the collected course book and the zip of all circuit files from the finished lessons."""
import glob,os,re,zipfile,sys
from tpl import *; from pypdf import PdfReader,PdfWriter
sys.path.insert(0,"/mnt/project-files/course-outline/source-v2"); from content2 import S as OUT
OUT=OUT+[("9. More simulation tools","",[(45,"ngspice: a second simulator"),(46,"A first C++ block in QSPICE"),(47,"Time steps in mixed-mode simulation"),(48,"A SAR ADC with C++ logic"),(49,"A digital buck converter controller"),(50,"Mixed-mode simulation in ngspice")])]
def main():
    ready={int(re.search(r"lesson-(\d+)",d)[1]):d for d in glob.glob(T+"/lesson-*") if glob.glob(d+"/*.pdf")}
    pdfs={n:sorted(glob.glob(d+"/lesson-*.pdf"))[0] for n,d in ready.items()}
    pg={n:len(PdfReader(p).pages) for n,p in pdfs.items()}
    def sim(n):
        f=" ".join(os.listdir(ready[n]+"/circuits")); s=[k for k,q in (("Verilog",".v"),("QSPICE C++","qhost.h"),("C++","sar_logic.cpp"),("circuitjs1","circuitjs.txt"),("LTspice",".asc"),("ngspice","_ngspice.cir")) if re.search(re.escape(q)+r"( |$)",f)]
        if n in(45,50): s=["ngspice"]+s
        return ", ".join(s)
    def cover(start):
        rows=[["","Lesson","Simulator","Page"]]; at=start+1; out=[P("Analog and mixed-signal chip design",h1),P(f"Collected lessons: {len(ready)} of 50 ready.",sm)]
        for t,_,ls in OUT:
            rows.append(["",f"<b>{t.split('. ')[1]}</b>","",""])
            for l in ls:
                n=l[0]; ok=n in ready
                rows.append([str(n),l[1] if ok else f'<font color="#999999">{l[1]}</font>',sim(n) if ok else f'<font color="#999999">{l[2]}</font>',str(at) if ok else '<font color="#999999">not yet</font>'])
                if ok: at+=pg[n]
        tt=Table([[Paragraph(c,PS("q",parent=cell,fontSize=8.8,leading=10.6)) for c in r] for r in rows],colWidths=[W*.06,W*.56,W*.26,W*.12],repeatRows=1)
        tt.setStyle(TableStyle([("LINEBELOW",(0,0),(-1,0),.9,ink),("LINEBELOW",(0,1),(-1,-1),.3,H("#dddddd")),("LEFTPADDING",(0,0),(-1,-1),0),("TOPPADDING",(0,0),(-1,-1),1.6),("BOTTOMPADDING",(0,0),(-1,-1),2.2)]))
        fn=TMP+"/cover.pdf"; SimpleDocTemplate(fn,pagesize=A4,leftMargin=22*mm,rightMargin=22*mm,topMargin=18*mm,bottomMargin=16*mm).build(out+[tt]); return fn
    fn=cover(1); k=len(PdfReader(fn).pages)
    if k>1: fn=cover(k)
    w=PdfWriter(); w.append(fn,import_outline=False)
    for n in sorted(pdfs): a=len(w.pages); w.append(pdfs[n],import_outline=False); w.add_outline_item(f"{n}. "+next(l[1] for s in OUT for l in s[2] if l[0]==n),a)
    w.write(T+"/course-book.pdf")
    z=zipfile.ZipFile(T+"/all-circuits.zip","w",8)
    for n,d in sorted(ready.items()):
        for f in sorted(glob.glob(d+"/circuits/*")): z.write(f,os.path.basename(d)+"/"+os.path.basename(f))
    print("ready",sorted(ready),"book pages",len(w.pages),"files",len(z.namelist())); z.close()
main()
