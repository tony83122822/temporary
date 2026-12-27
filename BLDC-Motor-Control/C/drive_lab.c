/* Chapter 19. Offline examples in SI units. No GPIO or target code.
 * A and B form a fixed conducting pair, C is open. Hold mechanical speed
 * constant for one sampling interval. The external shaft supplies/absorbs
 * the mechanical work. This is not a complete six-step commutator. */
#include <math.h>
#include <stdio.h>
#include <stdlib.h>

static const double pi = 3.141592653589793;

static void check(int ok, const char *name)
{
    if (!ok) {
        fprintf(stderr, "failed: %s\n", name);
        exit(EXIT_FAILURE);
    }
}

/* Modulation indices for one alpha/beta voltage command, peak convention.
 * No clipping here: the student must see when a request is infeasible. */
static double duty_span(double alpha, double beta, double bus, int center)
{
    double a = alpha;
    double b = (-alpha + sqrt(3.0)*beta)/2;
    double c = -a-b;
    double hi = fmax(a, fmax(b,c)), lo = fmin(a, fmin(b,c));
    double shift = center ? -(hi+lo)/2 : 0;
    printf("%s duty %.5f %.5f %.5f\n", center ? "SVPWM" : "SPWM",
           .5+(a+shift)/bus, .5+(b+shift)/bus, .5+(c+shift)/bus);
    return (hi-lo)/bus;
}

/* A shunt sample is valid only after the edge disturbance, settling and
 * acquisition time have all fit inside the conducting interval. */
static double shunt(double amps, int valid)
{
    if (!valid) return NAN;
    double v = 1.65 + amps * .007 * 10;
    if (v < 0 || v > 3.3) return NAN;
    double code = round(v * 4095 / 3.3);
    return (code * 3.3 / 4095 - 1.65) / .07;
}

/* Ideal synchronous bridge, bipolar averaged voltage ratio m.
 * Positive bus current draws energy from the capacitor. No external source
 * or clamp over this short window. Midpoint integration conserves energy
 * up to winding losses and mechanical work. */
static double replay(double speed, double m, double initial, int steps)
{
    const double dt = 5e-6, r = .4, l = .0006, cap = .001, ke = .03;
    const double emf = ke*speed;
    double v = 12, i = initial, copper = 0, shaft = 0, bus_charge = 0;
    const double energy0 = .5*cap*v*v + .5*l*i*i;
    for (int k=0; k<steps; ++k) {
        double mid_i = (i + dt/(2*l)*(m*v-emf)) /
                       (1 + dt*r/(2*l) + dt*dt*m*m/(4*l*cap));
        double bus_i = m*mid_i;
        i = 2*mid_i-i;
        v -= dt*bus_i/cap;
        copper += dt*r*mid_i*mid_i;
        shaft += dt*emf*mid_i;
        bus_charge += dt*bus_i;
    }
    double residual = .5*cap*v*v + .5*l*i*i + copper + shaft - energy0;
    printf("emf=%5.2f V, m=%.2f, i_end=%7.3f A, mean_bus=%7.3f A, "
           "V_end=%7.4f V, copper=%.6f J, shaft=%.6f J\n",
           emf,m,i,bus_charge/(steps*dt),v,copper,shaft);
    check(fabs(residual) < 1e-10, "energy balance");
    return v;
}

int main(void)
{
    double sine = duty_span(6.6,0,12,0);
    double sv = duty_span(6.6,0,12,1);
    check(fabs(sine-sv)<1e-12 && fabs(sv-.825)<1e-12,"same line voltage");
    check(replay(0,.5,0,100)<12,"standstill draws current");
    check(fabs(replay(200,.5,0,100)-12)<1e-10,"voltage balances EMF");
    check(replay(300,.5,0,100)>12,"regeneration");
    check(fabs(replay(300,0,0,100)-12)<1e-10,"shorted pair");
    check(replay(300,.5,2,10)<12,"inductor delays current reversal");
    check(fabs(shunt(-2,1)+2)<.006 && fabs(shunt(2,1)-2)<.006,"ADC polarity");
    check(isnan(shunt(0,0)) && isnan(shunt(25,1)), "missing or clipped");

    /* Ideal short pulse at standstill. Ignore R and saturation.
     * For angle mismatch d, orthogonal response is proportional to sin(2d).
     * Neither saliency alone nor doubling frequency resolves polarity. */
    const double vd_dt = 1.0 * 10e-6, ld = .0002, lq = .0003;
    const double contrast = .5*vd_dt*(1/ld-1/lq);
    const double angle = pi/4;
    check(fabs(contrast*sin(2*angle)-contrast*sin(2*(angle+pi)))<1e-12,
          "HFI ambiguity");
    check(fabs(.5*vd_dt*(1/ld-1/ld))<1e-12,"isotropic limit");
    printf("HFI contrast %.3f mA, ADC step %.3f mA\n",
           1000*contrast, 3300.0/(4095*.07));
    return 0;
}
