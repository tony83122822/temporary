/* Chapter 21: host-only illustrative constant line-EMF pair, not firmware.
 * j >= 0 = rectifier current into DC link; source cannot sink.
 * No commutation, mechanical dynamics, ESR/ESL, phase mutual L or gate timing.
 * Energy supplied by constant-EMF source represents externally imposed motion.
 */
#include <math.h>
#include <stdio.h>
#include <stdlib.h>

typedef struct {double v, j, peak_v, peak_j, shaft, diode, copper, dump, residual;} Result;
static Result run(double emf, double j0, double duration, double dump_r, double on, double off) {
    const double C=660e-6, L=600e-6, R=.4, vd=.7, dt=1e-7;
    Result x={.v=12,.j=j0,.peak_v=12,.peak_j=j0};
    const double initial=.5*C*x.v*x.v+.5*L*x.j*x.j;
    int braking=0;
    for (long k=0;k<lround(duration/dt);++k) {
        if(dump_r>0) {
            if(x.v>=on) braking=1;
            else if(x.v<=off) braking=0;
        }
        const double oldj=x.j, oldv=x.v;
        const double dj=(emf-oldv-2*vd-R*oldj)/L;
        x.j=fmax(0,oldj+dt*dj);
        const double jmean=(oldj+x.j)/2;
        const double idump=braking?oldv/dump_r:0;
        x.v+=dt*(jmean-idump)/C;
        x.shaft+=dt*emf*jmean;
        x.diode+=dt*2*vd*jmean;
        x.copper+=dt*R*jmean*jmean;
        x.dump+=dt*idump*(oldv+x.v)/2;
        x.peak_v=fmax(x.peak_v,x.v);
        x.peak_j=fmax(x.peak_j,x.j);
    }
    x.residual=.5*C*x.v*x.v+.5*L*x.j*x.j+x.diode+x.copper+x.dump-initial-x.shaft;
    return x;
}
static void check(int ok,const char *msg) {
    if(!ok){fprintf(stderr,"FAIL %s\n",msg);exit(1);}
}
static void report(const char *name,Result x) {
    printf("%s, %.6f, %.6f, %.6f, %.6f, %.6f, %.9f\n",name,x.v,x.peak_v,x.peak_j,x.shaft,x.dump,x.residual);
    check(fabs(x.residual)<1e-4,"energy balance (Euler tolerance)");
}
int main(void) {
    puts("case, V_final, V_peak, I_peak_A, shaft_J, dump_J, residual_J");
    Result a=run(8,0,.005,0,0,0);
    Result b=run(8,5,.005,0,0,0);
    Result c=run(18,0,.020,0,0,0);
    Result d=run(18,0,.020,1,13,12.8);
    Result e=run(18,0,.020,10,13,12.8);
    report("subthreshold coast",a);
    report("inductive tail",b);
    report("external overspeed",c);
    report("ideal dump stronger",d);
    report("ideal dump undersized",e);
    check(fabs(a.v-12)<1e-10 && a.peak_j==0,"coast below threshold");
    check(b.peak_v>12.6,"inductive energy can raise bus");
    check(c.peak_v>16,"diode rectification");
    check(d.peak_v<13.02 && d.dump>0,"ideal dump holds illustrative threshold");
    check(e.peak_v>15,"threshold alone is insufficient");
    return 0;
}
