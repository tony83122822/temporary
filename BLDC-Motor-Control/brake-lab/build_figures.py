"""Regenerate engineering illustrations, not photos or a certified wiring layout."""
from pathlib import Path
import html
P=Path(__file__).parent/'figures'
P.mkdir(exist_ok=True)
def fig(name,title,sub,items,w=920,h=430):
    with (P/(name+'.svg')).open('w') as f:
        f.write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}"><rect width="100%" height="100%" fill="#f6f8fa"/><g font-family="Noto Sans CJK TC, sans-serif" fill="#20384a"><text x="30" y="38" font-size="23" font-weight="bold">{title}</text><text x="30" y="65" font-size="15">{sub}</text>'+''.join(items)+'</g></svg>')
def line(x,y,X,Y,c='#335569',sw=2,dash=''):
    return f'<path d="M{x} {y} L{X} {Y}" stroke="{c}" stroke-width="{sw}" {("stroke-dasharray="+chr(34)+dash+chr(34)) if dash else ""} fill="none"/>'
def box(x,y,w,h,label,sub='',c='#236b82'):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="7" stroke="{c}" stroke-width="2" fill="white"/><text x="{x+w/2}" y="{y+h/2-2}" text-anchor="middle" font-size="17" font-weight="bold">{html.escape(label)}</text><text x="{x+w/2}" y="{y+h/2+19}" text-anchor="middle" font-size="13">{html.escape(sub)}</text>'
def txt(x,y,s,size=15,c='#20384a'):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{c}">{html.escape(s)}</text>'
# block topology
a=[box(28,88,188,57,'限流 DC PSU','F_IN + reverse block'),line(216,116,875,116,'#b23637',4),line(60,333,875,333,'#334155',4),txt(811,105,'DC+'),txt(810,352,'DC−')]
for x,n,lab in [(270,'Cbus','bleeder'),(470,'RA + QA','支路 A'),(650,'RB + QB','支路 B'),(815,'三相橋','BLDC')]:
    a += [line(x,116,x,151,'#b23637',3),box(x-65,151,130,65,n,lab),line(x,216,x,333,'#334155',3)]
for x,n in [(470,'比較器 A'),(650,'比較器 B')]:
    a += [box(x-70,250,140,54,n,'獨立局部供電','#14806d'),line(x-70,277,x-82,277,'#14806d',2,'5 4'),line(x-82,277,x-82,184,'#14806d',2,'5 4'),line(x-82,184,x-65,184,'#14806d',2,'5 4')]
a+=[line(60,333,60,145),box(30,370,860,45,'獨立 OVP / OCP → 主橋硬體 Trip',''),txt(30,237,'不接 LiPo；先無馬達台架',14)]
fig('architecture','DC-link 雙支路卸能','紅線：母線正端；深色：回流；綠虛線：獨立控制命令（概念圖）。',a,h=435)
# comparator schematic
a=[box(25,95,150,60,'V_SENSE','合成電壓'),line(175,125,240,125),box(240,95,145,60,'RT 42.2k','B: 44.5k'),line(385,125,455,125),line(455,125,455,225),box(388,225,134,55,'RB 10k','到 SGND'),line(455,280,455,330),txt(430,350,'SGND'),line(455,125,540,125),box(540,95,160,130,'LM393','IN+ 3 / IN− 2'),line(700,125,875,125),txt(800,112,'OUT 1'),box(730,180,145,54,'RF 523k','遲滯回授'),line(805,125,805,180),line(805,234,805,305),line(805,305,455,305),line(455,305,455,280), # corrected feedback separate routed below, not gnd
]
# redo routing so feedback reaches sense not ground
a=a[:-3]+[line(805,234,805,290,'#14806d'),line(805,290,490,290,'#14806d'),line(490,290,490,125,'#14806d')]
# avoid crossing RB ground line by crossing at x490, no junction. ref supply and pullup
a += [box(540,245,160,55,'REF 2.5V','5V 10k/10k'),line(620,245,620,225),box(730,80,105,32,'4.7k',''),line(782,112,782,125),txt(740,74,'5V'),txt(550,365,'VCC 8 / GND 4；去耦靠近 IC',15),txt(30,395,'輸出只接經驗證的低能量介面，圖為功能接線；非 PCB 佈局。',14)]
fig('comparator','比較器遲滯前端：A 支路','同一功能電路對應第 29 章端點表；5V/REF 誤差和開集極負載需量測。',a,h=422)
# wiring separated
a=[box(30,95,180,63,'DC PSU / F_IN','短紅黑配線'),box(355,95,185,63,'DC-link 星點','端子 / Cbus'),box(710,95,180,63,'RA / QA','短功率回路'),line(210,112,355,112,'#b23637',6),line(210,142,355,142,'#263d47',6),line(540,112,710,112,'#b23637',6),line(540,142,710,142,'#263d47',6),txt(220,91,'18 AWG 候選',14),txt(549,91,'18/20 AWG 候選',14),box(355,240,185,65,'比較器 / MCU','FR4 控制板'),line(430,158,430,240,'#14806d',2,'5 4'),line(450,158,450,240,'#14806d',2,'5 4'),txt(465,205,'24/26 AWG Kelvin',14),line(540,272,800,272,'#14806d',2,'5 4'),line(800,272,800,158,'#14806d',2,'5 4'),txt(590,260,'控制命令 / 參考地',14),box(30,350,860,54,'功率線不走洞洞板細焊盤、麵包板或杜邦線','線徑需按電流、熱、壓降及端子最低額定確認。','#b23637')]
fig('wiring','功率與訊號線分離','短、成對、標色；量測由母線端子 Kelvin 取樣，不以訊號線承載電流。',a,h=430)
a=[]
for i,(lab,sub) in enumerate([('S0','斷電確認'),('S1','比較器慢掃'),('S2','5V 限流開關'),('S3','無馬達斬波'),('S4','故障邏輯'),('S5','硬體 Trip')]):
    x=25+(i%3)*300;y=95+(i//3)*115
    a += [box(x,y,270,78,lab,sub)]
    if i%3<2:a += [line(x+270,y+39,x+300,y+39)]
a += [box(25,345,870,55,'S6：實機尚未放行','任一關卡失敗即停止；電池、主動煞車、帶槳另案。','#b23637')]
fig('stages','焊接完成後的驗證順序','每步記錄電壓、電流、溫度、故障及實測門檻；不短接或拔帶電接頭。',a)
a=[box(30,95,220,65,'限流 DC 電源','保險絲 / 額定'),box(350,95,220,65,'線圈 / 低側開關','續流二極體'),box(670,95,220,65,'ACS712 / NTC','電流＋線圈溫度'),line(250,128,350,128),line(570,128,670,128),box(30,240,220,65,'MCU PWM','峰值 / 保持'),box(350,240,220,65,'光耦 / HX711','位置 / 吸力'),box(670,240,220,65,'資料紀錄','電流、力、時間'),line(140,240,140,160,'#14806d'),line(460,160,460,240,'#14806d'),line(780,160,780,240,'#14806d'),line(570,273,670,273,'#14806d'),txt(30,365,'保持機構固定、遠離手指；不接 BLDC 母線，不用高速自製碼盤。')]
fig('solenoid','電磁鐵獨立試驗台','區分電流控制和機械量測；不是 BLDC 的再生能量吸收器。',a,h=390)
