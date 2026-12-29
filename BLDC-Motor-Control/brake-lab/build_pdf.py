"""Build illustrated PDFs from Markdown using pandoc, ReportLab, PyMuPDF and Inkscape.
Requires Python lxml/reportlab/fitz/Pillow; no network. Run from any directory.
"""
from pathlib import Path
import subprocess, tempfile, html, re
import fitz
from lxml import html as LH
class Tag:
    def __init__(self,e): self.e=e; self.name=e.tag
    @property
    def children(self):
        if self.e.text: yield self.e.text
        for child in self.e:
            yield Tag(child)
            if child.tail: yield child.tail
    def get(self,k,d=None): return self.e.get(k,d)
    def __getitem__(self,k):return self.e.attrib[k]
    def find(self,q):
        x=self.e.find(".//"+q);return Tag(x) if x is not None else None
    def find_all(self,q,recursive=True):
        names=[q] if isinstance(q,str) else q
        return [Tag(x) for x in (self.e.iterdescendants() if recursive else self.e) if x.tag in names]
    def get_text(self):return self.e.text_content()
NavigableString=str
from PIL import Image as PILImage
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, KeepTogether
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
R=Path(__file__).resolve().parents[2]
FILES=[
(R/'BLDC-Motor-Control/28.md',R/'BLDC-Motor-Control/28.pdf'),
(R/'BLDC-Motor-Control/29.md',R/'BLDC-Motor-Control/29.pdf'),
(R/'BLDC-Motor-Control/30.md',R/'BLDC-Motor-Control/30.pdf'),
(R/'BLDC-Motor-Control/brake-lab/shopping-guide.md',R/'BLDC-Motor-Control/brake-lab/shopping-guide.pdf'),
(R/'course/lessons/lesson-51-bldc-brake-chopper/README.md',R/'course/lessons/lesson-51-bldc-brake-chopper/lesson-51-bldc-brake-chopper.pdf'),
]
FILES.append((R/'BLDC-Motor-Control/brake-lab/master-plan.md',R/'BLDC-Motor-Control/brake-lab/master-plan.pdf'))
if '--master-only' in __import__('sys').argv: FILES=FILES[-1:]
W=A4[0]-84
def style(name,size=10,leading=15,col='#233b4b',before=0,after=5,**kw):
    return ParagraphStyle(name,fontName='CJK',fontSize=size,leading=leading,textColor=colors.HexColor(col),spaceBefore=before,spaceAfter=after,wordWrap='CJK',**kw)
