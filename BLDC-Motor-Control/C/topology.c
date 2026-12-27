// Chapter 27: one Euler step, SI units. No device I/O.
#include <assert.h>
#include <math.h>
#include <stdio.h>

static void advance(int star, const double v[3], const double e[3], double i[3])
{
    const double r=0.2, l=1e-3, dt=10e-6;
    double neutral=0;
    if (star)
        for (int k=0;k<3;k++) neutral+=(v[k]-e[k])/3;
    for (int k=0;k<3;k++)
        i[k]+=dt*(v[k]-neutral-r*i[k]-e[k])/l;
}

int main(void)
{
    const double e[3]={0};
    for (int shift=0;shift<=1;shift++) {
        const double v[3]={6+shift,shift,shift};
        double y[3]={0}, open[3]={0};
        advance(1,v,e,y);
        advance(0,v,e,open);
        printf("shift=%d V   Y: %.0f %.0f %.0f mA   open: %.0f %.0f %.0f mA\n",
               shift,1000*y[0],1000*y[1],1000*y[2],
               1000*open[0],1000*open[1],1000*open[2]);
        for (int k=0;k<3;k++) {
            assert(fabs(y[k]-(k==0?.04:-.02))<1e-12);
            assert(fabs(open[k]-.01*v[k])<1e-12);
        }
        assert(fabs(-open[0]-open[1]-open[2]+.06+.03*shift)<1e-12);
    }
    // A common EMF also shifts the star point.
    double i[3]={0};
    const double common[3]={1,1,1};
    advance(1,e,common,i);
    for (int k=0;k<3;k++) assert(fabs(i[k])<1e-12);
    return 0;
}
