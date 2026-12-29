# Analog and mixed-signal chip design: a course in 50 lessons

Start with the [course book](course-book.pdf) (223 pages, all lessons), or open single lessons below. [All circuit files in one zip](all-circuits.zip).

Each lesson has a PDF and a `circuits` folder. GitHub shows PDFs in the browser. The course book is large, so download it if the preview does not load.

| File type | Opens in |
|---|---|
| `.asc`, `.cir` | LTspice (Windows) |
| `_ngspice.cir` | ngspice (Windows or WSL). Lesson 45 shows how to install and use it. |
| `.qsch` | QSPICE (Windows). Netlisted and simulated in QSPICE64, see [VERIFICATION.md](VERIFICATION.md). |
| `_circuitjs.txt` | circuitjs1: File, Import From Text. The lesson PDFs have direct links. |
| `.cpp`, `qhost.h` | QSPICE C++ blocks (lessons 46 to 49) and their test programs for g++ in WSL. The blocks also ran in QSPICE64. |
| `.v` | Icarus Verilog (Windows or WSL) |

## Warm-up

1. [RC low-pass filter](lessons/lesson-01-rc-low-pass/lesson-01-rc-low-pass.pdf) ([circuits](lessons/lesson-01-rc-low-pass/circuits))
2. [RLC circuit in LTspice](lessons/lesson-02-rlc-in-ltspice/lesson-02-rlc-in-ltspice.pdf) ([circuits](lessons/lesson-02-rlc-in-ltspice/circuits))
3. [Op amp and negative feedback](lessons/lesson-03-op-amp-feedback/lesson-03-op-amp-feedback.pdf) ([circuits](lessons/lesson-03-op-amp-feedback/circuits))

## MOSFET and BJT amplifiers, side by side

4. [MOSFET curves](lessons/lesson-04-mosfet-curves/lesson-04-mosfet-curves.pdf) ([circuits](lessons/lesson-04-mosfet-curves/circuits))
5. [BJT curves](lessons/lesson-05-bjt-curves/lesson-05-bjt-curves.pdf) ([circuits](lessons/lesson-05-bjt-curves/circuits))
6. [Common-source amplifier (MOSFET)](lessons/lesson-06-common-source-amplifier/lesson-06-common-source-amplifier.pdf) ([circuits](lessons/lesson-06-common-source-amplifier/circuits))
7. [Common-emitter amplifier (BJT)](lessons/lesson-07-common-emitter-amplifier/lesson-07-common-emitter-amplifier.pdf) ([circuits](lessons/lesson-07-common-emitter-amplifier/circuits))
8. [Frequency response and the Miller effect](lessons/lesson-08-miller-effect/lesson-08-miller-effect.pdf) ([circuits](lessons/lesson-08-miller-effect/circuits))
9. [Source follower and emitter follower](lessons/lesson-09-followers/lesson-09-followers.pdf) ([circuits](lessons/lesson-09-followers/circuits))
10. [Cascode amplifier](lessons/lesson-10-cascode-amplifier/lesson-10-cascode-amplifier.pdf) ([circuits](lessons/lesson-10-cascode-amplifier/circuits))

## Current mirrors

11. [MOSFET mirrors: simple and cascode](lessons/lesson-11-mosfet-mirrors/lesson-11-mosfet-mirrors.pdf) ([circuits](lessons/lesson-11-mosfet-mirrors/circuits))
12. [BJT mirrors: simple, helper, Wilson, Widlar](lessons/lesson-12-bjt-mirrors/lesson-12-bjt-mirrors.pdf) ([circuits](lessons/lesson-12-bjt-mirrors/circuits))
13. [Wide-swing cascode mirror](lessons/lesson-13-wide-swing-mirror/lesson-13-wide-swing-mirror.pdf) ([circuits](lessons/lesson-13-wide-swing-mirror/circuits))
14. [Mismatch and Monte Carlo](lessons/lesson-14-mismatch-monte-carlo/lesson-14-mismatch-monte-carlo.pdf) ([circuits](lessons/lesson-14-mismatch-monte-carlo/circuits))