with tempfile.TemporaryDirectory() as td:
    tmp=Path(td); font=tmp/'cjk.ttf';font.write_bytes(fitz.Font("cjk").buffer)
    pdfmetrics.registerFont(TTFont('CJK',str(font)))
    from fontTools.ttLib import TTFont as FT
    cmap=FT(font).getBestCmap()
    def safe(s):
        s=s.replace('−','-').replace('µ','μ').replace('–','-').replace('—','-')
        return html.escape(''.join(ch if ord(ch) in cmap or ch in '\n\t' else '?' for ch in s))
    normal=style('normal'); title=style('title',22,30,'#124a60',0,16,keepWithNext=True)
    h2=style('h2',15,21,'#167777',11,7,keepWithNext=True)
    h3=style('h3',12,17,'#167777',8,5,keepWithNext=True)
    cell=style('cell',8.5,12,'#233b4b',0,0)
    head=style('head',8.5,12,'#103d4c',0,0)
    cap=style('caption',9,12,'#536c78',0,8,alignment=1)
    mono=style('code',8,11,'#233b4b',4,7,backColor=colors.HexColor('#eaf1f4'))
    def inline(n):
        if isinstance(n,NavigableString):return safe(str(n))
        if not isinstance(n,Tag):return ''
        body=''.join(inline(c) for c in n.children)
        if n.name=='a':
            href=n.get('href','')
            # Local references remain as labels; external links retain actual URL.
            return f'<a href="{html.escape(href,quote=True)}" color="#135f84">{body}</a>' if href.startswith(('https:','http:')) else f'<font color="#135f84">{body}</font>'
        if n.name in ('strong','b'): return f'<font color="#075d68">{body}</font>'
        if n.name=='br':return '<br/>'
        return body
    def para(n,st=normal):return Paragraph(inline(n),st)
    def footer(c,d):
        c.setStrokeColor(colors.HexColor('#a8c6c8'));c.line(42,35,A4[0]-42,35);c.setFont('CJK',8);c.setFillColor(colors.HexColor('#536c78'));c.drawString(42,22,'MCU / BLDC 研究教材  |  2026-12-29  |  設計候選，未放行實機');c.drawRightString(A4[0]-42,22,str(d.page))
    for md,pdf in FILES:
        body=subprocess.check_output(['pandoc','-f','markdown','-t','html5',str(md)],text=True)
        soup=Tag(LH.fragment_fromstring(body,create_parent='div')); story=[]
        def imageflow(n):
            src=md.parent/n['src']; dst=tmp/(src.stem+'_'+str(len(story))+'.png')
            subprocess.run(['inkscape',str(src),'--export-filename='+str(dst),'--export-width=1550'],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            with PILImage.open(dst) as im:iw,ih=im.size
            scale=min(W/iw,285/ih); im=Image(str(dst),width=iw*scale,height=ih*scale)
            group=[im,Paragraph(safe(n.get('alt','')),cap)]
            if story and isinstance(story[-1],Paragraph) and story[-1].style in (h2,h3):group.insert(0,story.pop())
            story.append(KeepTogether(group))
        for n in soup.children:
            if not isinstance(n,Tag):continue
            if n.name in ('h1','h2','h3','h4'):story.append(para(n,{'h1':title,'h2':h2,'h3':h3,'h4':h3}[n.name]))
            elif n.name=='figure' or n.name=='p' and n.find('img'):
                imageflow(n.find('img'))
            elif n.name in ('ul','ol'):
                for i,li in enumerate(n.find_all('li',recursive=False)):
                    story.append(Paragraph((str(i+1)+'. ' if n.name=='ol' else '• ')+inline(li), normal))
            elif n.name=='table':
                rows=[]; header=bool(n.find('thead'))
                for tr in n.find_all('tr'):
                    rows.append([para(x,head if x.name=='th' else cell) for x in tr.find_all(['th','td'],recursive=False)])
                cols=len(rows[0]); ratios={2:[.32,.68],3:[.18,.33,.49],4:[.18,.22,.25,.35],5:[.17,.25,.11,.12,.35],6:[.16,.22,.1,.12,.14,.26]}.get(cols,[1/cols]*cols)
                t=Table(rows,colWidths=[W*x/sum(ratios) for x in ratios],repeatRows=int(header),hAlign='LEFT')
                t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#d8e8eb')),('VALIGN',(0,0),(-1,-1),'TOP'),('LINEBELOW',(0,0),(-1,-1),.3,colors.HexColor('#c4d4d9')),('LEFTPADDING',(0,0),(-1,-1),5),('RIGHTPADDING',(0,0),(-1,-1),5),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5)]))
                story.extend([t,Spacer(1,8)])
            elif n.name=='pre':
                # Preserve all lines; use embedded CJK font, not a non-CJK monospace.
                for l in n.get_text().splitlines():story.append(Paragraph(safe(l).replace(' ','&nbsp;') or '&nbsp;',mono))
            else: story.append(para(n))
        d=SimpleDocTemplate(str(pdf),pagesize=A4,leftMargin=42,rightMargin=42,topMargin=43,bottomMargin=44,title=md.stem)
        d.build(story,onFirstPage=footer,onLaterPages=footer); print(pdf.name,pdf.stat().st_size)
