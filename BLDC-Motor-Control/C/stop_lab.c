/* Ch. 22-23 offline policy replay; no registers, no GPIO, no PWM.
 * Every threshold below is synthetic and is NOT a board/battery setting.
 * 'gate' is permission for a separately qualified controller, never a pin level.
 * 'dump_needed' is an observation of the independent comparator path, not a
 * command that an MCU must execute. Hardware trip and dump are separate.
 */
#include <math.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>

typedef enum { IDLE, SEEK, RUN, RELEASE, COAST, FAULT } State;
typedef enum { NONE, TRIP, INVALID, BUS_OV, SINK_LOST, PACK_REVERSE, LOST_ANGLE } Fault;
typedef struct {
    bool run, acknowledge, hw_trip, samples_ok, sink_ready, dump_hot;
    bool stopped_proven, observer_fresh, angle_locked;
    int requested_dir, observed_dir;
    double rpm, bus, phase_abs, pack_a, confidence;
} Input;
typedef struct {
    State state;
    Fault fault;
    int streak, seek_dir, active_dir;
    bool dump_needed;
} Policy;
typedef struct {bool gate, zero_torque, dump_needed; State state; Fault fault;} Output;

static const char *states[]={"IDLE","SEEK","RUN","RELEASE","COAST","FAULT"};
static const char *faults[]={"none","trip","invalid","bus_ov","sink_lost","pack_reverse","lost_angle"};