## Inside the op amp

15. [Differential pair: BJT against MOSFET](lessons/lesson-15-differential-pair/lesson-15-differential-pair.pdf) ([circuits](lessons/lesson-15-differential-pair/circuits))
16. [Current mirror as the load](lessons/lesson-16-mirror-load/lesson-16-mirror-load.pdf) ([circuits](lessons/lesson-16-mirror-load/circuits))
17. [Five-transistor amplifier (OTA)](lessons/lesson-17-five-transistor-ota/lesson-17-five-transistor-ota.pdf) ([circuits](lessons/lesson-17-five-transistor-ota/circuits))
18. [Loop gain and stability](lessons/lesson-18-loop-gain-stability/lesson-18-loop-gain-stability.pdf) ([circuits](lessons/lesson-18-loop-gain-stability/circuits))
19. [Two-stage CMOS op amp](lessons/lesson-19-two-stage-op-amp/lesson-19-two-stage-op-amp.pdf) ([circuits](lessons/lesson-19-two-stage-op-amp/circuits))
20. [Testing an op amp: slew rate, CMRR, PSRR](lessons/lesson-20-op-amp-specs/lesson-20-op-amp-specs.pdf) ([circuits](lessons/lesson-20-op-amp-specs/circuits))
21. [Output stage: class B and class AB](lessons/lesson-21-output-stages/lesson-21-output-stages.pdf) ([circuits](lessons/lesson-21-output-stages/circuits))
22. [BJT op amp, in the style of the 741](lessons/lesson-22-bjt-op-amp/lesson-22-bjt-op-amp.pdf) ([circuits](lessons/lesson-22-bjt-op-amp/circuits))
23. [Folded-cascode op amp](lessons/lesson-23-folded-cascode/lesson-23-folded-cascode.pdf) ([circuits](lessons/lesson-23-folded-cascode/circuits))
24. [Noise](lessons/lesson-24-noise/lesson-24-noise.pdf) ([circuits](lessons/lesson-24-noise/circuits))

## References and supplies

25. [Bandgap voltage reference](lessons/lesson-25-bandgap-reference/lesson-25-bandgap-reference.pdf) ([circuits](lessons/lesson-25-bandgap-reference/circuits))
26. [Low-dropout regulator](lessons/lesson-26-ldo-regulator/lesson-26-ldo-regulator.pdf) ([circuits](lessons/lesson-26-ldo-regulator/circuits))

## Digital circuits

27. [Inverter transfer curve](lessons/lesson-27-cmos-inverter/lesson-27-cmos-inverter.pdf) ([circuits](lessons/lesson-27-cmos-inverter/circuits))
28. [CMOS NAND gate](lessons/lesson-28-nand-and-nor/lesson-28-nand-and-nor.pdf) ([circuits](lessons/lesson-28-nand-and-nor/circuits))
29. [Ring oscillator: delay and power](lessons/lesson-29-ring-oscillator/lesson-29-ring-oscillator.pdf) ([circuits](lessons/lesson-29-ring-oscillator/circuits))
30. [Process, voltage and temperature corners](lessons/lesson-30-process-corners/lesson-30-process-corners.pdf) ([circuits](lessons/lesson-30-process-corners/circuits))
31. [Full adder](lessons/lesson-31-full-adder/lesson-31-full-adder.pdf) ([circuits](lessons/lesson-31-full-adder/circuits))
32. [Flip-flop](lessons/lesson-32-flip-flop/lesson-32-flip-flop.pdf) ([circuits](lessons/lesson-32-flip-flop/circuits))
33. [Synchronous counter](lessons/lesson-33-counter/lesson-33-counter.pdf) ([circuits](lessons/lesson-33-counter/circuits))
34. [PWM block in Verilog](lessons/lesson-34-pwm-in-verilog/lesson-34-pwm-in-verilog.pdf) ([circuits](lessons/lesson-34-pwm-in-verilog/circuits))
35. [SRAM cell](lessons/lesson-35-sram-cell/lesson-35-sram-cell.pdf) ([circuits](lessons/lesson-35-sram-cell/circuits))

