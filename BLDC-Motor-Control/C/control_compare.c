/* Ch.24 closed-loop comparison: ideal sinusoidal SPMSM, not A2212 identified
 * parameters, no target I/O. All controllers share exact simulated rotor
 * angle, current & bus, same speed PI and plant. Ideal bidirectional DC source.
 * FOC resolves symmetric PWM with 20 substeps; DTC/MPC hold a vector per Ts.
 */
#include <math.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
typedef struct {double a,b;} V;
typedef struct {V i; double theta,w;} Plant;
typedef struct {double integral, id_int, iq_int; int flux_up;} Ctrl;
typedef struct {double se, te_mean, te_sq, te_err, peak_i, regen, motoring; unsigned edges, n;} Metrics;
static const double pi=3.14159265358979323846, R=.3,L=.0005,psi=.006,J=2e-5,B=.00004;
static const double bus=12,ts=50e-6,rt3=1.7320508075688772;
enum {PP=4,SUB=20,N=12000};
static double clamp(double x,double lo,double hi){return fmax(lo,fmin(hi,x));}
static double sq(double x){return x*x;}
static V dq(V x,double th){return (V){cos(th)*x.a+sin(th)*x.b,-sin(th)*x.a+cos(th)*x.b};}
static V ab(V x,double th){return (V){cos(th)*x.a-sin(th)*x.b,sin(th)*x.a+cos(th)*x.b};}
static V voltage(int k){double a=(k&4)?bus:0,b=(k&2)?bus:0,c=(k&1)?bus:0;return(V){(2*a-b-c)/3,(b-c)/rt3};}
static unsigned edges(int a,int b){int z=a^b;return (unsigned)((z&1)+((z>>1)&1)+((z>>2)&1));}
static double torque(Plant x){return 1.5*PP*psi*dq(x.i,x.theta).b;}
static V emf(Plant x){return ab((V){0,PP*x.w*psi},x.theta);}
static double ref_speed(double t){return (t<.4?1000:600)*2*pi/60;}
static double load(double t){return t<.2?.015:.035;}
static double speed_pi(Ctrl *c,Plant x,double ref){
    double err=ref-x.w,raw=.065*err+c->integral;
    double out=clamp(raw,-4,4);
    if(raw==out||(raw>4&&err<0)||(raw< -4&&err>0))c->integral=clamp(c->integral+3*ts*err,-4,4);
    return out;
}
static void duties(V v,double d[3],bool dpwm){
    double u[3]={v.a,(-v.a+rt3*v.b)/2,(-v.a-rt3*v.b)/2};
    double h=fmax(u[0],fmax(u[1],u[2])),l=fmin(u[0],fmin(u[1],u[2]));
    if(h-l>bus){double scale=bus/(h-l);for(int j=0;j<3;j++)u[j]*=scale;h*=scale;l*=scale;}
    double z=dpwm? (fabs(h)>=fabs(l)?bus/2-h:-bus/2-l):-(h+l)/2;
    for(int j=0;j<3;j++)d[j]=clamp(.5+(u[j]+z)/bus,0,1);
}
static void foc(Ctrl *c,Plant x,double iq,double d[3],bool dpwm){
    V i=dq(x.i,x.theta);double ed=-i.a,eq=iq-i.b,w=PP*x.w;
    double vd=1.6*ed+c->id_int-w*L*i.b;
    double vq=1.6*eq+c->iq_int+w*(L*i.a+psi);
    double magnitude=hypot(vd,vq),maxv=bus/rt3;
    if(magnitude>maxv){vd*=maxv/magnitude;vq*=maxv/magnitude;}
    else {c->id_int=clamp(c->id_int+700*ts*ed,-maxv,maxv);c->iq_int=clamp(c->iq_int+700*ts*eq,-maxv,maxv);}
    duties(ab((V){vd,vq},x.theta),d,dpwm);
}
static int dtc(Ctrl *c,Plant x,double iq){
    static const int vec[6]={4,6,2,3,1,5};
    V m=ab((V){psi,0},x.theta);
    V f={m.a+L*x.i.a,m.b+L*x.i.b};double fm=hypot(f.a,f.b);
    double fref=hypot(psi,L*iq);
    if(fm<fref-.00008)c->flux_up=1;
    else if(fm>fref+.00008)c->flux_up=0;
    double err=1.5*PP*psi*iq-torque(x);
    if(fabs(err)<.003)return 0;
    int sector=(int)floor((atan2(f.b,f.a)+pi/6)/(pi/3));sector=(sector%6+6)%6;
    int delta=(err>0?1:-1)*(c->flux_up?1:2);
    return vec[(sector+delta+6)%6];
}
static int mpc(Plant x,double iq,int prev){
    V e=emf(x); V ref=ab((V){0,iq},x.theta+PP*x.w*ts);
    double best=INFINITY;int selected=-1;
    for(int k=0;k<8;k++){
        V v=voltage(k);V p={x.i.a+ts/L*(v.a-R*x.i.a-e.a),x.i.b+ts/L*(v.b-R*x.i.b-e.b)};
        if(hypot(p.a,p.b)>6)continue;
        double cost=sq(p.a-ref.a)+sq(p.b-ref.b)+.012*edges(k,prev);
        if(cost<best){best=cost;selected=k;}
    }
    /* Infeasibility is an experiment failure, never a zero-vector fallback. */
    if(selected<0){fprintf(stderr,"model current limit infeasible\n");exit(1);}return selected;
}
static void step(Plant *x,int k,double h,double tl,Metrics *m,bool collect){
    V v=voltage(k),e=emf(*x);double tq=torque(*x);
    double p=1.5*(v.a*x->i.a+v.b*x->i.b);
    if(collect){m->regen+=fmax(-p,0)*h;m->motoring+=fmax(p,0)*h;}
    x->i.a+=h/L*(v.a-R*x->i.a-e.a);x->i.b+=h/L*(v.b-R*x->i.b-e.b);
    x->w+=h/J*(tq-tl-B*x->w);x->theta=remainder(x->theta+h*PP*x->w,2*pi);
    double a=x->i.a,b=(-x->i.a+rt3*x->i.b)/2,c=(-x->i.a-rt3*x->i.b)/2;
    m->peak_i=fmax(m->peak_i,fmax(fabs(a),fmax(fabs(b),fabs(c))));
}
static Metrics run(int mode){
    Plant x={0};Ctrl c={.flux_up=1};Metrics m={0};int old=0;
    for(int k=0;k<N;k++){
        double t=k*ts,ref=ref_speed(t),iq=speed_pi(&c,x,ref),d[3]={0};
        int fixed=0;
        if(mode<2)foc(&c,x,iq,d,mode==1);
        else if(mode==2)fixed=dtc(&c,x,iq);
        else fixed=mpc(x,iq,old);
        for(int j=0;j<SUB;j++){
            int s=fixed;
            if(mode<2){
                double phase=(j+.5)/SUB,carrier=fabs(2*phase-1);
                s=(d[0]>carrier?4:0)|(d[1]>carrier?2:0)|(d[2]>carrier?1:0);
            }
            m.edges+=edges(old,s);old=s;
            step(&x,s,ts/SUB,load(t),&m,true);
        }
        double rpm=x.w*60/(2*pi),tq=torque(x);
        m.se+=sq(rpm-ref*60/(2*pi));
        /* stable interval after load step, before commanded deceleration */
        if(t>=.32&&t<.39){m.te_mean+=tq;m.te_sq+=sq(tq);m.te_err+=sq(tq-load(t)-B*x.w);m.n++;}
        if(!isfinite(x.w)||!isfinite(x.i.a)||!isfinite(x.i.b)){fprintf(stderr,"nonfinite plant\n");exit(1);}
    }
    return m;
}
int main(void){
    const char *names[]={"FOC_SVPWM","FOC_DPWM","DTC_hysteresis","FCS_MPC"};
    puts("method,speed_rmse_rpm,steady_torque_mean_Nm,steady_torque_sd_Nm,steady_torque_error_rms_Nm,phase_peak_A,switch_edges_per_s,regen_J,motoring_J");
    for(int mode=0;mode<4;mode++){
        Metrics m=run(mode);double mean=m.te_mean/m.n,sd=sqrt(fmax(0,m.te_sq/m.n-sq(mean)));
        double rmse=sqrt(m.se/N);
        printf("%s,%.4f,%.6f,%.6f,%.6f,%.4f,%.1f,%.6f,%.6f\n",names[mode],rmse,mean,sd,sqrt(m.te_err/m.n),m.peak_i,m.edges/(N*ts),m.regen,m.motoring);
        if(!isfinite(rmse)||m.n==0||rmse>350||m.peak_i>12||m.motoring<=0)return 1;
    }
    return 0;
}
