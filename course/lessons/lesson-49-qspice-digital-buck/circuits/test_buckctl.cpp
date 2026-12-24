// Test of buckctl.cpp without QSPICE. In WSL or Linux:
//   g++ -o test_buckctl test_buckctl.cpp && ./test_buckctl 47e-6
// The number is the output capacitor in farads.
#include <stdlib.h>
#include <string.h>
#define __declspec(x)
#define __stdcall
#define bzero q_bzero        // Linux already has a bzero
#include "buckctl.cpp"
#include "qhost.h"

static double load(double t) { return t > 1.0e-3 && t < 1.5e-3 ? 2.5 : 0.5; }      // current step
static FILE *f; static int il; static double vmin = 9, vmax, v0, rmax, rmin = 9;
static void probe(Host &h) {
   double v = h.v(5); fprintf(f, "%.9g,%.6g,%.6g,%.6g\n", h.t, v, h.branch(il), h.v(6));
   if (h.t > 0.9e-3 && h.t < 1e-3) { v0 = v; if (v > rmax) rmax = v; if (v < rmin) rmin = v; }
   if (h.t > 1e-3) { if (v < vmin) vmin = v; if (v > vmax) vmax = v; }
}
int main(int argc, char **argv) {
   bzero = qh_bzero; Display = qh_print; f = fopen("buckctl.csv", "w");
   Host h(7);                                       // 1 gate, 2 sw, 3 and 4 inside L and C, 5 out, 6 duty, 7 sw after RON
   h.dtmax = 0.1e-6;
   Block<sBUCKCTL> b(buckctl, MaxExtStepSize, 0); b.input(5, DBL_); b.param(3.3); b.param(500e3);
   b.output(h, 1, BOOL_); b.output(h, 6, DBL_); h.R(1, 0, 1e9); h.R(6, 0, 1e9);
   h.E(2, 0, 1, 0, 12); h.R(2, 7, 0.03);            // both switches: 12 V or 0 V behind 30 mohm
   il = h.L(7, 3, 4.7e-6); h.R(3, 5, 0.02);
   h.C(5, 4, argc > 1 ? atof(argv[1]) : 47e-6); h.R(4, 0, 0.005); h.I(5, 0, 0, load);
   run(h, b, 2e-3, probe); fclose(f);
   printf("steady %.4f V, ripple %.1f mV, dip %.0f mV, overshoot %.0f mV, %ld steps\n", (rmax+rmin)/2, 1e3*(rmax-rmin), 1e3*(3.3-vmin), 1e3*(vmax-3.3), h.steps);
   return 0;
}
