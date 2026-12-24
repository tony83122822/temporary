// Host-side timing and signal model, NOT firmware. One shield, two DC loads.
#include <stdio.h>
#include <math.h>
#include <stdlib.h>
#include <string.h>

static const double gain=.140, vref=3.3, period=50e-6;
// CS current source with 1k to ground, 10k series, 33nF to ground.
// External 22k + 22k divider from header to ground. ADC reads midpoint.
static const double attenuation=.4, tau=290.4e-6;
static double rc(double v,double target,double dt){
    return target+(v-target)*exp(-dt/tau);
}
static double cycle(double *v,double amps,double duty,double sample){
    const double on=duty*period, target=gain*attenuation*amps;
    double end_on=rc(*v,target,on);
    double at=sample<=on?rc(*v,target,sample):rc(end_on,0,sample-on);
    *v=rc(end_on,0,period-on);
    return at;
}
int main(int argc,char **argv){
    if(argc!=2 || (strcmp(argv[1],"401") && strcmp(argv[1],"429"))) return 1;
    int dual=!strcmp(argv[1],"429");
    int ticks=dual?9000:4200; // edge aligned, PSC=0, ARR=ticks-1
    double adc=dual?22.5e6:21e6;
    double v[2]={0};
    puts("mcu,cycle,bridge,arr,ccr,cc3,sample_us,drive_A,adc_V,code,indicated_A");
    for(int n=0;n<120;n++){
        for(int j=0;j<2;j++){
            int ccr=j?ticks/2:(n<40?ticks*3/4:n<80?ticks/4:0);
            double amps=j?4:8;
            // End of acquisition; ideal trigger, no synchronization delay.
            double sample=period/10+(84+(dual?0:j*96))/adc;
            double volts=cycle(&v[j],amps,(double)ccr/ticks,sample);
            if(volts<0 || volts>=vref) return 2;
            int code=(int)floor(volts*4096/vref);
            printf("%s,%d,%d,%d,%d,%d,%.4f,%.1f,%.7f,%d,%.4f\n",
                   argv[1],n,j+1,ticks-1,ccr,ticks/10,sample*1e6,
                   amps,volts,code,code*vref/4096/(gain*attenuation));
        }
    }
}
