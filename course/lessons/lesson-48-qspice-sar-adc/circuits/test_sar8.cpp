// Test of sar8.cpp without QSPICE. In WSL or Linux:
//   g++ -o test_sar8 test_sar8.cpp && ./test_sar8 1
// The number is ROUT in ohms.
#include <stdlib.h>
#include <string.h>
#define __declspec(x)
#define __stdcall
#define bzero q_bzero        // Linux already has a bzero
#include "sar8.cpp"
#include "qhost.h"

static double VIN = 0; static double wclk(double t) { double p = fmod(t, 1e-6); return t > 0 && p > 0.5e-6 ? 1.8 : 0; }
static double wvin(double) { return VIN; }
static double wsin(double t) { return 0.9 + 0.85*sin(2*3.14159265358979*5e3*t); }
static double vo; static FILE *f;
static void probe(Host &h) { vo = h.v(11); if (f) fprintf(f, "%.9g,%.6g,%.6g,%.6g\n", h.t, h.v(2), h.v(10), vo); }
static double convert(double rout, Wave in, double tstop) {
   Host h(11);                                      // 1 clk, 2 vin, 3 to 10 ladder (10 = vdac), 11 vout
   h.dtmax = 0.1e-6;
   Block<sSAR8> b(sar8, 0, Trunc); b.VHIGH = 1.8; b.ROUT = rout; b.REF = 0.9;
   h.V(1, 0, 0, wclk); h.V(2, 0, 0, in);
   b.input(1, BOOL_); b.input(2, DBL_); b.input(10, DBL_);
   int k; for (k = 7; k >= 0; k--) { int n = ++h.nn; b.output(h, n, BOOL_); h.R(n, 3+k, 20e3); }
   h.R(3, 0, 20e3); for (k = 0; k < 7; k++) h.R(3+k, 4+k, 10e3);
   h.C(10, 0, 5e-12); b.output(h, 11, DBL_); h.R(11, 0, 1e9);
   run(h, b, tstop, probe); return vo;
}
int main(int argc, char **argv) {
   bzero = qh_bzero; Display = qh_print; double rout = argc > 1 ? atof(argv[1]) : 1; int k, bad = 0, worst = 0;
   FILE *g = fopen("sar8_codes.csv", "w");
   for (k = 0; k < 256; k += (argc > 2 ? atoi(argv[2]) : 1)) {      // middle of every code
      VIN = (k + 0.5)*1.8/256; int c = (int)floor(convert(rout, wvin, 9.8e-6)*256/1.8 + 0.5);
      fprintf(g, "%d,%d\n", k, c); if (c != k) bad++; if (abs(c-k) > abs(worst)) worst = c-k;
   }
   fclose(g); printf("ROUT %g ohm: %d wrong codes, largest error %d LSB\n", rout, bad, worst);
   f = fopen("sar8.csv", "w"); convert(rout, wsin, 220e-6); fclose(f);
   return 0;
}
