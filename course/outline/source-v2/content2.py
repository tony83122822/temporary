from old import R,C,L,Q,S as O
R=dict(R)
R["FSD"]=("Fiore, Semiconductor Devices","https://open.umn.edu/opentextbooks/textbooks/573","CC BY-NC-SA")
R["FOA"]=("Fiore, Operational Amplifiers","https://open.umn.edu/opentextbooks/textbooks/574","CC BY-NC-SA")
R["ADI"]=("Analog Devices, Electronics course text","https://wiki.analog.com/university/courses/electronics/text/electronics-toc?do=admin","Free for non-commercial teaching, keep the attribution")
old={l[0]:l for s in O for l in s[2]}
def mv(n,k,pre,**kw):
    l=list(old[k]); l[0]=n; l[3]=pre
    for a,v in kw.items(): l[{"t":1,"s":2,"aim":4,"b":5,"m":6,"r":7,"rd":8}[a]]=v
    return tuple(l)
S=[
("1. Warm-up","You know basic electronics, so these three are mainly about the tools. Skip any you can already predict.",[
 mv(1,2,"none"),
 mv(2,3,"1",t="RLC circuit in LTspice"),
 mv(3,5,"1"),
]),
("2. MOSFET and BJT amplifiers, side by side","Each job is done with both kinds of transistor, so you see what is common and what differs.",[
 mv(4,6,"2",m="Drain current, transconductance g<sub>m</sub> and output conductance g<sub>ds</sub>, read from the slopes."),
 (5,"BJT curves",L,"4","See the exponential law, current gain and Early effect, and compare with the MOSFET.",
  "One NPN. Sweep V<sub>BE</sub> at V<sub>CE</sub> = 2.5 V, then sweep V<sub>CE</sub> with 1 µA into the base.",
  "Collector current at V<sub>BE</sub> = 0.65 V and 0.71 V, then g<sub>m</sub> and g<sub>m</sub>/I. Compare with 1/V<sub>T</sub> = 38.7 per volt.",
  "8.4 µA and 85 µA: about 10 times per 60 mV. g<sub>m</sub>/I = 38.7 per volt. The lesson 4 MOSFET manages only 4.",[("FSD","chapter 4")]),
 mv(6,7,"4",t="Common-source amplifier (MOSFET)",b="The lesson 4 NMOS, 20 kΩ load, 1.8 V supply, 0.70 V gate bias."),
 (7,"Common-emitter amplifier (BJT)",L,"5, 6","Get high gain from g<sub>m</sub> = I/V<sub>T</sub>, then trade some of it for predictability with an emitter resistor.",
  "NPN at about 0.5 mA with a 5 kΩ load on 5 V. Then add 500 Ω in the emitter.",
  "Gain of both versions. Compare with g<sub>m</sub>R<sub>C</sub> and with g<sub>m</sub>R<sub>C</sub>/(1 + g<sub>m</sub>R<sub>E</sub>).",
  "92 without the resistor, 9.0 with it. By hand: 92 and 9.1.",[("FSD","chapter 7")]),
 mv(8,8,"6",b="Lesson 6 with a 10 kΩ source resistor, 100 fF on the output, and 100 fF from gate to drain.",r="12.9 MHz, against 52.6 MHz with the same capacitor to ground."),
 (9,"Source follower and emitter follower",L,"6, 7","Drive a load without losing signal, and see why an op amp needs this stage.",
  "NMOS 20 µm/1 µm at 100 µA, and an NPN at 0.5 mA fed through 10 kΩ and loaded with 10 kΩ.",
  "Level shift and gain of each. For the MOSFET, compare with g<sub>m</sub>/(g<sub>m</sub> + g<sub>mb</sub> + g<sub>ds</sub>).",
  "MOSFET 0.83, because of the body effect. BJT 0.99.",[("MUR","chapter 4"),("FSD","chapter 7")]),
 (10,"Cascode amplifier",L,"6, 9","Stack a second transistor to multiply gain without a second stage.",
  "Lesson 6 NMOS with a current-source load. Then add an identical NMOS on top with its gate at 1.1 V.",
  "Gain with one transistor, then with two.","112 (41 dB) with one, 14 000 (83 dB) with two.",[("JKU","cascode stage chapter"),("MUR","chapter 6")]),
]),
("3. Current mirrors","Mirrors set every bias current in an op amp, and also act as its loads.",[
 mv(11,10,"4, 6",t="MOSFET mirrors: simple and cascode"),
 (12,"BJT mirrors: simple, helper, Wilson, Widlar",L,"5, 11","Compare four ways to copy a current and learn what error each one fixes.",
  "Four mirrors, each fed 100 µA. The Widlar has 6 kΩ in its output emitter.",
  "Output current at 1.5 V and 4.5 V. The base-current error and the slope are separate faults.",
  "Simple: 99.7 to 103.4 µA. Helper: 100.2 to 103.9 µA. Wilson: 99.1 to 99.2 µA. Widlar: 9.9 to 10.0 µA.",[("ADI","chapter 11")]),
 (13,"Wide-swing cascode mirror",L,"10, 11","Keep cascode accuracy on a low supply, where the ordinary version runs out of room.",
  "Two 50 µA cascode mirrors on 1.8 V: ordinary, and wide-swing with a separate gate bias from a 2 µm device.",
  "Lowest output voltage at which the current is still within 1%.","0.72 V for the ordinary mirror, 0.40 V for the wide-swing one.",[("JKU","improved current mirrors chapter")]),
 mv(14,23,"11",t="Mismatch and Monte Carlo",b="The lesson 11 simple mirror with a random threshold difference: gauss(5m), 300 runs.",r="4.2% standard deviation over 300 runs. By hand: 4.2%."),
]),
("4. Inside the op amp","Build the op amp one block at a time, first with MOSFETs, then with BJTs. The diagrams on page 3 show where each block sits.",[
 (15,"Differential pair: BJT against MOSFET",L,"5, 11","See how the input stage steers a fixed current, and why its linear range is small.",
  "An NPN pair and an NMOS pair (20 µm/1 µm), each with a 100 µA tail current.",
  "g<sub>m</sub> at balance, and the input difference that steers 90% of the current to one side.",
  "BJT: 0.96 mS and 59 mV. MOSFET: 0.34 mS and 132 mV.",[("ADI","chapter 12"),("JKU","differential pair chapter")]),
 (16,"Current mirror as the load",L,"11, 15","Understand the step that turns two half-signals into one full signal at high gain.",
  "The same NMOS pair twice at 48 µA: once with 32 kΩ resistors, once with a PMOS mirror.",
  "Gain to a single output in each case.","6.2 with resistors, 94 with the mirror.",[("MUR","chapter 6"),("JKU","5-transistor OTA chapter")]),
 mv(17,19,"10, 16",b="Lesson 16 with a real tail transistor, 50 µA bias and a 2 pF load."),
 mv(18,20,"3, 8"),
 mv(19,21,"9, 17, 18",t="Two-stage CMOS op amp",b="Lesson 17 plus an 80 µm/1 µm PMOS stage, 2 pF Miller capacitor with 1.5 kΩ in series, 2 pF load.",r="74 dB, 29 MHz and 60°. With 1 pF: 43 MHz but only 35°."),
 (20,"Testing an op amp: slew rate, CMRR, PSRR",L,"19","Measure what a datasheet lists, and link each number to a transistor.",
  "The lesson 19 op amp as a buffer with a 0.4 V step, then two open-loop tests.",
  "Slew rate against tail current divided by Miller capacitor. Then rejection of common-mode and supply signals.",
  "21 V/µs, against 24 by hand. CMRR 83 dB and PSRR 80 dB at 10 Hz.",[("FOA","chapter 5"),("JKU","")]),
 (21,"Output stage: class B and class AB",L,"9","Drive a real load, and remove crossover distortion with a little bias current.",
  "NPN and PNP followers on ±5 V into 1 kΩ, 1 V sine at 1 kHz. Then add two diode-connected BJTs and 0.5 mA.",
  "Output peak and total harmonic distortion with .four.","Class B: 0.33 V peak, 47% distortion. Class AB: 0.99 V and 0.004%.",[("FSD","chapter 9"),("ADI","chapter 9")]),
 (22,"BJT op amp, in the style of the 741",L,"7, 12, 15, 18, 21","Trace a signal through a complete classic op amp and explain every part of it.",
  "The 10-transistor op amp on page 3: ±15 V, 20 µA tail current, 30 pF Miller capacitor.",
  "DC gain, unity-gain frequency, phase margin and slew rate. Compare with g<sub>m</sub>/(2πC<sub>C</sub>) and I/C<sub>C</sub>.",
  "119 dB, 2.0 MHz, 85° and 0.65 V/µs. By hand: 2.1 MHz and 0.67 V/µs.",[("FOA","chapter 2"),("ADI","chapters 10 to 12")]),
 (23,"Folded-cascode op amp",L,"10, 13, 17","Reach two-stage gain in one stage, which is how many modern chips do it.",
  "PMOS input pair, NMOS cascodes and a wide-swing PMOS mirror, 1.8 V and 2 pF load.",
  "DC gain, unity-gain frequency and phase margin. Then change the load capacitor and compare with lesson 19.",
  "81 dB, 31 MHz and 72°, with no Miller capacitor.",[("JKU","OTA chapters")]),
 mv(24,22,"8"),
]),
("5. References and supplies","Two complete analog blocks that use everything so far.",[
 mv(25,25,"5, 12, 18"),
 mv(26,26,"18, 19, 25",r="1.2025 V before, dipping to 1.192 V, settling at 1.2022 V."),
]),
("6. Digital circuits","Shorter than the analog part: enough to build and drive data converters.",[
 mv(27,12,"4",b="NMOS 2 µm/1 µm and PMOS 5.67 µm/1 µm at 1.8 V. The ratio cancels the weaker PMOS."),
 mv(28,11,"27"),
 mv(29,13,"27",b="Five lesson 27 inverters in a loop, 10 fF extra on each node.",aim="Measure gate delay and power, and learn the QSPICE program before lesson 34.",r="3.6 ns, 0.36 ns per stage and 0.17 mA."),
 mv(30,24,"14, 29",b="The lesson 29 oscillator at two extremes. Slow: thresholds 50 mV higher, Kp 12% lower, 1.62 V, 125 °C. Fast: the opposite, 1.98 V, -40 °C.",r="142, 279 and 534 MHz: a spread of 3.8 times."),
 mv(31,14,"28"), mv(32,15,"28"), mv(33,16,"31, 32"),
 mv(34,17,"29, 33",b="The 8-bit PWM in <i>34_pwm.v</i> as a QSPICE DLL block, followed by an RC filter.",r="High for 64, 128 and 192 of 256 clocks (Verilog simulator only)."),
 mv(35,18,"27, 32",r="Peaks at 0.27 V, well under the switching point, so the bit survives."),
]),
("7. Mixed-signal circuits","Moving between voltages and numbers.",[
 mv(36,27,"3, 28"), mv(37,28,"1, 36"),
 mv(38,29,"15, 27",r="169, 226 and 282 ps: about 57 ps more for each 10 times smaller."),
 mv(39,30,"3, 31"), mv(40,31,"31, 38"),
 mv(41,32,"34, 39, 40",b="The 8-bit logic in <i>41_sar.v</i> as a DLL block, with an ideal DAC and comparator, 1.8 V reference."),
 mv(42,33,"24, 36, 40"), mv(43,34,"18, 29, 33"),
]),
("8. Capstone","Put the pieces together.",[
 mv(44,35,"19, 30, 36, 38, 41",b="Lesson 41 with the ideal comparator replaced by lesson 38, a transistor sampling switch, a capacitor DAC, and an op amp buffer from lesson 19 or 23."),
]),
]
n=[l[0] for s in S for l in s[2]]; assert n==list(range(1,45))
for s in S:
  for l in s[2]:
    if l[3]!="none":
      for q in l[3].split(", "): assert int(q)<l[0],(l[0],q)
