/* Ch.26 sensorless replay: synthetic sinusoidal SPMSM at imposed speed.
 * Known voltage + measured phase currents (model-reconstructed voltage in
 * baseline); separate passive EMF measurement is a different sensing group.
 * No rotor angle fed to either current observer or PLL. No hardware I/O.
 */
#include <math.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
typedef struct {double a,b;} V;
typedef struct {double x[5],P[5][5];} EKF;
typedef struct {V ih,z;double phase,w;bool initialized;} SMO;
typedef struct {double phase,w;bool initialized;} PLL;
typedef struct {double w2,a2;unsigned n,valid,drop_valid;} Score;
static const double pi=3.14159265358979323846,dt=50e-6,L=.0005,R=.3,psi=.006;
enum{PP=4,N=12000,FIRST=6000};
static uint32_t rng;
static double noise(double a){rng=1664525u*rng+1013904223u;return a*(2.0*(rng>>8)/16777215.0-1.0);}
static double sat(double x){return fmax(-1,fmin(1,x));}
static double wrap(double x){return remainder(x,2*pi);}
static double mag(V x){return hypot(x.a,x.b);}
static V rot(V x,double t){return(V){cos(t)*x.a-sin(t)*x.b,sin(t)*x.a+cos(t)*x.b};}
/* Five-state full-current EKF: i_alpha,i_beta,e_alpha,e_beta,omega_e.
 * Euler i, exact e rotation, random-walk speed. Scalar current corrections.
 */
static void ekf_init(EKF *k){
    *k=(EKF){0};
    double p[5]={1,1,4,4,40000};
    for(int i=0;i<5;i++)k->P[i][i]=p[i];
}
static void ekf_step(EKF *k,V v,V i,bool fresh){
    double h=dt/L,a=1-R*h,theta=k->x[4]*dt,c=cos(theta),s=sin(theta);
    double ea=c*k->x[2]-s*k->x[3],eb=s*k->x[2]+c*k->x[3];
    double f[5][5]={{a,0,-h,0,0},{0,a,0,-h,0},{0,0,c,-s,-dt*eb},{0,0,s,c,dt*ea},{0,0,0,0,1}};
    double q[5]={1e-5,1e-5,2e-4,2e-4,2.0},A[5][5]={{0}},p[5][5]={{0}};
    k->x[0]=a*k->x[0]+h*(v.a-k->x[2]);k->x[1]=a*k->x[1]+h*(v.b-k->x[3]);k->x[2]=ea;k->x[3]=eb;
    for(int j=0;j<5;j++)for(int l=0;l<5;l++)for(int m=0;m<5;m++)A[j][l]+=f[j][m]*k->P[m][l];
    for(int j=0;j<5;j++)for(int l=0;l<5;l++){for(int m=0;m<5;m++)p[j][l]+=A[j][m]*f[l][m];if(j==l)p[j][l]+=q[j];}
    if(fresh)for(int ch=0;ch<2;ch++){
        double gain[5],row[5],innov=(ch?i.b:i.a)-k->x[ch];
        double S=p[ch][ch]+.0001;
        for(int j=0;j<5;j++){gain[j]=p[j][ch]/S;row[j]=p[ch][j];k->x[j]+=gain[j]*innov;}
        for(int j=0;j<5;j++)for(int l=0;l<5;l++)p[j][l]-=gain[j]*row[l];
    }
    for(int j=0;j<5;j++)for(int l=0;l<5;l++)k->P[j][l]=(p[j][l]+p[l][j])/2;
}
/* Saturated sliding correction and filtered switching estimate.
 * Update uses previous known voltage and previous measured current. */
static void smo_step(SMO *o,V v,V prev_i){
    double za=6*sat((o->ih.a-prev_i.a)/.6),zb=6*sat((o->ih.b-prev_i.b)/.6);
    o->ih.a+=dt/L*(v.a-R*o->ih.a-za);o->ih.b+=dt/L*(v.b-R*o->ih.b-zb);
    double gain=1-exp(-dt*2200);
    o->z.a+=gain*(za-o->z.a);o->z.b+=gain*(zb-o->z.b);
}
/* Type-II phase tracker estimates signed electrical frequency from rotating
 * EMF; sign remains ambiguous when EMF amplitude is too small. */
