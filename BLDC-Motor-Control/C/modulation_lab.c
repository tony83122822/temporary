/* Ch.25 common-mode injection and sampling windows: purely analytical.
 * Center carrier, fixed duty within each period, ideal complementary legs.
 * Synthetic timing assumptions, not a board configuration or timing proof.
 */
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdbool.h>
static const double pi=3.14159265358979323846,root3=1.7320508075688772;
static const double period=50e-6, pre=1.5e-6, post=1e-6;
typedef struct {double two_ok,three_ok,one_shunt_ok,edge_count,worst_two;} Stats;
static void check(bool yes,const char *msg){if(!yes){fprintf(stderr,"FAIL %s\n",msg);exit(1);}}
static void sort3(double x[3]){
    for(int i=0;i<3;i++)for(int j=i+1;j<3;j++)if(x[i]>x[j]){double a=x[i];x[i]=x[j];x[j]=a;}
}
static void duty(double angle,double m,bool dpwm,double d[3]){
    double a=m/root3*cos(angle),b=m/root3*sin(angle);
    double x[3]={a,(-a+root3*b)/2,(-a-root3*b)/2};
    double hi=fmax(x[0],fmax(x[1],x[2])),lo=fmin(x[0],fmin(x[1],x[2]));
    double z=dpwm?(fabs(hi)>=fabs(lo)?.5-hi:-.5-lo):-(hi+lo)/2;
    for(int k=0;k<3;k++)d[k]=fmax(0,fmin(1,.5+x[k]+z));
}
static Stats measure(double m,bool dpwm) {
    Stats s={.worst_two=period};
    enum { N=3600 };
    for(int k=0;k<N;k++){
        double th=2*pi*k/N,d[3],baseline[3];duty(th,m,dpwm,d);duty(th,m,false,baseline);
        for(int j=0;j<3;j++)check(fabs((d[j]-d[(j+1)%3])-(baseline[j]-baseline[(j+1)%3]))<1e-12,"same normalized line voltage");
        int usable=0;
        for(int j=0;j<3;j++){
            double half=period*(1-d[j])/2;
            /* At the carrier peak; clamped low (d=0) has no switching
             * edges within the period. A clamped high has no low-side window. */
            if(half>=fmax(pre,post))usable++;
            if(d[j]>1e-10&&d[j]<1-1e-10)s.edge_count+=2;
        }
        s.two_ok+=usable>=2;s.three_ok+=usable==3;
        double sorted[3]={d[0],d[1],d[2]};sort3(sorted);
        double mid_half=period*(1-sorted[1])/2;
        s.worst_two=fmin(s.worst_two,mid_half);
        /* Ideal single-shunt, each half-carrier has two active-vector dwell
         * periods; both must cover blanking + acquisition, same gaps for DPWM. */
        double w1=period/2*(sorted[1]-sorted[0]),w2=period/2*(sorted[2]-sorted[1]);
        s.one_shunt_ok+=(w1>=pre+post&&w2>=pre+post);
    }
    s.two_ok/=N;s.three_ok/=N;s.one_shunt_ok/=N;s.edge_count/=N;
    return s;
}
int main(void){
    puts("modulation,method,two_low_side_pct,three_low_side_pct,single_shunt_two_vectors_pct,edges_per_carrier,worst_second_half_window_us");
    const double ms[]={.1,.5,.9,.98};
    for(unsigned k=0;k<sizeof(ms)/sizeof(ms[0]);k++){
        Stats a=measure(ms[k],false),b=measure(ms[k],true);
        check(b.edge_count<=a.edge_count+1e-9,"DPWM ideal edge reduction");
        check(fabs(a.one_shunt_ok-b.one_shunt_ok)<1e-12,"same dwell gaps");
        for(int i=0;i<2;i++){Stats s=i?b:a;printf("%.2f,%s,%.3f,%.3f,%.3f,%.4f,%.4f\n",ms[k],i?"DPWM":"SVPWM",100*s.two_ok,100*s.three_ok,100*s.one_shunt_ok,s.edge_count,s.worst_two*1e6);}
    }
    return 0;
}
