// Test of pwm.cpp without QSPICE. In WSL or Linux:
//   g++ -o test_pwm test_pwm.cpp && ./test_pwm 0.25 5e-6
// Numbers: duty cycle, longest time step.
#include <stdlib.h>
#include <string.h>
#define __declspec(x)
#define __stdcall
#define bzero q_bzero        // Linux already has a bzero
#include "pwm.cpp"
#include "qhost.h"

static FILE *f; static double area, t0, tl, vmax, vmin = 9, vl;
static void probe(Host &h) {
   double v = h.v(3); fprintf(f, "%.9g,%.6g,%.6g\n", h.t, h.v(2), v);
   if (h.t > 0.9e-3) { if (tl > 0) area += (v+vl)/2*(h.t-tl); else t0 = h.t; tl = h.t; vl = v; if (v > vmax) vmax = v; if (v < vmin) vmin = v; }
}
int main(int argc, char **argv) {
   bzero = qh_bzero; Display = qh_print; f = fopen("pwm.csv", "w");
   Host h(3);                                       // nodes: 1 duty, 2 block output, 3 filtered
   double duty = argc > 1 ? atof(argv[1]) : 0.25; h.dtmax = argc > 2 ? atof(argv[2]) : 5e-6;
   Block<sPWM> b(pwm, MaxExtStepSize, 0); b.VHIGH = 1.8;
   h.V(1, 0, duty); b.input(1, DBL_); b.param(100e3); b.output(h, 2, BOOL_);
   h.R(2, 3, 9e3); h.C(3, 0, 10e-9);                // ROUT adds 1 kohm: 10 kohm in all
   run(h, b, 1e-3, probe); fclose(f);
   printf("duty %.4g: average %.5f V, ripple %.2f mV, %ld steps\n", duty, area/(tl-t0), 1e3*(vmax-vmin), h.steps);
   return 0;
}
