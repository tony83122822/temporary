// Passive recorder. One producer only. No PWM or enable writes.
#include <stdint.h>
#define COUNT 128
typedef struct {
    uint32_t tick;
    uint16_t a,b,c,valid,fault;
} Sample;
volatile Sample trace[COUNT];
volatile uint16_t used;
void record(uint32_t tick,uint16_t a,uint16_t b,uint16_t c,
            uint16_t valid,uint16_t fault)
{
    uint16_t i=used;
    if(i>=COUNT) return;
    trace[i]=(Sample){tick,a,b,c,valid,fault};
    used=i+1;
}
#if defined(STM_CAPTURE)
#include "main.h"
// Invoke at injected EOS, ADC1 ranks 1..3, TIM2 free running.
void capture_stm(uint16_t mask,uint16_t fault)
{
    record(TIM2->CNT, ADC1->JDR1, ADC1->JDR2, ADC1->JDR3,mask,fault);
}
#elif defined(TI_CAPTURE)
#include "driverlib.h"
#include "device.h"
// Single-ADCA example only. See chapter 19.3 before using a BoosterPack.
// F28379D site 1 ISEN A/B/C -> ADCC2/ADCB2/ADCA2. Wait for all three
// conversions of one trigger and read each module's selected SOC result.
// F28P55X uses a board-specific PGA path. This example assumes ADCA EOC2.
// CPU timer 0 downcounts from UINT32_MAX.
void capture_ti(uint16_t mask,uint16_t fault)
{
    record(UINT32_MAX-CPUTimer_getTimerCount(CPUTIMER0_BASE),
        ADC_readResult(ADCARESULT_BASE,ADC_SOC_NUMBER0),
        ADC_readResult(ADCARESULT_BASE,ADC_SOC_NUMBER1),
        ADC_readResult(ADCARESULT_BASE,ADC_SOC_NUMBER2),mask,fault);
}
#else
#include <stdio.h>
#include <assert.h>
int main(void)
{
    for(unsigned i=0;i<COUNT+2;i++)
        record(i*50,2048+i,2048-i,2048,i==10?3:7,i==127);
    assert(used==COUNT && trace[10].valid==3 && trace[127].fault);
    puts("tick,a,b,c,valid,fault");
    for(unsigned i=0;i<used;i++){
        Sample s=trace[i];
        printf("%lu,%u,%u,%u,%u,%u\n",(unsigned long)s.tick,
            (unsigned)s.a,(unsigned)s.b,(unsigned)s.c,
            (unsigned)s.valid,(unsigned)s.fault);
    }
}
#endif
