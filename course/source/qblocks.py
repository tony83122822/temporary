"""writes the QSPICE C++ blocks in the shape of QSPICE's own template"""
T="/mnt/project-files/tutorials/"
D46,D47,D48,D49=[T+"lesson-%d-qspice-%s/circuits/"%x for x in((46,"first-cpp-block"),(47,"time-steps"),(48,"sar-adc"),(49,"digital-buck"))]
HEAD='''// %s.cpp: %s
// Ports, in this order: %s
// To compile this file: in QSPICE, right click in this window > Compile DLL

#include <malloc.h>
%s
extern "C" __declspec(dllexport) void (*Display)(const char *format, ...) = 0;
extern "C" __declspec(dllexport) void (*bzero)(void *ptr, unsigned int count) = 0;

union uData
{
   bool b;
   char c;
   unsigned char uc;
   short s;
   unsigned short us;
   int i;
   unsigned int ui;
   float f;
   double d;
   long long int i64;
   unsigned long long int ui64;
   char *str;
   unsigned char *bytes;
};

// QSPICE needs a DllMain; it has nothing to do here
int __stdcall DllMain(void *module, unsigned int reason, void *reserved) { return 1; }

struct s%s
{
%s
};

extern "C" __declspec(dllexport) void %s(struct s%s **opaque, double t, union uData *data)
{
%s

   if(!*opaque)
   {
      *opaque = (struct s%s *) malloc(sizeof(struct s%s));
      bzero(*opaque, sizeof(struct s%s));%s
   }
   struct s%s *inst = *opaque;

// Implement module evaluation code here:
%s
}
%s
extern "C" __declspec(dllexport) void Destroy(struct s%s *inst)
{
   free(inst);
}
'''
def ind(s,n=3): return "\n".join((" "*n+l) if l else l for l in s.strip("\n").split("\n"))
def block(path,name,what,ports,struct,pins,init,code,extra="",inc=""):
    U=name.upper(); w=max(len(a+b) for a,b,*_ in pins)+1; P=[]
    for i,(ty,nm,mem,kind) in enumerate(pins): P.append(f"{ty} {'&' if kind=='output' else ''}{nm} = data[{i}].{mem}; // {kind}")
    open(path+name+".cpp","w").write(HEAD%(name,what,ports,inc,U,ind(struct),name,U,ind("\n".join(P)),U,U,U,("\n"+ind(init,6)) if init else "",U,ind(code),("\n"+extra.strip("\n")+"\n").replace("NAME",U).replace("name(",name+"(") if extra else "",U))
