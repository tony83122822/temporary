// qhost.h: run a QSPICE C++ block without QSPICE.
// It solves a small linear circuit (R, C, L, sources) and calls the block
// the way QSPICE is documented to do it:
//   - the block sees the node voltages at each accepted time point
//   - its outputs reach the circuit one time step later, through ROUT
//   - Trunc() may ask for a shorter step, MaxExtStepSize() limits the next one
// This is a teaching model. QSPICE picks its own steps, so single points differ.
//
// Use: include the block's .cpp first, then this file. See the test_*.cpp files.
#ifndef QHOST_H
#define QHOST_H
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdarg.h>
#include <math.h>
#include <vector>

static void qh_bzero(void *p, unsigned int n) { memset(p, 0, n); }
static void qh_print(const char *f, ...) { va_list a; va_start(a, f); vprintf(f, a); va_end(a); }

typedef double (*Wave)(double t);

struct Host {
   struct El { char k; int a, b, c, d, br; double v, i, u; Wave w; };
   std::vector<El> e; int nn; std::vector<double> x;
   double t, dtmax, dtmin; long steps, rejected;
   Host(int nodes) : nn(nodes), t(0), dtmax(1e-6), dtmin(1e-9), steps(0), rejected(0) {}
   int add(char k, int a, int b, double v, Wave w = 0, int c = 0, int d = 0)
      { El q; q.k=k; q.a=a; q.b=b; q.c=c; q.d=d; q.br=-1; q.v=v; q.i=0; q.u=0; q.w=w; e.push_back(q); return (int)e.size()-1; }
   void R(int a, int b, double r) { add('R', a, b, r); }
   void C(int a, int b, double c, double u0 = 0) { e[add('C', a, b, c)].u = u0; }
   int  L(int a, int b, double l) { return add('L', a, b, l); }
   int  V(int a, int b, double v, Wave w = 0) { return add('V', a, b, v, w); }
   void E(int a, int b, int c, int d, double gain) { add('E', a, b, gain, 0, c, d); }
   void I(int a, int b, double v, Wave w = 0) { add('I', a, b, v, w); }
   double v(int n) const { return n ? x[n-1] : 0; }
   double branch(int k) const { return e[k].i; }

   // one step of length h (h = 0: starting point); backward Euler or trapezoidal
   std::vector<double> solve(double h, bool trap, const std::vector<double> &src) {
      int n = nn; size_t k; double g = trap ? 2 : 1;
      for (k = 0; k < e.size(); k++) { char q = e[k].k; if (q=='V' || q=='E' || q=='L' || (q=='C' && h==0)) e[k].br = n++; }
      std::vector<std::vector<double> > A(n, std::vector<double>(n+1, 0.0));
      for (k = 0; k < e.size(); k++) {
         El &q = e[k]; int a = q.a-1, b = q.b-1, r = q.br;
         if (q.k=='R' || (q.k=='C' && h>0)) {
            double y = q.k=='R' ? 1/q.v : g*q.v/h;
            if (a>=0) A[a][a]+=y;
            if (b>=0) A[b][b]+=y;
            if (a>=0 && b>=0) { A[a][b]-=y; A[b][a]-=y; }
            if (q.k=='C') { double s = y*q.u + (trap ? q.i : 0); if (a>=0) A[a][n]+=s; if (b>=0) A[b][n]-=s; }
         } else if (q.k=='I') { if (a>=0) A[a][n]-=src[k]; if (b>=0) A[b][n]+=src[k]; }
         else {
            if (a>=0) { A[a][r]+=1; A[r][a]+=1; }
            if (b>=0) { A[b][r]-=1; A[r][b]-=1; }
            if (q.k=='V') A[r][n] = src[k];
            if (q.k=='C') A[r][n] = q.u;
            if (q.k=='E') { if (q.c) A[r][q.c-1]-=q.v; if (q.d) A[r][q.d-1]+=q.v; }
            if (q.k=='L') {
               if (h==0) { int j; for (j=0;j<=n;j++) A[r][j]=0; A[r][r]=1; A[r][n]=q.i; }
               else { double y = g*q.v/h; A[r][r]-=y; A[r][n] = -y*q.i - (trap ? q.u : 0); }
            }
         }
      }
      for (int c = 0; c < n; c++) {
         int p = c; for (int r = c+1; r < n; r++) if (fabs(A[r][c]) > fabs(A[p][c])) p = r;
         if (fabs(A[p][c]) < 1e-18) { printf("qhost: a node is not connected (column %d)\n", c+1); exit(1); }
         A[c].swap(A[p]);
         for (int r = 0; r < n; r++) if (r != c && A[r][c] != 0) { double f = A[r][c]/A[c][c]; for (int j = c; j <= n; j++) A[r][j] -= f*A[c][j]; }
      }
      std::vector<double> y(n); for (int c = 0; c < n; c++) y[c] = A[c][n]/A[c][c];
      return y;
   }
   void accept(const std::vector<double> &y, double h, bool trap) {
      for (size_t k = 0; k < e.size(); k++) {
         El &q = e[k]; double u = (q.a ? y[q.a-1] : 0) - (q.b ? y[q.b-1] : 0);
         if (q.k=='C') { q.i = h>0 ? (trap ? 2 : 1)*q.v/h*(u-q.u) - (trap ? q.i : 0) : 0; q.u = u; }
         else if (q.k=='L') { q.i = y[q.br]; q.u = u; }
         else if (q.br >= 0) q.i = y[q.br];
      }
      x.assign(y.begin(), y.begin()+nn);
   }
};

