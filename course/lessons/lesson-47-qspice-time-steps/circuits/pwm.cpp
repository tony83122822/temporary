// pwm.cpp: pulse-width modulator that knows its next edge
// Ports, in this order: duty (input, double), out (output, Boolean). Parameter FSW in Hz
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

struct sPWM
{
   bool   on;     // output state
   bool   kick;   // an edge happened at the last point
   double t0;     // start of this period
   double tnext;  // time of the next edge
   double now;    // time of the last point
};

extern "C" __declspec(dllexport) void pwm(struct sPWM **opaque, double t, union uData *data)
{
   double duty = data[0].d; // input
   double FSW = data[1].d; // input parameter
   bool &out = data[2].b; // output

   if(!*opaque)
   {
      *opaque = (struct sPWM *) malloc(sizeof(struct sPWM));
      bzero(*opaque, sizeof(struct sPWM));
   }
   struct sPWM *inst = *opaque;

// Implement module evaluation code here:
   inst->now = t;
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
   out = inst->on;
}

extern "C" __declspec(dllexport) double MaxExtStepSize(struct sPWM *inst, double t)
{
   const double ttol = 1e-9;
   if(inst->kick) return ttol;             // let the new output reach the circuit at once
   double left = inst->tnext - inst->now;  // time to the next edge
   return left > ttol ? left : ttol;
}

extern "C" __declspec(dllexport) void Destroy(struct sPWM *inst)
{
   free(inst);
}
