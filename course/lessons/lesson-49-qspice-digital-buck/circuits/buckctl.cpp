// buckctl.cpp: digital controller for a buck converter
// Ports, in this order: vfb (input, double), gate (output, Boolean), duty (output, double). Parameters VREF and FSW
// To compile this file: in QSPICE, right click in this window > Compile DLL

#include <malloc.h>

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

struct sBUCKCTL
{
   bool   on;      // output state
   bool   kick;    // an edge happened at the last point
   double t0;      // start of this period
   double tnext;   // time of the next edge
   double now;     // time of the last point
   double e1;      // error one period ago
   double sum;     // integral part
   double d;       // duty cycle of this period
};

extern "C" __declspec(dllexport) void buckctl(struct sBUCKCTL **opaque, double t, union uData *data)
{
   double vfb = data[0].d; // input
   double VREF = data[1].d; // input parameter
   double FSW = data[2].d; // input parameter
   bool &gate = data[3].b; // output
   double &duty = data[4].d; // output

   if(!*opaque)
   {
      *opaque = (struct sBUCKCTL *) malloc(sizeof(struct sBUCKCTL));
      bzero(*opaque, sizeof(struct sBUCKCTL));
   }
   struct sBUCKCTL *inst = *opaque;

// Implement module evaluation code here:
   const double KP = 0.23, KI = 0.0078, KD = 1.7;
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
   duty = inst->d;
}

extern "C" __declspec(dllexport) double MaxExtStepSize(struct sBUCKCTL *inst, double t)
{
   const double ttol = 1e-9;
   if(inst->kick) return ttol;
   double left = inst->tnext - inst->now;
   return left > ttol ? left : ttol;
}

extern "C" __declspec(dllexport) void Destroy(struct sBUCKCTL *inst)
{
   free(inst);
}