static void pll_step(PLL *p,V e,bool fresh){
    if(!fresh||mag(e)<.12){p->initialized=false;p->w=0;return;}
    double phase=atan2(e.b,e.a);
    if(!p->initialized){p->phase=phase;p->w=0;p->initialized=true;return;}
    double err=wrap(phase-p->phase);
    p->w+=dt*40000*err;
    p->phase=wrap(p->phase+dt*(p->w+400*err));
}
static void score(Score *s,double w,double angle,double truth_w,double theta,bool ok,bool dropout){
    if(dropout&&ok)s->drop_valid++;
    if(!ok)return;
    s->valid++;s->w2+=pow((w-truth_w)*60/(2*pi*PP),2);s->a2+=pow(wrap(angle-theta)*180/pi,2);
}
static void report(const char *name,const char *method,Score s){
    printf("%s,%s,%.3f,",name,method,100.0*s.valid/s.n);
    if(s.valid)printf("%.4f,%.4f,",sqrt(s.w2/s.valid),sqrt(s.a2/s.valid));
    else printf("NA,NA,");
    printf("%u\n",s.drop_valid);
}
static void check(bool v,const char*m){if(!v){fprintf(stderr,"FAIL %s\n",m);exit(1);}}
static void test(const char *name,double rpm,double rtrue,bool coast,bool dropout){
    double w=rpm*2*pi/60*PP,th=.4;
    V cur={0},prev_i={0},prev_v={0};EKF k;ekf_init(&k);SMO o={0};PLL sp={0},bp={0};Score s[3]={{0}};
    unsigned streak=0,passive_streak=0;
    rng=7;
    for(int j=0;j<N;j++){
        V real_e=rot((V){0,psi*w},th);
        /* Fixed, independent sinusoidal test voltage. No observer drives plant. */
        V volt=rot((V){-L*w*1.2,rtrue*1.2+psi*w},th);
        if(coast){cur=(V){0,0};volt=(V){0,0};}
        V meas={cur.a+noise(.012),cur.b+noise(.012)};
        V passive={real_e.a+noise(.02),real_e.b+noise(.02)};
        bool drop=dropout&&j>=8000&&j<8500;
        /* Baseline current model is not valid during physical Hi-Z. */
        bool fresh=!drop&&!coast;
        if(j&&fresh&&streak){smo_step(&o,prev_v,prev_i);ekf_step(&k,prev_v,meas,true);}
        if(!fresh){streak=0;ekf_init(&k);o=(SMO){0};}
        else {if(!streak){o.ih=meas;k.x[0]=meas.a;k.x[1]=meas.b;}if(streak<10000)streak++;}
        pll_step(&sp,o.z,fresh);
        pll_step(&bp,passive,!drop);
        if(drop)passive_streak=0;else if(passive_streak<10000)passive_streak++;
        /* EMF phase is rotor phase +/- pi/2, plus filter lag for SMO.
         * correction is analytical approximate lag for first-order LPF;
         * no truth direction or angle used by estimates. */
        double sw=sp.w,kw=k.x[4],bw=bp.w;
        double sa=sp.phase-(sw>=0?pi/2:-pi/2)+atan(sw/2200);
        double ka=atan2(k.x[3],k.x[2])-(kw>=0?pi/2:-pi/2);
        double ba=bp.phase-(bw>=0?pi/2:-pi/2);
        if(j>=FIRST){
            for(int n=0;n<3;n++)s[n].n++;
            score(&s[0],sw,sa,w,th,fresh&&streak>400&&mag(o.z)>.25&&fabs(sw)>40,drop);
            score(&s[1],kw,ka,w,th,fresh&&streak>400&&hypot(k.x[2],k.x[3])>.25&&fabs(kw)>40,drop);
            score(&s[2],bw,ba,w,th,!drop&&passive_streak>400&&mag(passive)>.25&&fabs(bw)>40,drop);
        }
        prev_i=meas;prev_v=volt;
        if(!coast){cur.a+=dt/L*(volt.a-rtrue*cur.a-real_e.a);cur.b+=dt/L*(volt.b-rtrue*cur.b-real_e.b);}
        th=wrap(th+w*dt);
    }
    report(name,"SMO_PLL_current",s[0]);report(name,"EKF_current",s[1]);report(name,"passive_EMF_PLL",s[2]);
    for(int n=0;n<3;n++)check(s[n].drop_valid==0,"invalid during dropout");
    if(coast){check(!s[0].valid&&!s[1].valid,"Hi-Z not observable from zero current");check(s[2].valid>s[2].n*.9,"passive EMF informative");}
    if(fabs(rpm)<30)for(int n=0;n<3;n++)check(s[n].valid==0,"low EMF rejects qualification");
    if(!coast&&fabs(rpm)>500&&!dropout)for(int n=0;n<3;n++){
        check(s[n].valid>s[n].n*.9,"observable speed coverage");
        check(sqrt(s[n].w2/s[n].valid)<150,"speed RMSE sanity");
        check(sqrt(s[n].a2/s[n].valid)<35,"angle RMSE sanity");
    }
}
int main(void){
    puts("case,method,valid_pct,speed_rmse_rpm,angle_rmse_deg_e,valid_during_dropout");
    test("forward_1200",1200,.3,false,false);
    test("reverse_1200",-1200,.3,false,false);
    test("resistance_mismatch",1200,.45,false,false);
    test("dropout",1200,.3,false,true);
    test("near_zero_10",10,.3,false,false);
    test("standstill",0,.3,false,false);
    test("coast_1200",1200,.3,true,false);
    return 0;
}
