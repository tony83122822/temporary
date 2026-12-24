// sar8.cpp: logic of an 8-bit successive-approximation ADC
// Ports, in this order: clk (input, Boolean), vin, vdac (inputs, double), b7 to b0 (outputs, Boolean), vout (output, double)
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

struct sSAR8
{
   bool   last;     // clock at the last point
   int    step;     // 0: sample, 1 to 8: decide bit 7 to bit 0
   int    code;     // code under test
   int    result;   // last finished code
   double hold;     // sampled input voltage
};

extern "C" __declspec(dllexport) void sar8(struct sSAR8 **opaque, double t, union uData *data)
{
   bool clk = data[0].b; // input
   double vin = data[1].d; // input
   double vdac = data[2].d; // input
   bool &b7 = data[3].b; // output
   bool &b6 = data[4].b; // output
   bool &b5 = data[5].b; // output
   bool &b4 = data[6].b; // output
   bool &b3 = data[7].b; // output
   bool &b2 = data[8].b; // output
   bool &b1 = data[9].b; // output
   bool &b0 = data[10].b; // output
   double &vout = data[11].d; // output

   if(!*opaque)
   {
      *opaque = (struct sSAR8 *) malloc(sizeof(struct sSAR8));
      bzero(*opaque, sizeof(struct sSAR8));
   }
   struct sSAR8 *inst = *opaque;

// Implement module evaluation code here:
   if(clk && !inst->last)                     // rising edge of the clock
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
   vout = inst->result*1.8/256;
}

extern "C" __declspec(dllexport) void Trunc(
   struct sSAR8 *inst, double t, union uData *data, double *timestep)
{
   const double ttol = 1e-9;               // how exactly the edge must be found
   if(*timestep > ttol)
   {
      union uData keep[12];                // Trunc() must not change the outputs
      int i;
      for(i = 3; i < 12; i++) keep[i] = data[i];
      struct sSAR8 tmp = *inst;            // try the step on a copy
      struct sSAR8 *p = &tmp;
      sar8(&p, t, data);
      if(tmp.last != inst->last) *timestep = ttol;   // something would change: ask for a short step
      for(i = 3; i < 12; i++) data[i] = keep[i];
   }
}

extern "C" __declspec(dllexport) void Destroy(struct sSAR8 *inst)
{
   free(inst);
}