enum { BOOL_, DBL_ };
struct Pin { int node, type; int src; Pin(int n, int t) : node(n), type(t), src(-1) {} };

// S is the block's struct type
template<class S> struct Block {
   typedef void (*Eval)(S **, double, union uData *);
   typedef double (*MaxS)(S *, double);
   typedef void (*TruncF)(S *, double, union uData *, double *);
   Eval eval; MaxS maxs; TruncF trunc; S *inst;
   std::vector<Pin> in, out; std::vector<double> par; std::vector<union uData> d;
   double REF, VHIGH, ROUT;
   Block(Eval e, MaxS m, TruncF t) : eval(e), maxs(m), trunc(t), inst(0), REF(0.5), VHIGH(1), ROUT(1000) {}
   void input(int node, int type) { in.push_back(Pin(node, type)); }
   void param(double v) { par.push_back(v); }
   void output(Host &h, int node, int type) {        // a source and ROUT in series
      Pin p(node, type); int k = ++h.nn; p.src = h.V(k, 0, 0); h.R(k, node, ROUT); out.push_back(p);
   }
   size_t base() const { return in.size() + par.size(); }
   void load(const std::vector<double> &y) {
      for (size_t k = 0; k < in.size(); k++) { double v = in[k].node ? y[in[k].node-1] : 0; if (in[k].type==BOOL_) d[k].b = v > REF; else d[k].d = v; }
      for (size_t k = 0; k < par.size(); k++) d[in.size()+k].d = par[k];
   }
   double level(size_t k) const { return out[k].type==BOOL_ ? (d[base()+k].b ? VHIGH : 0) : d[base()+k].d; }
};

// run to tstop; probe() is called at every accepted point
template<class S> void run(Host &h, Block<S> &b, double tstop, void (*probe)(Host &)) {
   union uData z; memset(&z, 0, sizeof z); b.d.assign(b.base()+b.out.size(), z);
   std::vector<double> s(h.e.size(), 0.0), y; size_t k; double dt = h.dtmin; bool trap = false;
   #define SOURCES(T) for (k=0;k<h.e.size();k++) if (h.e[k].k=='V'||h.e[k].k=='I') s[k]=h.e[k].w?h.e[k].w(T):h.e[k].v; for (k=0;k<b.out.size();k++) s[b.out[k].src]=b.level(k);
   h.t = 0; SOURCES(0.0) y = h.solve(0, false, s); h.accept(y, 0, false); b.load(y); b.eval(&b.inst, 0, &b.d[0]);
   if (probe) probe(h);
   while (h.t < tstop) {
      double lim = b.maxs ? b.maxs(b.inst, h.t) : 1e308; double step = dt;
      if (step > h.dtmax) step = h.dtmax;
      if (step > lim) step = lim;
      if (step < 1e-15) step = 1e-15;
      for (;;) {
         SOURCES(h.t+step) y = h.solve(step, trap, s); b.load(y);
         double want = step; if (b.trunc) b.trunc(b.inst, h.t+step, &b.d[0], &want);
         if (want >= step || step <= h.dtmin) break;
         h.rejected++; step = step/4 > want ? step/4 : want;      // too long: go back and try a shorter step
      }
      h.accept(y, step, trap); h.t += step; h.steps++;
      std::vector<double> o; for (k = 0; k < b.out.size(); k++) o.push_back(b.level(k));
      b.eval(&b.inst, h.t, &b.d[0]);
      bool ch = false; for (k = 0; k < b.out.size(); k++) if (fabs(b.level(k)-o[k]) > 1e-6*(fabs(o[k])+1)) ch = true;
      trap = !ch; dt = ch ? h.dtmin : step*2;
      if (probe) probe(h);
   }
   #undef SOURCES
}
#endif