static bool valid(Input x) {
    return x.samples_ok && isfinite(x.bus) && x.bus>=0 &&
        isfinite(x.phase_abs) && x.phase_abs>=0 && isfinite(x.pack_a) &&
        isfinite(x.rpm) && isfinite(x.confidence) && x.confidence>=0 &&
        x.confidence<=1 && (x.requested_dir==1 || x.requested_dir==-1);
}
static bool stopped(Input x) {
    /* Cannot infer standstill merely from no current in Hi-Z. */
    return x.stopped_proven && fabs(x.rpm)<10 && x.phase_abs<.1;
}
static bool lock(Input x) {
    return x.observer_fresh && x.angle_locked && x.confidence>=.9 &&
        ((x.observed_dir==1 && x.rpm>=100) ||
         (x.observed_dir==-1 && x.rpm<=-100));
}
static void latch(Policy *p, Fault f) {
    if(p->fault==NONE) p->fault=f;
    p->state=FAULT; p->streak=0;
}
static Output tick(Policy *p, Input x, bool independent_dump_comparator) {
    /* Model an independent hardware path even during CPU fault. */
    p->dump_needed=independent_dump_comparator;
    if(x.hw_trip) latch(p,TRIP);
    else if(!valid(x)) latch(p,INVALID);
    else if(x.bus>=14) latch(p,BUS_OV);
    else if(!x.sink_ready || x.dump_hot) latch(p,SINK_LOST);
    else if(x.pack_a<-.05) latch(p,PACK_REVERSE); /* zero approved battery regen */
    else if((p->state==RUN || p->state==RELEASE) &&
            !lock(x)) latch(p,LOST_ANGLE);

    if(p->state==FAULT) {
        if(x.acknowledge && !x.run && !x.hw_trip && valid(x) &&
           x.bus<12.5 && !independent_dump_comparator && x.sink_ready &&
           !x.dump_hot && x.pack_a>=0 && stopped(x)) {
            p->fault=NONE; p->state=IDLE; p->active_dir=0;
        }
        return (Output){false,true,p->dump_needed,p->state,p->fault};
    }
    /* A bus warning withdraws drive, regardless of speed command. */
    if(x.bus>=13 || independent_dump_comparator) {
        p->state=COAST; p->streak=0;
        return (Output){false,true,p->dump_needed,p->state,p->fault};
    }
    switch(p->state) {
        case IDLE: case COAST:
            if(x.run) {p->state=SEEK; p->streak=0; p->seek_dir=x.requested_dir;}
            else if(stopped(x)) p->state=IDLE;
            break;
        case SEEK:
            if(!x.run) {p->state=COAST; p->streak=0; break;}
            if(x.requested_dir!=p->seek_dir) {p->seek_dir=x.requested_dir; p->streak=0;}
            /* Matching and fresh data across successive observations. No
             * alignment request is issued. A cold-start controller belongs
             * to Ch. 9, not this flying-start replay. */
            if(lock(x) && x.observed_dir==p->seek_dir && x.phase_abs<.1) {
                if(++p->streak>=3) {p->active_dir=p->seek_dir; p->state=RUN;}
            } else p->streak=0;
            break;
        case RUN:
            if(!x.run || x.requested_dir!=p->active_dir ||
               x.observed_dir!=p->active_dir) p->state=RELEASE;
            break;
        case RELEASE:
            /* Active zero-current request is itself potentially regenerative.
             * With no battery sink allowance, default to coast rather than
             * command a braking current. Keep this separate policy state. */
            p->state=COAST; p->streak=0;
            break;
        case FAULT: break;
    }
    return (Output){p->state==RUN,p->state!=RUN,p->dump_needed,p->state,p->fault};
}
static void check(bool ok,const char *label) {
    if(!ok){fprintf(stderr,"FAIL %s\n",label);exit(1);}
}
static Input normal(void) {
    return (Input){.run=true,.samples_ok=true,.sink_ready=true,.observer_fresh=true,
        .angle_locked=true,.requested_dir=1,.observed_dir=1,.rpm=2000,.bus=12,
        .confidence=.99};
}
static Output record(const char *label,Policy *p,Input x,bool comparator) {
    Output o=tick(p,x,comparator);
    printf("%s,%s,%s,%d,%d,%d\n",label,states[o.state],faults[o.fault],o.gate,o.zero_torque,o.dump_needed);
    check(!(o.gate && (o.state!=RUN || o.fault!=NONE || o.dump_needed)), "gate invariant");
    return o;
}
static void acquire(Policy *p, Input x) {
    for(int i=0;i<4;i++) {
        Output o=tick(p,x,false);
        check(o.gate==(i==3),"three qualified observations after SEEK");
    }
}
int main(void) {
    puts("case,state,fault,gate_permission,zero_torque,dump_observed");
    Policy p={0}; Input x=normal();
    acquire(&p,x); record("forward_flying",&p,x,false);
    x.run=false; check(!record("release",&p,x,false).gate,"release inhibits");
    check(record("coast",&p,x,false).state==COAST,"coast after release");
    x=normal(); x.requested_dir=-1;
    for(int i=0;i<8;i++) check(!tick(&p,x,false).gate,"opposite direction blocked");
    record("opposite_wait",&p,x,false);
    x.observed_dir=-1;x.rpm=-2000;
    for(int i=0;i<3;i++) tick(&p,x,false);
    check(record("reverse_flying",&p,x,false).gate,"reverse acquired");
    x.bus=13.1; check(!record("bus_warning",&p,x,true).gate,"bus warning");
    x.hw_trip=true; check(record("hardware_trip_dump",&p,x,true).fault==TRIP,"hardware trip");
    x.hw_trip=false;x.bus=12; x.acknowledge=true;
    check(record("ack_while_run",&p,x,false).state==FAULT,"no rearm during run");
    x.run=false; x.rpm=0; x.phase_abs=0;x.stopped_proven=false;
    check(record("zero_speed_unproven",&p,x,false).state==FAULT,"need independent standstill");
    x.stopped_proven=true;
    check(record("safe_ack",&p,x,false).state==IDLE,"explicit safe ack");
    p=(Policy){0};x=normal();acquire(&p,x);x.pack_a=-.2;
    check(record("unapproved_pack_charge",&p,x,false).fault==PACK_REVERSE,"pack current");
    p=(Policy){0};x=normal();acquire(&p,x);x.sink_ready=false;
    check(record("sink_lost",&p,x,true).fault==SINK_LOST,"sink loss");
    p=(Policy){0};x=normal();acquire(&p,x);x.observer_fresh=false;
    check(record("observer_stale",&p,x,false).fault==LOST_ANGLE,"stale observer");
    p=(Policy){0};x=normal();acquire(&p,x);x.bus=NAN;
    check(record("invalid_adc",&p,x,true).fault==INVALID,"NaN rejection");
    p=(Policy){0};x=normal();x.angle_locked=false;
    for(int i=0;i<10;i++) check(!tick(&p,x,false).gate,"no lock no gate");
    record("unknown_angle",&p,x,false);
    /* Systematic coincident fault cases: gate never permitted; dump stays
     * independent, including on invalid ADC, and fault is latched. */
    for(unsigned mask=1;mask<64;mask++) {
        p=(Policy){0};x=normal();acquire(&p,x);
        if(mask&1)x.hw_trip=true;
        if(mask&2)x.samples_ok=false;
        if(mask&4)x.bus=15;
        if(mask&8)x.sink_ready=false;
        if(mask&16)x.pack_a=-1;
        if(mask&32)x.observer_fresh=false;
        Output o=tick(&p,x,true);
        check(!o.gate && o.fault!=NONE && o.dump_needed,"fault combination");
        x=normal();o=tick(&p,x,false);
        check(!o.gate && o.fault!=NONE,"fault remains latched");
    }
    puts("PASS: 63 concurrent fault combinations and recovery replay");
    return 0;
}