I,Q,O="input","input parameter","output"; dd=lambda n,k:("double",n,"d",k); bb=lambda n,k:("bool",n,"b",k)
SC='''if(inst->high && in > VHI) inst->high = false;
else if(!inst->high && in < VLO) inst->high = true;
out = inst->high ? 5.0 : 0.0;'''
sp=[dd("in",I),dd("VHI",Q),dd("VLO",Q),dd("out",O)]; sports="in (input), out (output), all float (64 bit double). Parameters VHI and VLO"
block(D46,"schmitt","comparator with hysteresis",sports,"bool high;   // the memory of the block: is the output high?",sp,"(*opaque)->high = true;   // start with the output high",SC)
TR='''
extern "C" __declspec(dllexport) void Trunc(
   struct sNAME *inst, double t, union uData *data, double *timestep)
{
   const double ttol = 1e-9;               // how exactly the edge must be found
   if(*timestep > ttol)
   {
%s
      struct sNAME tmp = *inst;            // try the step on a copy
      struct sNAME *p = &tmp;
      name(&p, t, data);
      if(%s) *timestep = ttol;   // something would change: ask for a short step
%s
   }
}
'''
block(D47,"schmitt2","comparator with hysteresis and Trunc()",sports,"bool high;   // the memory of the block: is the output high?",sp,"(*opaque)->high = true;   // start with the output high",SC,TR%("      double &out = data[3].d;\n      const double _out = out;             // Trunc() must not change the outputs","tmp.high != inst->high","      out = _out;"))
block(D47,"pwm","pulse-width modulator that knows its next edge","duty (input, double), out (output, Boolean). Parameter FSW in Hz",'''bool   on;     // output state
bool   kick;   // an edge happened at the last point
double t0;     // start of this period
double tnext;  // time of the next edge
double now;    // time of the last point''',[dd("duty",I),dd("FSW",Q),bb("out",O)],"",'''inst->now = t;
inst->kick = false;
while(t >= inst->tnext - 1e-15)
{
   if(!inst->on)                           // a new period starts
   {
      double d = duty;
      if(d < 0.01) d = 0.01;
      if(d > 0.99) d = 0.99;
      inst->t0 = inst->tnext;
      inst->tnext = inst->t0 + d/FSW;      // when to switch off
      inst->on = true;
   }
   else                                    // the on time is over
   {
      inst->t0 = inst->t0 + 1/FSW;
      inst->tnext = inst->t0;              // when the next period starts
      inst->on = false;
   }
   inst->kick = true;
}
out = inst->on;''','''
extern "C" __declspec(dllexport) double MaxExtStepSize(struct sNAME *inst, double t)
{
   const double ttol = 1e-9;
   if(inst->kick) return ttol;             // let the new output reach the circuit at once
   double left = inst->tnext - inst->now;  // time to the next edge
   return left > ttol ? left : ttol;
}
''')
block(D48,"sar8","logic of an 8-bit successive-approximation ADC","clk (input, Boolean), vin, vdac (inputs, double), b7 to b0 (outputs, Boolean), vout (output, double)",'''bool   last;     // clock at the last point
int    step;     // 0: sample, 1 to 8: decide bit 7 to bit 0
int    code;     // code under test
int    result;   // last finished code
double hold;     // sampled input voltage''',[bb("clk",I),dd("vin",I),dd("vdac",I)]+[bb(f"b{k}",O) for k in range(7,-1,-1)]+[dd("vout",O)],"",'''if(clk && !inst->last)                     // rising edge of the clock
{
   if(inst->step == 0)
   {
      inst->hold = vin;                    // sample and hold
      inst->code = 128;                    // first guess: only bit 7
      inst->step = 1;
   }
   else
   {
      int bit = 8 - inst->step;            // the bit that is on trial
      if(inst->hold < vdac) inst->code &= ~(1 << bit);      // too high: drop it
      if(bit > 0)
      {
         inst->code |= 1 << (bit - 1);     // try the next bit
         inst->step = inst->step + 1;
      }
      else
      {
         inst->result = inst->code;        // finished
         inst->step = 0;
      }
   }
}
inst->last = clk;
b7 = (inst->code >> 7) & 1;
b6 = (inst->code >> 6) & 1;
b5 = (inst->code >> 5) & 1;
b4 = (inst->code >> 4) & 1;
b3 = (inst->code >> 3) & 1;
b2 = (inst->code >> 2) & 1;
b1 = (inst->code >> 1) & 1;
b0 = (inst->code >> 0) & 1;
vout = inst->result*1.8/256;''',TR%("      union uData keep[12];                // Trunc() must not change the outputs\n      int i;\n      for(i = 3; i < 12; i++) keep[i] = data[i];","tmp.last != inst->last","      for(i = 3; i < 12; i++) data[i] = keep[i];"))
block(D49,"buckctl","digital controller for a buck converter","vfb (input, double), gate (output, Boolean), duty (output, double). Parameters VREF and FSW",'''bool   on;      // output state
bool   kick;    // an edge happened at the last point
double t0;      // start of this period
double tnext;   // time of the next edge
double now;     // time of the last point
double e1;      // error one period ago
double sum;     // integral part
double d;       // duty cycle of this period''',[dd("vfb",I),dd("VREF",Q),dd("FSW",Q),bb("gate",O),dd("duty",O)],"",'''const double KP = 0.23, KI = 0.0078, KD = 1.7;
const double TSOFT = 500e-6;               // soft start
inst->now = t;
inst->kick = false;
while(t >= inst->tnext - 1e-15)
{
   if(!inst->on)                           // a new period starts: run the control law once
   {
      double ref = t < TSOFT ? VREF*t/TSOFT : VREF;
      double e = ref - vfb;
      double u = KP*e + inst->sum + KI*e + KD*(e - inst->e1);
      inst->e1 = e;
      if(u > 0.01 && u < 0.90) inst->sum += KI*e;     // no wind-up at the limits
      if(u < 0.01) u = 0.01;
      if(u > 0.90) u = 0.90;
      inst->d = u;
      inst->t0 = inst->tnext;
      inst->tnext = inst->t0 + u/FSW;
      inst->on = true;
   }
   else                                    // the on time is over
   {
      inst->t0 = inst->t0 + 1/FSW;
      inst->tnext = inst->t0;
      inst->on = false;
   }
   inst->kick = true;
}
gate = inst->on;
duty = inst->d;''','''
extern "C" __declspec(dllexport) double MaxExtStepSize(struct sNAME *inst, double t)
{
   const double ttol = 1e-9;
   if(inst->kick) return ttol;
   double left = inst->tnext - inst->now;
   return left > ttol ? left : ttol;
}
''')
SH='''#include <stdlib.h>
#include <string.h>
#define __declspec(x)
#define __stdcall
#define bzero q_bzero        // Linux already has a bzero
'''
def test(path,name,doc,body): open(f"{path}test_{name}.cpp","w").write(f"// Test of {name}.cpp without QSPICE. In WSL or Linux:\n//   g++ -o test_{name} test_{name}.cpp && ./test_{name}{doc}\n"+SH+f'#include "{name}.cpp"\n#include "qhost.h"\n\n'+body.strip("\n")+"\n")
osc='''
static FILE *f; static double lastup, period, vmax, vmin = 9, old;
static void probe(Host &h) {
   double v = h.v(1), o = h.v(3);
   fprintf(f, "%.9g,%.6g,%.6g\\n", h.t, v, o);
   if (h.t > 1e-3) { if (v > vmax) vmax = v; if (v < vmin) vmin = v; }
   if (old < 2.5 && o >= 2.5) { if (lastup > 0) period = h.t - lastup; lastup = h.t; }
   old = o;
}
int main(int argc, char **argv) {
   bzero = qh_bzero; Display = qh_print; f = fopen("NAME.csv", "w");
   Host h(3);                                       // nodes: 1 cap, 2 block output, 3 osc
   h.dtmax = argc > 1 ? atof(argv[1]) : 1e-6;
   Block<sUP> b(NAME, 0, TRUNC);
   b.input(1, DBL_); b.param(3.0); b.param(2.0); b.output(h, 2, DBL_);
   h.R(2, 0, 1e9); h.E(3, 0, 2, 0, 1);              // E1: buffer behind the output
   h.R(3, 1, 10e3); h.C(1, 0, 10e-9);
   run(h, b, 3e-3, probe); fclose(f);
   printf("longest step %.3g s: period %.5g us, cap from %.4f V to %.4f V, %ld steps\\n", h.dtmax, period*1e6, vmin, vmax, h.steps);
   return 0;
}'''
nt=" 1e-6\n// The number is the longest allowed time step in seconds."
test(D46,"schmitt",nt,osc.replace("NAME","schmitt").replace("UP","SCHMITT").replace("TRUNC","0")); test(D47,"schmitt2",nt,osc.replace("NAME","schmitt2").replace("UP","SCHMITT2").replace("TRUNC","Trunc"))
test(D47,"pwm"," 0.25 5e-6\n// Numbers: duty cycle, longest time step.",'''
static FILE *f; static double area, t0, tl, vmax, vmin = 9, vl;
static void probe(Host &h) {
   double v = h.v(3); fprintf(f, "%.9g,%.6g,%.6g\\n", h.t, h.v(2), v);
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
   printf("duty %.4g: average %.5f V, ripple %.2f mV, %ld steps\\n", duty, area/(tl-t0), 1e3*(vmax-vmin), h.steps);
   return 0;
}''')
test(D48,"sar8"," 1\n// The number is ROUT in ohms.",'''
static double VIN = 0; static double wclk(double t) { double p = fmod(t, 1e-6); return t > 0 && p > 0.5e-6 ? 1.8 : 0; }
static double wvin(double) { return VIN; }
static double wsin(double t) { return 0.9 + 0.85*sin(2*3.14159265358979*5e3*t); }
static double vo; static FILE *f;
static void probe(Host &h) { vo = h.v(11); if (f) fprintf(f, "%.9g,%.6g,%.6g,%.6g\\n", h.t, h.v(2), h.v(10), vo); }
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
      fprintf(g, "%d,%d\\n", k, c); if (c != k) bad++; if (abs(c-k) > abs(worst)) worst = c-k;
   }
   fclose(g); printf("ROUT %g ohm: %d wrong codes, largest error %d LSB\\n", rout, bad, worst);
   f = fopen("sar8.csv", "w"); convert(rout, wsin, 220e-6); fclose(f);
   return 0;
}''')
test(D49,"buckctl"," 47e-6\n// The number is the output capacitor in farads.",'''
static double load(double t) { return t > 1.0e-3 && t < 1.5e-3 ? 2.5 : 0.5; }      // current step
static FILE *f; static int il; static double vmin = 9, vmax, v0, rmax, rmin = 9;
static void probe(Host &h) {
   double v = h.v(5); fprintf(f, "%.9g,%.6g,%.6g,%.6g\\n", h.t, v, h.branch(il), h.v(6));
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
   printf("steady %.4f V, ripple %.1f mV, dip %.0f mV, overshoot %.0f mV, %ld steps\\n", (rmax+rmin)/2, 1e3*(rmax-rmin), 1e3*(3.3-vmin), 1e3*(vmax-3.3), h.steps);
   return 0;
}''')
import shutil
for d in(D47,D48,D49): shutil.copy(D46+"qhost.h",d)