## Mixed-signal circuits

36. [Sample and hold](lessons/lesson-36-sample-and-hold/lesson-36-sample-and-hold.pdf) ([circuits](lessons/lesson-36-sample-and-hold/circuits))
37. [Switched-capacitor filter](lessons/lesson-37-switched-capacitor-filter/lesson-37-switched-capacitor-filter.pdf) ([circuits](lessons/lesson-37-switched-capacitor-filter/circuits))
38. [Clocked comparator (StrongARM)](lessons/lesson-38-clocked-comparator/lesson-38-clocked-comparator.pdf) ([circuits](lessons/lesson-38-clocked-comparator/circuits))
39. [R-2R digital-to-analog converter](lessons/lesson-39-r-2r-dac/lesson-39-r-2r-dac.pdf) ([circuits](lessons/lesson-39-r-2r-dac/circuits))
40. [Flash ADC](lessons/lesson-40-flash-adc/lesson-40-flash-adc.pdf) ([circuits](lessons/lesson-40-flash-adc/circuits))
41. [SAR ADC](lessons/lesson-41-sar-adc/lesson-41-sar-adc.pdf) ([circuits](lessons/lesson-41-sar-adc/circuits))
42. [Delta-sigma modulator](lessons/lesson-42-delta-sigma-adc/lesson-42-delta-sigma-adc.pdf) ([circuits](lessons/lesson-42-delta-sigma-adc/circuits))
43. [Phase-locked loop](lessons/lesson-43-pll/lesson-43-pll.pdf) ([circuits](lessons/lesson-43-pll/circuits))

## Capstone

44. [8-bit SAR ADC with your own transistors](lessons/lesson-44-capstone-sar-adc/lesson-44-capstone-sar-adc.pdf) ([circuits](lessons/lesson-44-capstone-sar-adc/circuits))

## More simulation tools: ngspice, and QSPICE with C++

45. [ngspice: a second simulator](lessons/lesson-45-ngspice-starter/lesson-45-ngspice-starter.pdf) ([circuits](lessons/lesson-45-ngspice-starter/circuits))
46. [A first C++ block in QSPICE](lessons/lesson-46-qspice-first-cpp-block/lesson-46-qspice-first-cpp-block.pdf) ([circuits](lessons/lesson-46-qspice-first-cpp-block/circuits))
47. [Time steps in mixed-mode simulation](lessons/lesson-47-qspice-time-steps/lesson-47-qspice-time-steps.pdf) ([circuits](lessons/lesson-47-qspice-time-steps/circuits))
48. [A SAR ADC with C++ logic](lessons/lesson-48-qspice-sar-adc/lesson-48-qspice-sar-adc.pdf) ([circuits](lessons/lesson-48-qspice-sar-adc/circuits))
49. [A digital buck converter controller](lessons/lesson-49-qspice-digital-buck/lesson-49-qspice-digital-buck.pdf) ([circuits](lessons/lesson-49-qspice-digital-buck/circuits))
50. [Mixed-mode simulation in ngspice](lessons/lesson-50-ngspice-mixed-mode/lesson-50-ngspice-mixed-mode.pdf) ([circuits](lessons/lesson-50-ngspice-mixed-mode/circuits))

## Additional application lesson (not included in the original PDF/ZIP)

51. [BLDC DC-link brake chopper / 回生卸能](lessons/lesson-51-bldc-brake-chopper/README.md) ([Illustrated PDF](lessons/lesson-51-bldc-brake-chopper/lesson-51-bldc-brake-chopper.pdf), [SPICE circuits](lessons/lesson-51-bldc-brake-chopper/circuits), [results](lessons/lesson-51-bldc-brake-chopper/results.json), [hardware study](../BLDC-Motor-Control/28.md)). Linux ngspice shared library tested; LTspice/QSPICE checks pending. No physical hardware release.

## Other folders

- `outline`: the course outlines, version 2 is the current one
- `source`: the Python scripts that made the lessons. They contain fixed paths, so they do not run elsewhere without changes.
- `archive`: the first sample of lesson 1
