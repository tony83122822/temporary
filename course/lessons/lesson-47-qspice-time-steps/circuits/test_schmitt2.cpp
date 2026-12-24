// Test of schmitt2.cpp without QSPICE. In WSL or Linux:
//   g++ -o test_schmitt2 test_schmitt2.cpp && ./test_schmitt2 1e-6
// The number is the longest allowed time step in seconds.
#include <stdlib.h>
#include <string.h>
#define __declspec(x)
#define __stdcall
#define bzero q_bzero        // Linux already has a bzero
#include "schmitt2.cpp"
#include "qhost.h"

static FILE *f; static double lastup, period, vmax, vmin = 9, old;
static void probe(Host &h) {
   double v = h.v(1), o = h.v(3);
   fprintf(f, "%.9g,%.6g,%.6g\n", h.t, v, o);
   if (h.t > 1e-3) { if (v > vmax) vmax = v; if (v < vmin) vmin = v; }
   if (old < 2.5 && o >= 2.5) { if (lastup > 0) period = h.t - lastup; lastup = h.t; }
   old = o;
}
int main(int argc, char **argv) {
   bzero = qh_bzero; Display = qh_print; f = fopen("schmitt2.csv", "w");
   Host h(3);                                       // nodes: 1 cap, 2 block output, 3 osc
   h.dtmax = argc > 1 ? atof(argv[1]) : 1e-6;
   Block<sSCHMITT2> b(schmitt2, 0, Trunc);
   b.input(1, DBL_); b.param(3.0); b.param(2.0); b.output(h, 2, DBL_);
   h.R(2, 0, 1e9); h.E(3, 0, 2, 0, 1);              // E1: buffer behind the output
   h.R(3, 1, 10e3); h.C(1, 0, 10e-9);
   run(h, b, 3e-3, probe); fclose(f);
   printf("longest step %.3g s: period %.5g us, cap from %.4f V to %.4f V, %ld steps\n", h.dtmax, period*1e6, vmin, vmax, h.steps);
   return 0;
}
