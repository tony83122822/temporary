"""Verify SPICE waveforms with ngspice CLI (Windows/WSL) or Linux shared library.
Uses numpy; output JSON and checks failures as well as success. No hardware IO.
"""
import argparse
import ctypes as C
import ctypes.util
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import numpy as np

HERE = Path(__file__).resolve().parent
CIR = HERE / "circuits"
CASES = ["coast_no_sink", "single_05a", "single_2a", "dual_2a",
         "primary_open", "dual_overload", "dual_slow_small_c", "primary_short"]

def simulate(path, vectors, force_shared=False):
    # wrdata from same netlist in either backend. No .control in original deck.
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        deck = d / "run.cir"
        results = d / "data.txt"
        src = path.read_text().rsplit(".end", 1)[0]
        deck.write_text(src + ".control\nset wr_singlescale\nset wr_vecnames\nrun\nwrdata data.txt "
                        + " ".join(vectors) + "\n.endc\n.end\n")
        exe = shutil.which("ngspice")
        if exe and not force_shared:
            # ngspice -b may exit nonzero when no .plot/.print; require actual data.
            proc = subprocess.run([exe, "-b", str(deck)], cwd=d,
                                  capture_output=True, text=True)
            log = proc.stdout + proc.stderr
        else:
            # Fresh subprocess per circuit isolates ngspice global state.
            proc = subprocess.run([__import__("sys").executable, __file__,
                                   "--shared-worker", str(deck)], cwd=d,
                                  capture_output=True, text=True, check=True)
            log = proc.stdout + proc.stderr
        if not results.exists() or any(x in log.lower() for x in
                ("timestep too small", "simulation interrupted", "doanalyses:")):
            raise RuntimeError(log)
        data = np.loadtxt(results, skiprows=1)
        assert data.ndim == 2 and data.shape[1] == len(vectors)+1, data.shape
        assert np.isfinite(data).all() and np.all(np.diff(data[:,0]) >= 0)
        return data

def worker(deck):
    lib = C.CDLL(ctypes_find())
    cbtype = C.CFUNCTYPE(C.c_int, C.c_char_p, C.c_int, C.c_void_p)
    @cbtype
    def out(s, ident, user):
        print(s.decode(errors="replace"))
        return 0
    lib.ngSpice_Init.argtypes = [cbtype, cbtype, C.c_void_p, C.c_void_p,
                                C.c_void_p, C.c_void_p, C.c_void_p]
    lib.ngSpice_Init(out, out, None, None, None, None, None)
    lib.ngSpice_Command.argtypes = [C.c_char_p]
    lib.ngSpice_Command(("source " + str(deck)).encode())

def ctypes_find():
    return ctypes.util.find_library("ngspice") or "libngspice.so.0"

def integrate(y,t):
    return float(np.sum((y[1:]+y[:-1])/2*np.diff(t)))

def main(shared=False):
    out = {}
    for name in CASES:
        t, v, vc, ia, ib, ir, ips = simulate(CIR/(name+"_ngspice.cir"),
            ["v(bus)", "v(cap)", "i(vma)", "i(vmb)", "i(vinj)", "i(vps)"], shared).T
        assert t[-1] >= .03999
        # energy at bus: source injection, diode current (source current negative),
        # two dump branches, bleeder, ESR and C storage. Sensor RC losses tiny.
        cap = 470e-6 if name=="dual_slow_small_c" else .001
        esr = .1 if name=="dual_slow_small_c" else .03
        ein = integrate(v*(ir-ips), t)
        ea, eb = integrate(v*ia,t), integrate(v*ib,t)
        ec = .5*cap*(vc[-1]**2-vc[0]**2)
        eloss = integrate(v*v/10000+(v-vc)**2/esr,t)
        residual = ein-ea-eb-ec-eloss
        assert abs(residual) < .005, (name,residual)
        out[name] = dict(vmax_V=round(float(v.max()),4), ia_A=round(float(ia.max()),4),
                         ib_A=round(float(ib.max()),4), dump_A_J=round(ea,5),
                         dump_B_J=round(eb,5), residual_J=round(residual,6))
    t, v, o = simulate(CIR/"schmitt_frontend_ngspice.cir", ["v(bus)","v(out)"], shared).T
    rises = np.flatnonzero((o[:-1]<2.5)&(o[1:]>=2.5))
    falls = np.flatnonzero((o[:-1]>=2.5)&(o[1:]<2.5))
    assert len(rises)==len(falls)==1
    von, voff = float(v[rises[0]+1]), float(v[falls[0]+1])
    assert 13.1<von<13.4 and 12.6<voff<13
    out["schmitt_frontend"] = dict(von_V=round(von,4), voff_V=round(voff,4))
    m=lambda n:out[n]["vmax_V"]
    assert m("coast_no_sink")>20 and m("single_05a")<13.35
    assert m("single_2a")>16 and m("dual_2a")<14
    assert 13.75<m("primary_open")<14 and m("dual_overload")>15
    assert m("dual_slow_small_c")>m("dual_2a")
    assert out["primary_short"]["ia_A"]>1 and m("primary_short")<13
    print(json.dumps(out, indent=2))
if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--shared",action="store_true")
    p.add_argument("--shared-worker",type=Path)
    args=p.parse_args()
    if args.shared_worker: worker(args.shared_worker)
    else: main(args.shared)
