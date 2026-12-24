import os,urllib.parse,json
O='/mnt/project-files/lesson-01-rc-low-pass/circuits/'
AC=('AC 1','.ac dec 100 10 1Meg','ac'); ST=('PULSE(0 1 0 1u 1u 1m 2m)','.tran 1u 4m 0 1u','step')
for val,dirv,n in (AC,ST):
    title='RC low-pass filter, '+('frequency response' if n=='ac' else 'step response')
    asc=f'''Version 4
SHEET 1 880 680
WIRE 208 112 96 112
WIRE 384 112 288 112
WIRE 96 160 96 112
WIRE 384 144 384 112
WIRE 96 272 96 240
WIRE 384 272 384 208
WIRE 384 272 96 272
FLAG 96 272 0
FLAG 96 112 in
FLAG 384 112 out
SYMBOL voltage 96 144 R0
SYMATTR InstName V1
SYMATTR Value {val}
SYMBOL res 304 96 R90
WINDOW 0 0 56 VBottom 2
WINDOW 3 32 56 VTop 2
SYMATTR InstName R1
SYMATTR Value 1k
SYMBOL cap 368 144 R0
SYMATTR InstName C1
SYMATTR Value 100n
TEXT 96 328 Left 2 !{dirv}
TEXT 96 40 Left 2 ;{title}
'''
    open(O+f'rc_lowpass_{n}.asc','w',newline='\r\n').write(asc)
    open(O+f'rc_lowpass_{n}.cir','w',newline='\r\n').write(f'''* {title}: R1 = 1k, C1 = 100n
V1 in 0 {val}
R1 in out 1k
C1 out 0 100n
{dirv}
.end
''')
    c='0x1000000 -1 -1'
    def comp(x,y,rot,sym,desc,prims,ref,v,tp,pins):
        s=f'  «component ({x},{y}) {rot} 0\n    «symbol {sym}\n      «type: {sym}»\n      «description: {desc}»\n      «shorted pins: false»\n'
        for p in prims: s+=f'      «{p}»\n'
        s+=f'      «text {tp[0]} 0 {c} "{ref}"»\n      «text {tp[1]} 0 {c} "{v}"»\n'
        s+=f'      «pin (0,200) (0,0) 1 0 0 0x0 -1 "{pins[0]}"»\n      «pin (0,-200) (0,0) 1 0 0 0x0 -1 "{pins[1]}"»\n    »\n  »\n'
        return s
    f='0x1000000 0x3000000 -1 0 -1'
    q='«schematic\n'
    q+=comp(0,0,0,'V','Independent Voltage Source',[f'line (0,-130) (0,-200) 0 0 {c}',f'line (0,200) (0,130) 0 0 {c}',f'rect (-25,77) (25,73) 0 0 0 {f}',f'rect (-2,50) (2,100) 0 0 0 {f}',f'rect (-25,-73) (25,-77) 0 0 0 {f}','ellipse (-130,130) (130,-130) 0 0 0 0x1000000 0x1000000 -1 -1'],'V1',val,('(100,150) 1 7','(100,-150) 1 7'),'+-')
    q+=comp(800,400,2,'R','Resistor(USA Style Symbol)',[f'line (0,200) (0,180) 0 0 {c}',f'line (0,-180) (0,-200) 0 0 {c}',f'zigzag (-80,180) (80,-180) 0 0 0 {c}'],'R1','1k',('(100,150) 1 7','(100,-150) 1 7'),'12')
    q+=comp(1600,0,0,'C','Capacitor',[f'line (0,200) (0,40) 0 0 {c}',f'line (0,-40) (0,-200) 0 0 {c}',f'rect (-130,-40) (130,-30) 0 0 0 {f}',f'rect (-130,30) (130,40) 0 0 0 {f}'],'C1','100n',('(150,100) 1 7','(150,-100) 1 7'),'+-')
    for a,b,nn in (((0,200),(0,400),'in'),((0,400),(600,400),'in'),((1000,400),(1600,400),'out'),((1600,400),(1600,200),'out'),((0,-200),(0,-400),'GND'),((1600,-200),(1600,-400),'GND'),((0,-400),(1600,-400),'GND')):
        q+=f'  «wire ({a[0]},{a[1]}) ({b[0]},{b[1]}) "{nn}"»\n'
    q+='  «net (0,-400) 1 13 0 "GND"»\n  «net (0,400) 1 14 0 "in"»\n  «net (1600,400) 1 14 0 "out"»\n'
    for p in ((0,400),(1600,400),(0,-400),(1600,-400)): pass
    q+=f'  «text (0,-900) 1 7 0 {c} "ï»¿{dirv}"»\n  «text (0,900) 1 7 1 {c} "{title}"»\n»\n'
    open(O+f'rc_lowpass_{n}.qsch','w',encoding='cp1252',newline='\r\n').write('ÿØÿÛ'+q)
links={}
for n,src,sp in (('sine','1 1591.5 1 0 0 0.5',8),('square','2 500 0.5 0.5 0 0.5',16)):
    t=f'''$ 1 0.000001 10.20027730826997 50 5 50 5e-11
v 96 272 96 144 0 {src}
r 96 144 320 144 0 1000
c 320 144 320 272 0 1e-7 0
w 96 272 320 272 0
g 96 272 96 304 0 0
O 320 144 416 144 0 0
o 0 {sp} 0 2 2 0.1 0
o 2 {sp} 0 2 2 0.1 0
'''
    open(O+f'rc_lowpass_{n}_circuitjs.txt','w').write(t)
    links[n]='https://www.falstad.com/circuit/circuitjs.html?cct='+urllib.parse.quote_plus(t)
json.dump(links,open('links.json','w'))
