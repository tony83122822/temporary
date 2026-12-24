// C11, SI units. Forward rotation, ideal sector sensor.
#include <stdio.h>
#include <math.h>
#include <stdlib.h>
#define PH for(int j=0;j<3;j++)
#ifndef SUB
#define SUB 10
#endif
static const double pi=3.141592653589793, R=.4,L=.0006,K=.03,
    J=.0002,B=.0001,p=4,V=24,T=.00005;
static double clip(double x,double a,double b){return fmin(b,fmax(a,x));}
static double mean(const double *x){return (x[0]+x[1]+x[2])/3;}
static double span(const double *x){
    return fmax(x[0],fmax(x[1],x[2]))-fmin(x[0],fmin(x[1],x[2]));
}
static double wave(double x){
    x-=floor(x+.25);
    return clip(12*(.25-fabs(x-.25)), -1,1);
}
typedef struct { double i[3],w,a; } Motor;
static double step(Motor *m,const double *u,double load){
    double h=T/SUB,f[3],q[3],torque=0;
    PH {
        f[j]=wave(m->a/(2*pi)-j/3.);
        torque+=K*f[j]*m->i[j];
        q[j]=u[j]-K*m->w*f[j];
    }
    double z=mean(q);
    PH m->i[j]+=h*(q[j]-z-R*m->i[j])/L;
    m->a=fmod(m->a+h*p*m->w,2*pi);
    m->w+=h*(torque-load-B*m->w)/J;
    return torque;
}
static double adc(double i,double bias){
    double code=round(clip((1.65+.1*(i+bias))*4095/3.3,0,4095));
    return (code*3.3/4095-1.65)/.1;
}
static double observe(const double *i,const double *old,const double *u,
                      double rh,double lh,double *speed){
    double e[3];
    PH e[j]=u[j]-rh*(i[j]+old[j])/2-lh*(i[j]-old[j])/T;
    double raw=span(e)/(2*K);
    *speed+=T/(.003+T)*(raw-*speed);
    return raw;
}
static double regulate(double error,double *sum,double kp,double ki,double dt,double limit){
    double v=kp*error+*sum;
    if(fabs(v)<limit || v*error<0) *sum+=dt*ki*error;
    return clip(v,-limit,limit);
}
int main(int argc,char **argv){
    double rh=argc>1?atof(argv[1]):R,lh=argc>2?atof(argv[2]):L;
    double bias=argc>3?atof(argv[3]):0;
    Motor m={0};
    double old[3]={0},u[3]={0},si=0,ci[3]={0},speed=0,amp=0,torque=0;
    const int table[6][3]={{0,-1,1},{1,-1,0},{1,0,-1},{0,1,-1},{-1,1,0},{-1,0,1}};
    puts("t,rpm,estimate,target,ia,ib,ic,adcA,amp,ua,ub,uc,torque,load,sector,rawRPM,angle");
    for(int k=0;k<24000;k++){
        double t=k*T,i[3],ref=k<12000?1500:2200,load=k<6000?0:.06;
        i[0]=adc(m.i[0],bias); i[1]=adc(m.i[1],0); i[2]=-i[0]-i[1];
        double raw=k?observe(i,old,u,rh,lh,&speed):0;
        if(k%20==0) amp=regulate(ref*pi/30-speed,&si,.15,3,.001,6);
        int s=(int)floor(m.a*3/pi+.5)%6;
        PH {
            old[j]=i[j];
            u[j]=regulate(amp*table[s][j]-i[j],&ci[j],1.8,1200,T,V/2);
        }
        double scale=V/fmax(V,span(u)),z=mean(u);
        PH u[j]=(u[j]-z)*scale;
        printf("%.6f,%.6f,%.6f,%.0f,",t,m.w*30/pi,speed*30/pi,ref);
        PH printf("%.8g,",m.i[j]);
        printf("%.7g,%.7g,",i[0],amp);
        PH printf("%.8g,",u[j]);
        printf("%.7g,%.3f,%d,%.6f,%.8f\n",torque,load,s,raw*30/pi,m.a);
        for(int n=0;n<SUB;n++) torque=step(&m,u,load);
    }
}
