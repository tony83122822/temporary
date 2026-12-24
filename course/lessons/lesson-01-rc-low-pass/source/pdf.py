import json
from PIL import Image as PI
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor as H
from reportlab.lib.styles import ParagraphStyle as PS
from reportlab.pdfbase import pdfmetrics; from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import *
D='/usr/share/fonts/truetype/liberation/Liberation'
for n,f in(('L','Sans-Regular'),('LB','Sans-Bold'),('LI','Sans-Italic'),('LM','Mono-Regular')): pdfmetrics.registerFont(TTFont(n,D+f+'.ttf'))
pdfmetrics.registerFontFamily('L',normal='L',bold='LB',italic='LI',boldItalic='LB')
ink=H('#191919'); bl=H('#1b64be')
b=PS('b',fontName='L',fontSize=10.5,leading=15.5,textColor=ink,spaceAfter=7)
h1=PS('h1',parent=b,fontName='LB',fontSize=22,leading=27,spaceAfter=3)
h2=PS('h2',parent=b,fontName='LB',fontSize=14.5,leading=19,spaceBefore=12,spaceAfter=6,keepWithNext=1)
h3=PS('h3',parent=b,fontName='LB',fontSize=11,spaceBefore=6,spaceAfter=3,keepWithNext=1)
sm=PS('sm',parent=b,fontSize=9,leading=12.5,textColor=H('#555555')); cell=PS('c',parent=b,fontSize=9.3,leading=12.5,spaceAfter=0); ch=PS('ch',parent=cell,fontName='LB')
W=A4[0]-44*mm-12
kn=PS('kn',parent=b,keepWithNext=1)
def P(t,s=b):
    t=t.replace('<super>','<super rise="4" size="7">').replace('<sub>','<sub rise="2" size="7">').replace('1 + ','1\u00a0+\u00a0').replace(' kHz','\u00a0kHz').replace(' MHz','\u00a0MHz')
    return Paragraph(t,kn if s is b and t.endswith(':') else s)
def img(f,w=None):
    x,y=PI.open(f).size; k=w or x*72/300; i=Image(f,k,k*y/x); i.hAlign='LEFT' if f.startswith('eq') else 'CENTER'; return i
def eq(n): return [img(f'eq_{n}.png'),Spacer(1,8)]
def tab(rows,ws):
    t=Table([[P(c,ch if i==0 else cell) for c in r] for i,r in enumerate(rows)],colWidths=[W*x for x in ws],repeatRows=1)
    t.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),('LINEBELOW',(0,0),(-1,0),.9,ink),('LINEBELOW',(0,1),(-1,-1),.4,H('#d5d5d5')),('LEFTPADDING',(0,0),(-1,-1),0),('TOPPADDING',(0,0),(-1,-1),4),('BOTTOMPADDING',(0,0),(-1,-1),4)])); return [t,Spacer(1,9)]
