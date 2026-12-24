// C11 test bench: imposed shaft speed, zero-current tracking, PWM + ADC only.
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#define PH for(int j=0;j<3;j++)
enum { TOP=250 };
static const double T=50e-6, R=.4, L=.0006, K=.03, Rs=.02, lsb=3.3/32768;
static double clamp(double x,double a,double b){return fmin(b,fmax(a,x));}
static double wave(double x){
    x-=floor(x+.25);
    return clamp(12*(.25-fabs(x-.25)),-1,1);
}
typedef struct {int c[3];} PWM;
typedef struct {
    double i[3],rc[2],turn;
} Bench;

// One center-aligned carrier cycle. Pad HIGH requests upper switch.
static void advance(Bench *b,PWM active,double rpm,double bus,double alpha){
    double h=T/(2*TOP);
    for(int k=0;k<2*TOP;k++){
        int count=k<TOP?TOP-1-k:k-TOP;
        int high[3];
        double q[3],sum=0;
        PH {
            high[j]=count<active.c[j];
            q[j]=bus*high[j]-K*rpm*acos(-1)/30*wave(b->turn-j/3.);
            sum+=q[j];
        }
        for(int j=0;j<2;j++){
            double shunt=high[j]?0:-Rs*b->i[j];
            b->rc[j]+=alpha*(shunt-b->rc[j]);
        }
        PH b->i[j]+=h*(q[j]-sum/3-R*b->i[j])/L;
        b->turn+=4*rpm/60*h;
    }
}
typedef struct {
    double old[3],sum[3],speed;
    PWM used;
    int valid;
} Controller;

// Only ADC codes cross the input boundary. used is the last completed cycle.
static PWM update(Controller *s,int a,int b,PWM active){
    double i[]={-a*lsb/Rs,-b*lsb/Rs,(a+b)*lsb/Rs};
    PWM next;
    double e[3];
    PH {
        e[j]=24.*s->used.c[j]/TOP-R*(i[j]+s->old[j])/2-L*(i[j]-s->old[j])/T;
        s->old[j]=i[j];
        double v=clamp(s->sum[j]-1.1*i[j],-9,9);
        s->sum[j]=clamp(s->sum[j]-700*T*i[j],-9,9);
        next.c[j]=(int)lround(TOP*(.5+v/24));
    }
    if(s->valid){
        double span=fmax(e[0],fmax(e[1],e[2]))-fmin(e[0],fmin(e[1],e[2]));
        s->speed+=(span/(2*K)*30/acos(-1)-s->speed)/61;
    }
    s->valid=1;
    s->used=active;
    return next;
}
int main(int argc,char **argv){
    double rpm=argc>1?atof(argv[1]):1000;
    double tau=argc>2?atof(argv[2]):.5;
    double bus=argc>3?atof(argv[3]):24;
    if(!(tau>0 && bus>0 && rpm>=0)) return 1;
    double alpha=1-exp(-.1/tau);
    Bench m={0};
    Controller s={0};
    PWM active={{125,125,125}};
    puts("tick,ca,cb,cc,adcA,adcB,ia,ib,ic,estimatedRPM");
    for(int n=0;n<4000;n++){
        int a=(int)lround(clamp(m.rc[0]/lsb,-32768,32767));
        int b=(int)lround(clamp(m.rc[1]/lsb,-32768,32767));
        PWM next=update(&s,a,b,active);
        printf("%d,%d,%d,%d,%d,%d,%.8f,%.8f,%.8f,%.5f\n",n,active.c[0],
               active.c[1],active.c[2],a,b,m.i[0],m.i[1],m.i[2],s.speed);
        advance(&m,active,rpm,bus,alpha);
        active=next;
    }
}
