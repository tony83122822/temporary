"""Generate portable SPICE decks for the standalone DC bus lab (no fixed paths)."""
from pathlib import Path
import argparse

OUT = Path(__file__).resolve().parents[1] / "lessons/lesson-51-bldc-brake-chopper/circuits"
# amplitude A, resistance A/B (1e9 = open), sensing lag us, C uF, ESR ohm
CASES = {
    "coast_no_sink": (0.5, 1e9, 1e9, 5, 1000, .03),
    "single_05a": (0.5, 10, 1e9, 5, 1000, .03),
    "single_2a": (2, 10, 1e9, 5, 1000, .03),
    "dual_2a": (2, 10, 10, 5, 1000, .03),
    "primary_open": (0.5, 1e9, 10, 5, 1000, .03),
    "dual_overload": (4, 10, 10, 5, 1000, .03),
    "dual_slow_small_c": (2, 10, 10, 500, 470, .1),
    "primary_short": (0.5, 10, 1e9, 5, 1000, .03),
}
def deck(name, case):
    a, ra, rb, lag, cap, esr = case
    ctrl_a = "force" if name == "primary_short" else "sa"
    return f"""* Lesson 51: {name} -- synthetic current source, NOT hardware settings
* Vbus thresholds (ideal switches) A 13.2/12.8 V, B 13.8/13.4 V.
* No battery; supply source is deliberately lower than initial capacitor voltage.
Vps ps 0 10.5
Dblock ps bus DREV
.model DREV D(Is=1u N=1 Rs=0.05 Bv=60)
Iregen 0 inj PWL(0 0 1m 0 1.01m {a} 21m {a} 21.01m 0 40m 0)
Vinj inj bus 0
Resr bus cap {esr}
Cbus cap 0 {cap}u IC=12
Rbleed bus 0 10k
Rsa bus sa 1k
Csa sa 0 {lag/1000:g}u IC=12
Rsb bus sb 1k
Csb sb 0 {lag/1000:g}u IC=12
Vforce force 0 20
Ra bus a {ra:g}
Vma a da 0
Sa da 0 {ctrl_a} 0 BRAKEA
Rb bus b {rb:g}
Vmb b db 0
Sb db 0 sb 0 BRAKEB
.model BRAKEA SW(Ron=0.05 Roff=1e10 Vt=13 Vh=0.2)
.model BRAKEB SW(Ron=0.05 Roff=1e10 Vt=13.6 Vh=0.2)
.tran 1u 40m 0 1u uic
.meas tran vmax MAX v(bus)
.meas tran ia_max MAX i(Vma)
.meas tran ib_max MAX i(Vmb)
.end
"""

def comparator():
    return """* Lesson 51: behavioral Schmitt front end (not LM393 vendor model)
* 5 V ideal output; 42.2k/10k divider and 523k feedback, 2.5 V reference
Vbus bus 0 PWL(0 11 10m 15 20m 11)
Vref ref 0 2.5
Rt bus sense 42.2k
Rb sense 0 10k
Rf out sense 523k
Bcmp cmd 0 V=2.5*(1+tanh((V(sense)-V(ref))*1000))
Rdelay cmd out 1k
Cdelay out 0 5n IC=0
.tran 1u 20m 0 1u uic
.meas tran von FIND v(bus) WHEN v(out)=2.5 RISE=1
.meas tran voff FIND v(bus) WHEN v(out)=2.5 FALL=1
.end
"""

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--check", action="store_true")
    check = p.parse_args().check
    OUT.mkdir(parents=True, exist_ok=True)
    decks = {name: deck(name, case) for name, case in CASES.items()}
    decks["schmitt_frontend"] = comparator()
    for name, content in decks.items():
        for suffix in (".cir", "_ngspice.cir"):
            path = OUT / (name + suffix)
            if check:
                assert path.read_text() == content, f"stale {path}"
            else:
                path.write_text(content, encoding="utf-8")

if __name__ == "__main__":
    main()
