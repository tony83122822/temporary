/* Offline Boolean model only. No GPIO, commutation ISR or actual sensor. */
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>

typedef struct { int ina, inb, pwm; } Pins;
static const int ref[6][3]={
    {0,-1,1},{1,-1,0},{1,0,-1},{0,1,-1},{-1,1,0},{-1,0,1}
};
static char leg(int in,int pwm){
    return in?'H':pwm?'L':'Z'; // healthy and enabled, after settling
}
static Pins commands(int isolated,int sign,int pulse){
    if(isolated) return (Pins){sign>0,sign<0,sign!=0 && pulse};
    // Same physical signal feeds both direction inputs. Only sink is chopped.
    return (Pins){sign>0,sign>0,sign<0 && pulse};
}
int main(int argc,char **argv){
    if(argc!=4 || (strcmp(argv[1],"star") && strcmp(argv[1],"isolated"))){
        fprintf(stderr,"usage: multiboard star|isolated pole_pairs rpm\n");
        return 1;
    }
    int isolated=!strcmp(argv[1],"isolated");
    double p=strtod(argv[2],NULL),rpm=strtod(argv[3],NULL);
    if(!isfinite(p)||!isfinite(rpm)||p<1||floor(p)!=p||rpm<=0) return 1;
    double us=1e7/(p*rpm);
    puts("sector,pulse,phase,board,channel,ina,inb,pwm,outA,outB,sector_us,stress_fraction");
    for(int s=0;s<6;s++) for(int pulse=0;pulse<2;pulse++) for(int j=0;j<3;j++){
        Pins x=commands(isolated,ref[s][j],pulse);
        printf("%d,%d,%c,%d,%d,%d,%d,%d,%c,%c,%.4f,%.6f\n",s,pulse,
               'A'+j,1+j/2,1+j%2,x.ina,x.inb,x.pwm,leg(x.ina,x.pwm),
               leg(x.inb,x.pwm),us,1600/us);
    }
}
