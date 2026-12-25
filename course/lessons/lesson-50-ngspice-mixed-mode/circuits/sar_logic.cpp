// sar_logic.cpp: the SAR logic of lesson 48 as a program that ngspice starts.
// Compile in WSL or Linux:  g++ -O2 -o sar_logic sar_logic.cpp
// ngspice sends the time and the input bits at every rising clock edge.
// The program answers with the output bits. All data goes through stdin and stdout.
#include <stdio.h>
#include <unistd.h>
#include <string.h>
#ifdef _WIN32
#include <fcntl.h>
#include <io.h>
#endif

struct Sar { int step, code, result; };

static bool readall(void *p, size_t n)
{
   char *c = (char *) p;
   while(n) { ssize_t k = read(0, c, n); if(k <= 0) return false; c += k; n -= k; }
   return true;
}

int main()
{
   const int NIN = 1, NOUT = 17;                    // cmp in; b7..b0, sample, r7..r0 out
#ifdef _WIN32
   _setmode(0, _O_BINARY); _setmode(1, _O_BINARY);    // the pipe carries raw bytes
#endif
   unsigned char head[3];                           // version, inputs, outputs
   if(!readall(head, 3)) return 1;
   if(head[0] != 1 || head[1] != NIN || head[2] != NOUT) { fprintf(stderr, "sar_logic: wrong number of pins\n"); return 1; }
   if(write(1, head, 3) != 3) return 1;             // the same header back means "ready"

   Sar s; memset(&s, 0, sizeof s);
   unsigned char in[9];                             // 8 bytes time, 1 byte input bits
   while(readall(in, 9))
   {
      double t; memcpy(&t, in, 8);
      bool high = in[8] & 1;                        // comparator: held input is above the DAC
      if(t < 0) memset(&s, 0, sizeof s);            // a negative time means reset

      if(s.step == 0) { s.code = 128; s.step = 1; }
      else
      {
         int bit = 8 - s.step;
         if(!high) s.code &= ~(1 << bit);
         if(bit > 0) { s.code |= 1 << (bit - 1); s.step++; }
         else { s.result = s.code; s.step = 0; }
      }
      int sample = s.step == 0;                     // the switch is closed until the next edge
      unsigned int o = 0; int k;                    // the first pin of the list is bit 0
      for(k = 0; k < 8; k++) o |= ((s.code >> (7 - k)) & 1u) << k;
      o |= (unsigned) sample << 8;
      for(k = 0; k < 8; k++) o |= ((s.result >> (7 - k)) & 1u) << (9 + k);
      unsigned char out[3] = { (unsigned char) o, (unsigned char)(o >> 8), (unsigned char)(o >> 16) };
      if(write(1, out, 3) != 3) return 1;
   }
   return 0;
}
