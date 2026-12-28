# Lesson 51 — BLDC DC-link brake chopper / 直流母線回生卸能

Application supplement to the 50-lesson course; 90–120 minutes. Prerequisites: lessons 2 (RLC), 4 (MOSFET), 18 (feedback), 25 (reference), 45 (ngspice), 47 and 49 (mixed-mode control).

**Synthetic circuit only. No battery or motor connection.** See [BLDC Ch28](../../../BLDC-Motor-Control/28.md), [assembly manual Ch29](../../../BLDC-Motor-Control/29.md), and [procurement](../../../BLDC-Motor-Control/brake-lab/procurement.md).

## 1. Learn the circuit

The bus capacitor accepts current from a synthetic motor regeneration source, positive into BUS. A reverse diode isolates a 10.5 V notional upstream source. Each branch uses a 10 ohm resistor, a 0 V current sensor, and a generic voltage-controlled switch of 50 milliohm on-resistance. Switches have independent nominal thresholds; the primary turns on at 13.2 V/off at 12.8 V, backup 13.8/13.4 V. A first-order sensing lag stands in for comparator response, with no claim of actual delay. The bus capacitor is initialized to 12 V (UIC), not charged from a battery. A 10k bleeder and 30 milliohm ESR are modeled.

```text
                        Iregen -->
   Vps --|>|--- BUS -----+----------+----------+
                         |          |          |
                       ESR          RA         RB
                         |          |          |
                      Cbus          SA         SB
                         |          |          |
   GND ------------------+----------+----------+
                 SA and SB controlled by independently filtered BUS.
```

There is no motor torque or phase current calculation. A finite pulse is a deliberately controllable test, not a full BLDC model. The ideal switch is intentionally distinct from the manufacturer-specific MOS module; driver and switch dynamics, temperature, parasitic diode spikes, bus power supply loss, EMI and threshold tolerance remain to be modeled.

## 2. Predict, then simulate

C*dV/dt = Iregen − V/R (when on), or Iregen (ideal open). The capacitor energy window 12→13 V with C=1000uF is 12.5 mJ. A 0.5 A pulse for 20 ms transfers 10 mC; with no sink expect +10 V. A 2 A pulse exceeds one 10 ohm branch at 13 V (~1.3 A), two can carry ~2.6 A. A 4 A pulse exceeds both.

The separate `schmitt_frontend` deck demonstrates a comparator with positive feedback: RT=42.2k, RB=10k, RF=523k, REF=2.5 V, output 0–5 V. Model uses a smooth B-source plus RC, not an LM393 transistor model. From nodal KCL, Vth=Vref*(1+RT/RB+RT/RF)-Vout*RT/RF. Predict ~13.25/12.85 V. Substituting RT=44.5k produces ~13.84/13.41 V. Real open-collector output high depends on pullup and load; reference tolerance and physical common mode must be verified separately.

## 3. Reuse the existing toolchain

The generator [source/lesson51.py](../../source/lesson51.py) uses portable relative paths instead of cloud-specific paths. Plain .cir and _ngspice.cir are generated from a single source, currently identical; their common SPICE primitives avoid lesson 45 conversion pitfalls. No new vendor model or platform dependency. Existing 50 lesson files, book and ZIP are left intact. This supplement is Markdown plus standalone netlists (no .asc/.qsch GUI schematic claimed).

- ngspice (Windows or WSL as in lesson 45): in circuits, `ngspice single_05a_ngspice.cir`, then `run`, `plot v(bus) v(sa) v(sb)`, `plot i(vma) i(vmb)`. For each scenario change the filename; `schmitt_frontend_ngspice.cir` plots `v(bus) v(out) v(sense)`.
- LTspice Windows: open generic .cir as netlist and Run, plot V(bus) and currents I(Vma), I(Vmb). Batch mode of lesson 45 can also be used. Check the error log for .meas values. These decks are **not run in LTspice yet**.
- QSPICE Windows: use the netlist workflow in lesson 45–49; import/open plain circuit text or manually recreate the topology with equivalent voltage-controlled switches if needed; verify switch syntax, hysteresis polarity and measurement expressions. **QSPICE untested**; no promise of identical parsing or GUI schematic. If syntax differs add a generated variant and cross-check against ngspice, do not overwrite the canonical deck.
- Reproduce from course root: `python source/lesson51.py`, `python source/lesson51.py --check`; with Python 3/numpy and ngspice CLI: `python lessons/lesson-51-bldc-brake-chopper/verify.py`. Linux shared lib fallback: add `--shared` (uses libngspice.so.0). Captures numerical data via wrdata, checks completed run, finite samples, energy and qualitative predictions. It needs no network and does not drive GPIO.

## 4. Results (executed in Linux libngspice)

All 9 decks ran; 40 ms current injection tests and 20 ms comparator ramp. See [machine-readable results](results.json). Values rounded here.

|Deck|Peak bus (V)|Peak A (A)|Peak B (A)|Lesson|
|---|---:|---:|---:|---|
|coast_no_sink|21.9771|0|0|no sink fails|
|single_05a|13.2025|1.3098|0|within modeled clamp|
|single_2a|19.0754|1.8980|0|one resistor insufficient|
|dual_2a|13.8031|1.3734|1.3694|capacity improved|
|primary_open|13.8024|0|1.3693|backup takes 0.5A, not proof for 2A|
|dual_overload|19.9562|1.9857|1.9857|two resistors insufficient|
|dual_slow_small_c|14.8706|1.4797|1.4652|500 us lag, 470uF and 0.1 ohm ESR together worsen overshoot|
|primary_short|11.9642|1.1905|0|forced-on branch; supply continues heating load, peak not an adequate safety metric|

Schmitt front end: 13.2400 V up, 12.8599 V down (behavioral). Energy residual magnitude <0.005 J required, actually ≤5 µJ rounded in this run. This uses bus power accounting (branch energy includes switch plus resistor, not resistor-only heat), ESR and bleeder, capacitor energy and diode-fed current at the bus. Small sensor RC terms are not explicitly included. No actual A2212 parameter, gate waveform, temperature or hardware timing is verified.

## 5. Exercises and answers

1. Why does Vbus rise even after bridge disable? The injected current/rectification has an energy path to the bus cap; bridge disable alone does not supply a sink.
2. What C would absorb 0.5 A for 20 ms with just 1 V rise? Approximately 10 mF ignoring ESR and voltage-dependent currents; capacitor does not absorb persistent mechanical energy.
3. Repeat `primary_open` with 2 A in the source generator. One backup branch cannot absorb 2 A near 13–14 V; expect higher peak.
4. Compare case dual_2a with dual_slow_small_c. Isolate the causal variables by changing one at a time; first smaller C, then lag, then ESR. Combined case isn't a controlled one-factor study.
5. Does a second branch guarantee safe stop? No. Each must be sized for the full worst-case event if one fault is tolerated, and common-mode failures/shorts need treatment. A separate Trip and energy destination are needed.
6. Estimate resistor average power for 0.37 J dumped every 0.1 s: ~3.7 W plus design margin; check pulse rating and installation. The simulation branch energy includes the switch so it is slightly larger than resistor-only.

Follow-on lab: [hardware manual](../../../BLDC-Motor-Control/29.md), only after the safety gates. Do not run synthetic overload or short circuit scenarios on physical hardware.