def steps(L): return [ListFlowable([ListItem(P(x,PS('s',parent=b,spaceAfter=3)),leftIndent=16) for x in L],bulletType='1',bulletFontName='L',bulletFontSize=10.5,leftIndent=16),Spacer(1,6)]
m=lambda s:f'<font name="LM" size="9">{s}</font>'
fc='f<sub>c</sub>'
K=json.load(open('links.json')); lk=lambda n,t:f'<link href="{K[n].replace("&","&amp;")}" color="#1b64be"><u>{t}</u></link>'
S=[P('RC low-pass filter',h1),P('Lesson 1. Beginner level. About 60 minutes.',sm),
P('A resistor and a capacitor make the simplest useful filter: slow signals pass and fast signals are reduced. The same two-part circuit cleans up a noisy sensor, sets the bandwidth of an amplifier and limits how fast a wire on a chip can switch.'),
P('After this lesson you can calculate the cutoff frequency of an RC filter, predict its response to a step, and check both predictions in a simulator. You need Ohm’s law and the idea that a capacitor stores charge.'),
P('1. The circuit',h2),img('sch.png',W*.52),Spacer(1,6),
P('The input drives R1. The output is the voltage across C1. All voltages are measured from ground, the symbol at the bottom.'),
P('2. How it works',h2),
P('<b>Think of a voltage divider whose lower part changes with frequency.</b> A capacitor needs time to charge. When the input changes slowly, C1 keeps up and the output follows the input. When the input changes quickly, C1 has no time to charge before the input reverses, so the output barely moves.'),
P('For a sine wave of frequency f, the capacitor has an impedance Z<sub>C</sub> that falls as frequency rises. Putting it into the voltage divider formula gives the gain H(f). The symbol j marks a 90° phase shift.')]
S+=eq('z')+[P(f'The <b>cutoff frequency</b> {fc} is where the resistance and the size of the capacitor’s impedance are equal:')]+eq('fc')+[P(f'Written with {fc}, the size and phase of the gain are:')]+eq('mag')
S+=[P(f'At f = {fc} the gain is 1/√2 = 0.707. In decibels that is 20 log<sub>10</sub>(0.707) = −3 dB, and the output lags the input by 45°. Far above {fc}, making the frequency 10 times higher makes the output 10 times smaller, which is a slope of −20 dB per decade.'),
P('<b>The same circuit seen in time.</b> If the input jumps from 0 to V<sub>step</sub>, the output climbs along a curve set by the time constant τ (tau):')]+eq('tau')+[P(f'The output reaches 63.2% of the step after one τ and 99.3% after five. The two views are linked by {fc} = 1/(2πτ): a filter with a low cutoff is also a slow filter.')]
S+=[P('3. Worked example',h2),P('Find the cutoff frequency and time constant for R = 1 kΩ and C = 100 nF. Convert to ohms and farads first. Forgetting this is the most common mistake.')]+eq('calc')+[
P('The time constant is τ = 1000 × 100×10<super>−9</super> = 100 µs. As a check, 1/(2π × 100 µs) gives 1.59 kHz again.'),
P('Now predict the output for a 1 V, 10 kHz sine wave. The ratio f/f<sub>c</sub> is 6.283, so the gain is 1/√(1 + 6.283<super>2</super>) = 0.157. The output is a 157 mV sine wave, or −16.1 dB.'),
P('4. Simulate it',h2),P('Start with circuitjs1, which runs in a browser and shows the charge moving. Then use LTspice, QSpice or ngspice to measure the full frequency response. You only need one of those three.'),
P('Files for this lesson',h3)]
S+=tab([['Program','Frequency test','Step test'],
['circuitjs1',m('rc_lowpass_sine_circuitjs.txt'),m('rc_lowpass_square_circuitjs.txt')],
['LTspice',m('rc_lowpass_ac.asc'),m('rc_lowpass_step.asc')],
['QSpice',m('rc_lowpass_ac.qsch'),m('rc_lowpass_step.qsch')],
['ngspice',m('rc_lowpass_ac_ngspice.cir'),m('rc_lowpass_step_ngspice.cir')],
['Text netlist (backup)',m('rc_lowpass_ac.cir'),m('rc_lowpass_step.cir')]],(.22,.39,.39))
S+=[P('A. circuitjs1, in the browser',h3)]+steps([
f'Open the {lk("sine","sine wave circuit")}. If the link does not load it, open the simulator, choose File, then Import From Text, and paste in the contents of the sine file.',
'Watch the two scope traces at the bottom. The first is the input and the second is the output. Wait for a few cycles and read the Max value printed on each trace.',
'Double-click the voltage source and change its frequency to 159.15 Hz, then to 15915 Hz. Note the output peak each time. At 159.15 Hz one cycle takes ten times longer, so give it time.',
f'Open the {lk("square","square wave circuit")} and look at the curved rise and fall of the output.'])
S+=[P('B. LTspice',h3)]+steps([
f'Open {m("rc_lowpass_ac.asc")} and click Run. The line {m(".ac dec 100 10 1Meg")} sweeps from 10 Hz to 1 MHz with 100 points per decade. LTspice reads a plain M as milli, so 1 MHz must be written 1Meg.',
f'Click the wire labelled {m("out")}. The solid line is gain in dB and the dashed line is phase.',
f'Click the trace name {m("V(out)")} above the plot to get a cursor. Move it to −3 dB and read the frequency.',
f'Open {m("rc_lowpass_step.asc")}, click Run, then click the {m("in")} and {m("out")} wires. Put the cursor at 0.1 ms and read the output voltage.'])
S+=[P('C. QSpice',h3)]+steps([
f'Open {m("rc_lowpass_ac.qsch")} and run it. Click the {m("out")} wire to plot it.',
'Find the frequency where the gain is −3 dB.',
f'Repeat with {m("rc_lowpass_step.qsch")}, plotting both {m("in")} and {m("out")}.',
f'If a schematic does not open, drag the matching {m(".cir")} file into the QSpice window, open it as a netlist and run that. It is the same circuit.'])
S+=[P('D. ngspice',h3)]+steps([
f'Open a terminal in the {m("circuits")} folder and type {m("ngspice rc_lowpass_ac_ngspice.cir")}. Two plot windows open: gain in dB and phase. Lesson 45 shows how to install ngspice.',
f'Type {m("quit")}, then run {m("rc_lowpass_step_ngspice.cir")} in the same way to see the step response.'])
S+=[P('5. What you should see',h2),KeepTogether([P('<b>Frequency response.</b> The gain is flat at 0 dB at low frequency, passes −3 dB at 1.59 kHz and then falls in a straight line.'),img('bode.png',W*.93),Spacer(1,6)]),
KeepTogether([P('<b>Step response.</b> The output rises quickly at first, then more slowly as the capacitor fills up.'),img('step.png',W*.93),Spacer(1,6)]),
P('Both plots are drawn from an ngspice simulation of the two .cir files. The table compares those results with the formulas.')]
S+=tab([['Quantity','Formula','Simulated'],['Cutoff frequency (−3 dB)','1591.5 Hz','1591.6 Hz'],['Gain at 1 kHz','−1.45 dB','−1.45 dB'],['Gain at 10 kHz','−16.07 dB','−16.07 dB'],['Gain at 100 kHz','−35.96 dB','−35.96 dB'],['Phase at 1591.5 Hz','−45.0°','−45.0°'],['Output after one τ, 1 V step','0.632 V','0.632 V'],['Output after five τ, 1 V step','0.993 V','0.993 V'],['Output peak, 1 V sine at 159.15 Hz','0.995 V','0.995 V'],['Output peak, 1 V sine at 1591.5 Hz','0.707 V','0.707 V'],['Output peak, 1 V sine at 15915 Hz','0.0995 V','0.0994 V']],(.5,.25,.25))
S+=[P('<b>If your result is different:</b> a cutoff 1000 times too high or low usually means a wrong unit suffix (n, u or m). An empty or flat plot often means you clicked the input wire. In the frequency test, the source must include '+m('AC 1')+'.'),
P('6. Exercises',h2),P('Calculate first, then change the values in the simulator to check. Answers are on the last page.')]
_ex=len(S)-2
S+=steps(['Change R1 to 10 kΩ and keep C1 at 100 nF. What is the new cutoff frequency?',
'Keep R1 at 1 kΩ. Which capacitor gives a cutoff near 10 kHz? Choose a standard value.',
'With the original values, what is the output peak for a 1 V sine wave at 5 kHz? Give the gain in dB too.',
'How long does the output take to go from 10% to 90% of a step? Show that this is about 0.35/f<sub>c</sub>.',
'Connect a 1 kΩ load from the output to ground. What happens to the low-frequency gain and to the cutoff?',
'On a chip, 100 nF is far too large to build. You can afford 1 pF. Which resistor gives a 1 MHz cutoff?'])
S[_ex:]=[KeepTogether(S[_ex:])]
S+=[P('Key points',h2),P(f'{fc} = 1/(2πRC). At {fc} the output is 0.707 of the input and lags by 45°. Above it the gain falls by 20 dB per decade. In time, the output covers 63% of a step in one time constant, τ = RC. A load on the output changes both the gain and the cutoff.')]
S+=[PageBreak(),P('Answers',h2)]+steps([
f'{fc} = 1/(2π × 10 000 × 100 nF) = <b>159 Hz</b>. Ten times the resistance gives a tenth of the cutoff.',
'C = 1/(2π × 1000 × 10 000) = 15.9 nF. The nearest common value is <b>15 nF</b>, which gives 10.6 kHz. If you have 16 nF, it gives 9.95 kHz.',
'f/f<sub>c</sub> = 3.142, so the gain is 1/√(1 + 9.87) = 0.303. The output peak is <b>303 mV</b>, or <b>−10.4 dB</b>.',
'The output reaches 10% at 0.105τ and 90% at 2.303τ. The difference is 2.197τ = <b>220 µs</b>. Because τ = 1/(2πf<sub>c</sub>), 2.197τ = 0.35/f<sub>c</sub>.',
'At low frequency, R1 and the load divide the input by two, so the gain is <b>0.5 (−6 dB)</b>. The capacitor now sees both resistors in parallel, 500 Ω, so the cutoff doubles to <b>3.18 kHz</b>. Here the cutoff is 3 dB below the new low-frequency level, at about −9 dB.',
'R = 1/(2π × 1 MHz × 1 pF) = <b>159 kΩ</b>. A resistor that large also takes up chip area, which is why chip designers often build filters from transistors or switched capacitors instead.'])
S+=[P('How this lesson was checked',h2),P('The numbers in section 5 and the answers to all six exercises were checked in ngspice 42.'),
P('<b>LTspice 26.2:</b> both schematics and both .cir files ran in batch mode, without the window. Cutoff, gain, phase and step values match section 5. The clicks described in part B were not tried.'),
P('<b>circuitjs1:</b> both links load, and the output peaks at all three frequencies match section 5.'),
P('<b>QSpice:</b> not tested. The QSpice schematics have only been checked by a script, which found the same connections as the .cir files.')]
def foot(c,d):
    c.setFont('L',8.5); c.setFillColor(H('#666666')); c.drawString(22*mm+6,12*mm,'Lesson 1: RC low-pass filter'); c.drawRightString(A4[0]-22*mm-6,12*mm,str(d.page))
SimpleDocTemplate('/mnt/project-files/tutorials/lesson-01-rc-low-pass/lesson-01-rc-low-pass.pdf',pagesize=A4,leftMargin=22*mm,rightMargin=22*mm,topMargin=20*mm,bottomMargin=22*mm,title='Lesson 1: RC low-pass filter',author='').build(S,onFirstPage=foot,onLaterPages=foot)
