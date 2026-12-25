#include <assert.h>
#include <math.h>
#include <stdio.h>

// 01
double hz(double rpm,int p){ return rpm*p/60.; }

// 02
double eu(double uv,double vw){return (2*uv+vw)/3;}

// 03
const char *step[]={"PNZ","PZN","ZPN","NPZ","NZP","ZNP"};

// 04
int fits(double us,double margin,double slot){
    return us+margin<slot;
}

// 05
double amps(double code,double zero,double k){
    return fabs(k)>1e-9 ? (code-zero)/k : NAN;
}

// 06
double emf(double u,double r,double l,double x,
           double prev,double dt){
    return u-r*x-l*(x-prev)/dt;
}

// 07
double integ(double i,double du,double v,double lim){
    return (fabs(v)>=lim && du*v>0)?i:i+du;
}

// 08
double rstar(double uv,double vw,double wu){
    return (uv+vw+wu)/6;
}

// 09
unsigned streak(unsigned n,int ok){
    return ok ? (n<6?n+1:6) : 0;
}

// 10
double next_us(double edge,double sector){
    return edge+sector/2;
}

// 11
int latch(int old,int fault,int manual){
    return fault || (old && !manual);
}

// 12
int stale(double age,double limit,int valid){
    return !valid || !(age>=0 && age<limit);
}

// 13
double arr(double clk,int psc,double pwm){
    return clk/(2*(psc+1)*pwm);
}

// 14
double third(double a,double b,int both){
    return both ? -a-b : NAN;
}

// 15
int window(double t,double settle,double acq,double end){
    return t>=settle && t+acq<=end;
}

// 16
int unique(unsigned a,unsigned b,unsigned c){
    return a<3 && b<3 && c<3 && a!=b && b!=c && a!=c;
}

// 17
double samples(double fs,double rpm,int p){
    return fs*10/(rpm*p);
}

// 18
double rmse(double sumsq,unsigned n){
    return n?sqrt(sumsq/n):NAN;
}

int main(void){
    assert(hz(1200,7)==140);
    assert(eu(3,0)==2);
    assert(step[5][1]=='N');
    assert(fits(19,5,25) && !fits(20,5,25));
    assert(amps(1968,2048,80)==-1 && isnan(amps(1,1,0)));
    assert(fabs(emf(5,.2,.001,2,1,.001)-3.6)<1e-6);
    assert(integ(2,1,4,3)==2 && integ(2,-1,4,3)==1);
    assert(fabs(rstar(.2,.2,.2)-.1)<1e-6);
    assert(streak(5,1)==6 && streak(5,0)==0);
    assert(next_us(100,800)==500);
    assert(latch(1,0,0) && latch(0,1,1) && !latch(1,0,1));
    assert(stale(50,50,1) && stale(0,50,0) && stale(NAN,50,1));
    assert(arr(170e6,0,20e3)==4250);
    assert(third(2,-3,1)==1 && isnan(third(2,0,0)));
    assert(window(3,2,1,5) && !window(1,2,1,5));
    assert(unique(0,1,2) && !unique(0,1,1));
    assert(fabs(samples(20000,17640,7)-1.62)<.01);
    assert(rmse(25,1)==5 && isnan(rmse(0,0)));
    puts("18 labs passed");
}
