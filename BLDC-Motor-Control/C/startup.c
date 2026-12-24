/* C11 event replay, 50 us/tick. No gate drive or physical rotor model. */
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum State { ALIGN, RAMP, RUN, TRIP };
enum Fault { OK, OC, UV, OV, HOT, LOST, START_TIMEOUT };
static const char *states[]={"ALIGN","RAMP","RUN","TRIP"};
static const char *faults[]={"OK","OC","UV","OV","HOT","LOST","START_TIMEOUT"};
typedef struct {
    enum State state;
    enum Fault fault;
    int sector, start, period, next, last_zc, streak;
    bool accepted;
} Control;
typedef struct {
    bool comparator;
    double bus, temp;
    int edge;  /* 0 or signed phase: +1 A rising, -3 C falling */
} Input;

static void trip(Control *c, enum Fault f){
    c->fault=f;
    c->state=TRIP;
}
static void tick(Control *c,int t,Input in){
    static const int expected[]={1,-3,2,-1,3,-2};
    if(c->state==TRIP) return; /* first fault stays latched */
    if(in.comparator) { trip(c,OC); return; }
    if(in.bus<18) { trip(c,UV); return; }
    if(in.bus>28) { trip(c,OV); return; }
    if(in.temp>=95) { trip(c,HOT); return; }
    if(c->state==ALIGN){
        if(t<2000) return;
        c->state=RAMP;
        c->next=t;
    }
    if(c->state==RAMP && t>=8000) { trip(c,START_TIMEOUT); return; }
    if(t>=c->next){
        if(c->state==RUN && !c->accepted) { trip(c,LOST); return; }
        if(!c->accepted) c->streak=0;
        c->sector=(c->sector+1)%6;
        c->start=t;
        c->accepted=false;
        if(c->state==RAMP && c->period>100) c->period-=10;
        c->next=t+c->period; /* deadline if no crossing arrives */
    }
    int age=t-c->start;
    if(c->accepted || age<4 || in.edge!=expected[c->sector]) return;
    if(4*age<c->period || 4*age>3*c->period) return;
    int delta=t-c->last_zc;
    if(c->streak && (4*delta<3*c->period || 4*delta>5*c->period)){
        if(c->state==RUN) trip(c,LOST);
        else c->streak=0;
        return;
    }
    c->accepted=true;
    c->last_zc=t;
    c->streak++;
    if(c->streak>=6 && c->period==100) c->state=RUN;
    if(c->state==RUN){
        c->period=delta;
        c->next=t+delta/2;
    }
}

/* Independent scripted electrical sectors, ideal tracking during ramp. */
int main(int argc,char **argv){
    const char *mode=argc>1?argv[1]:"normal";
    Control c={.period=210,.sector=5};
    int start=2000,period=200,sector=0;
    const int edges[]={1,-3,2,-1,3,-2};
    puts("tick,state,sector,period,edge,streak,enable_request,fault");
    for(int t=0;t<9000;t++){
        if(t>=start+period){
            start+=period;
            if(period>100) period-=10;
            sector=(sector+1)%6;
        }
        Input in={.bus=24,.temp=40};
        if(t==start+period/2) in.edge=edges[sector];
        if(!strcmp(mode,"noise")){
            if(t==start+2 || t==start+period/2+1) in.edge=edges[sector];
            if(t==start+period/2-1) in.edge=-edges[sector];
        }
        if(!strcmp(mode,"stall") || (!strcmp(mode,"lost") && t>=5000)) in.edge=0;
        if(t==5000){
            in.comparator=!strcmp(mode,"oc");
            if(!strcmp(mode,"uv")) in.bus=17;
            if(!strcmp(mode,"ov")) in.bus=29;
            if(!strcmp(mode,"hot")) in.temp=95;
        }
        enum State prev=c.state;
        int old=c.sector;
        tick(&c,t,in);
        if(!t || prev!=c.state || old!=c.sector || in.edge || t==8999)
            printf("%d,%s,%d,%d,%d,%d,%d,%s\n",t,states[c.state],c.sector,
                c.period,in.edge,c.streak,c.state!=TRIP,faults[c.fault]);
    }
}
