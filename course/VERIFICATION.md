# Circuit verification on Windows (December 2026)

What was run on a real Windows 11 PC, what failed, what was changed, and what a
later session still has to do.

Tools: ngspice 47, LTspice 26.1.1, QSPICE64 (build 2026-11-06), all in batch mode.
The course was written with ngspice 42 and LTspice 26.2.1.

## Results after the fixes

| Check | Result |
|---|---|
| LTspice, 134 `.asc` and 134 `.cir` | 268 runs, no failures. Schematic and netlist give the same results. |
| ngspice, 132 `_ngspice.cir` and the files of lessons 45 and 50 | All run. |
| QSPICE, 132 `.qsch` | All netlist and simulate. Apart from the rewrites below, the netlists equal the `.cir` files. |
| C++ blocks of lessons 46 to 49 | Compile with QSPICE's own compiler (`dmc -mn -WD name.cpp kernel32.lib`) and run in QSPICE. |
| C++ test programs | Built with llvm-mingw `g++`. Output matches the lesson PDFs. |

C++ blocks in QSPICE: schmitt 86.0 µs (step dependent), schmitt2 81.096 µs,
pwm 0.4501 V with 33.83 mV ripple, sar8 24 conversions with 0 wrong codes,
buck 3.3031 V, 7.3 mV ripple, 169 mV dip, 170 mV overshoot.

The blocks were added as netlist lines, not drawn by hand in the GUI:

```
Ø´X1 «cap´d» «bout´d» «0» schmitt double VHI=3 double VLO=2
```

`´d` is a double port, `´b` a Boolean port. Inputs come first, then outputs.

## What was wrong and how it was fixed

| Where | Problem | Fix |
|---|---|---|
| QSPICE, 16 schematics (lessons 27, 28, 29, 30, 35, 38) | `TRIG v(x) VAL=0.9` is rejected: no delay or period printed | `TRIG v(x)=0.9` |
| QSPICE, lessons 4, 5, 6 | `FIND` returns the derivative when a `DERIV` line comes after it (`vout` = -7.03 instead of 1.049 V). No warning. | `DERIV` line written first |
| QSPICE, lesson 25 | No operating point | `.nodeset` also sets `V(c)=0.6 V(vdd)=1.8` |
| QSPICE, lesson 24 | Flicker noise about 7 times too large with `KF=1e-25` | `KF=3.747e-29` |
| QSPICE, lesson 14 | Spread 5.00% instead of about 4.2% | `sigma` without the factor 1.5 |
| All simulators, lesson 29 `ring_supply` | `iavg` from 10 to 40 ns holds start-up edges and part periods at 1.2 V: 33, 15 and 51 µA in LTspice, ngspice and QSPICE | Average from rising edge 3 to 8: 45, 51 and 51 µA |
| ngspice, lesson 23 `folded_gain` | Helper vectors `y1`, `y2` overwrote the nodes `y1`, `y2` | Converter picks free names |
| ngspice on Windows, lesson 50 | `sar_logic` hangs: stdin and stdout in text mode | `_setmode(..., _O_BINARY)` under `#ifdef _WIN32` |

## Generators

Circuit files are generated. The fixes are in the generators too, so that
rebuilding a lesson does not undo them:

- `source/sch.py`: `qspice()` rewrites directives for the `.qsch` file only.
- `source/ngs.py`: `helper()` avoids node names; `FROM=` and `TO=` may name a measurement.
- `source/lesson29.py`: `MSW` measures the current of `ring_supply`.
- `lessons/lesson-50-ngspice-mixed-mode/circuits/sar_logic.cpp` is edited by hand.

`ngs.convert()` reproduced all 132 committed `_ngspice.cir` files before the
change. The lesson scripts themselves were **not** run after the change: they
need the cloud project's paths.

## Done afterwards in the cloud project (2026-12-25)

- All lesson PDFs with SPICE circuits, lesson 29 and `course-book.pdf` rebuilt.
- The lesson scripts reproduce every committed circuit file, `ring_supply.*` included.
- `ring_supply` in LTspice 26.2.1: 45, 96, 170 and 236 µA at 1.2, 1.5, 1.8 and 2.0 V.
- All 132 ngspice files give the same numbers in ngspice 42, apart from the intended `ring_supply` current.
- `sar_logic.cpp` still builds and runs on Linux, with the same result.
- Verilog tests of lessons 34 and 41 ran in Icarus Verilog.
- Notes about QSPICE, Windows and WSL in the lessons updated.

## Differences that remain, and are expected

- MOSFET delays and periods are longer in ngspice and QSPICE than in LTspice
  (ring 25 ns against 18 ns, NOR falling edge 0.61 against 0.23 ns). Lesson 45
  explains the capacitance model.
- Node voltages more than 5% RMS from LTspice: 16 of 130 circuits in QSPICE,
  14 of 128 in ngspice, mostly bias, tail and error-amplifier nodes and gate
  delays. QSPICE and ngspice mostly agree with each other. Read as model
  differences, not proven for each circuit.
- The `KF` value for QSPICE holds only at the bias point of lesson 24.

## Not verified

- circuitjs1 files.
- Work in the GUI: drawing a C++ block, opening schematics, plot windows.
- Exercise answers, and most numbers quoted in the lesson text.

## Application supplement 51 (2026-12-29)

Nine new generated decks in [Lesson 51](lessons/lesson-51-bldc-brake-chopper/README.md) were executed with Linux libngspice via the Python verification script. Eight bus cases plus one behavioral Schmitt comparator were checked, including expected overload/failure results and bus energy conservation. See [results.json](lessons/lesson-51-bldc-brake-chopper/results.json). LTspice and QSPICE were not available for this run; the generic .cir decks are candidates only, not verified schematics. Original 50-lesson book and archive remain unchanged. No physical hardware tested.

2026-12-29: regenerated actual synthetic bus/branch-current waveform SVG from libngspice, and published illustrated Lesson 51 PDF. Existing qualification limits unchanged; LTspice/QSPICE and physical validation pending.
