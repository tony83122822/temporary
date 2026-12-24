// schmitt2.cpp: comparator with hysteresis and Trunc()
// Ports, in this order: in (input), out (output), all float (64 bit double). Parameters VHI and VLO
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

struct sSCHMITT2
{
   bool high;   // the memory of the block: is the output high?
};

extern "C" __declspec(dllexport) void schmitt2(struct sSCHMITT2 **opaque, double t, union uData *data)
{
   double in = data[0].d; // input
   double VHI = data[1].d; // input parameter
   double VLO = data[2].d; // input parameter
   double &out = data[3].d; // output

   if(!*opaque)
   {
      *opaque = (struct sSCHMITT2 *) malloc(sizeof(struct sSCHMITT2));
      bzero(*opaque, sizeof(struct sSCHMITT2));
      (*opaque)->high = true;   // start with the output high
   }
   struct sSCHMITT2 *inst = *opaque;

// Implement module evaluation code here:
   if(inst->high && in > VHI) inst->high = false;
   else if(!inst->high && in < VLO) inst->high = true;
   out = inst->high ? 5.0 : 0.0;
}

extern "C" __declspec(dllexport) void Trunc(
   struct sSCHMITT2 *inst, double t, union uData *data, double *timestep)
{
   const double ttol = 1e-9;               // how exactly the edge must be found
   if(*timestep > ttol)
   {
      double &out = data[3].d;
      const double _out = out;             // Trunc() must not change the outputs
      struct sSCHMITT2 tmp = *inst;            // try the step on a copy
      struct sSCHMITT2 *p = &tmp;
      schmitt2(&p, t, data);
      if(tmp.high != inst->high) *timestep = ttol;   // something would change: ask for a short step
      out = _out;
   }
}

extern "C" __declspec(dllexport) void Destroy(struct sSCHMITT2 *inst)
{
   free(inst);
}
