/* Ch.24 offline finite-control-set current prediction, ideal two-level VSI.
 * Synthetic stationary alpha/beta R-L-EMF, amplitude-invariant Clarke.
 * No gate switching, deadtime, observer, motor motion, battery or dump model.
 * Instantaneous power bound is model-based, NOT a hardware protection.
 */
#include <math.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
typedef struct {double a,b;} Vec;
typedef struct {int bits; Vec i_next; double p_next,p_now,cost;} Choice;
static const double R=.3,L=.0005,dt=50e-6,root3=1.7320508075688772;
static Vec voltage(int bits,double v) {
    double u=(bits&4)?v:0, w=(bits&2)?v:0, z=(bits&1)?v:0;
    return (Vec){(2*u-w-z)/3,(w-z)/root3};
}
static double sq(double x){return x*x;}
static double mag(Vec x){return hypot(x.a,x.b);}
static double power(Vec v,Vec i){return 1.5*(v.a*i.a+v.b*i.b);}
static int switches(int a,int b){unsigned x=(unsigned)(a^b);return (x&1)+((x>>1)&1)+((x>>2)&1);}
static Choice select_vector(Vec i,Vec emf,Vec ref,double bus,int old,
                            double limit,double absorption) {
    Choice best={.bits=-1,.cost=INFINITY};
    if(!isfinite(bus)||bus<=0||!isfinite(limit)||limit<=0||
       !isfinite(absorption)||absorption<0||old<0||old>7||
       !isfinite(i.a)||!isfinite(i.b)||!isfinite(emf.a)||!isfinite(emf.b)||
       !isfinite(ref.a)||!isfinite(ref.b)||mag(i)>limit) return best;
    for(int k=0;k<8;k++) {
        Vec v=voltage(k,bus);
        Vec next={i.a+dt/L*(v.a-R*i.a-emf.a),i.b+dt/L*(v.b-R*i.b-emf.b)};
        double p0=power(v,i),p1=power(v,next);
        /* Check both endpoints, not just average power. Current magnitude
         * here is a model bound on alpha/beta, not a measured phase limit. */
        if(mag(next)>limit||p0 < -absorption-1e-12||p1 < -absorption-1e-12)continue;
        double cost=sq(next.a-ref.a)+sq(next.b-ref.b)+.002*switches(old,k);
        if(cost<best.cost)best=(Choice){k,next,p1,p0,cost};
    }
    return best;
}
static void check(bool ok,const char *label){
    if(!ok){fprintf(stderr,"FAIL %s\n",label);exit(1);}
}
static void report(const char *name,Choice c){
    printf("%s,%d,%.6f,%.6f,%.6f,%.6f\n",name,c.bits,c.i_next.a,c.i_next.b,c.p_now,c.p_next);
}
int main(void){
    puts("case,vector,ia_next,ib_next,Pnow_W,Pnext_W");
    Vec i={2,0},e={0,0},ref={-1,0};
    Choice a=select_vector(i,e,ref,12,0,4,100);
    Choice b=select_vector(i,e,ref,12,0,4,0);
    report("sink_available",a);report("zero_sink",b);
    check(a.bits>=0 && a.p_now<0,"negative power admitted with sink");
    check(b.bits>=0 && b.p_now>=-1e-12 && b.p_next>=-1e-12,"zero budget enforced");
    Choice c=select_vector((Vec){0,0},(Vec){100,0},(Vec){0,0},12,0,1,0);
    report("no_feasible_vector",c);check(c.bits<0,"no feasible vector is explicit");
    check(select_vector(i,e,ref,NAN,0,4,0).bits<0,"bad input");
    /* A zero vector (000/111) actively shorts phases, not Hi-Z.
     * The supervisor must separately decide whether any torque or phase
     * current is allowed; infeasibility never means blindly apply zero. */
    check(mag(voltage(0,12))==0 && mag(voltage(7,12))==0,"two zero vectors");
    puts("PASS: power budget, infeasibility, input validation");
    return 0;
}
