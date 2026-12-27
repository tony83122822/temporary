/* Host-only exercise: TIM3 quadrature samples, no hardware access. */
#include <stdint.h>
#include <stdio.h>
#include <math.h>

/* Preconditions: 16-bit free-running counter, ARR=65535, no reset between
 * samples. The speed bound must cover the fastest possible shaft movement. */
enum sample_status { VALID, BAD_SCALE, AMBIGUOUS, OVER_SPEED };

struct sample {
    enum sample_status status;
    int32_t counts;
    double rpm;
};

static struct sample estimate(uint16_t before, uint16_t after,
                              double counts_per_turn, double elapsed_ms,
                              double max_rpm)
{
    struct sample result = {BAD_SCALE, 0, 0.0};
    if (!isfinite(counts_per_turn) || !isfinite(elapsed_ms) || !isfinite(max_rpm)
        || counts_per_turn <= 0 || elapsed_ms <= 0 || max_rpm <= 0)
        return result;

    const double step = 60000.0 / (counts_per_turn * elapsed_ms);
    if (!isfinite(step) || step <= 0)
        return result;

    /* Unsigned conversion implements modulo 65536 even when after < before. */
    const uint16_t raw = (uint16_t)(after - before);
    const double bound = ceil(max_rpm / step);
    if (raw == 32768 || bound >= 32768) {
        result.status = AMBIGUOUS;
        return result;
    }
    const int32_t delta = raw > 32768 ? (int32_t)raw - 65536 : (int32_t)raw;
    if (fabs((double)delta) > bound) {
        result.status = OVER_SPEED;
        return result;
    }
    result.status = VALID;
    result.counts = delta;
    result.rpm = delta * step;
    return result;
}

int main(void)
{
    /* Synthetic K = 8400 counts / 10 output turns. Replace after calibration.
     * A VALID zero is zero net displacement, not proof of a stopped motor. */
    const struct {
        uint16_t before, after;
        double k, ms, limit;
        enum sample_status expected;
        int32_t counts;
        double rpm;
    } cases[] = {
        {65530, 8, 840, 10, 600, VALID, 14, 100},
        {8, 65530, 840, 10, 600, VALID, -14, -100},
        {65530, 8, 840, 100, 600, VALID, 14, 10},
        {8, 8, 840, 10, 600, VALID, 0, 0},
        {0, 32768, 840, 10, 600, AMBIGUOUS, 0, 0},
        {0, 2, 840, 4000, 600, AMBIGUOUS, 0, 0},
        {0, 85, 840, 10, 600, OVER_SPEED, 0, 0},
        {0, 1, 0, 10, 600, BAD_SCALE, 0, 0},
        {0, 1, 840, 0, 600, BAD_SCALE, 0, 0}
    };
    for (size_t i = 0; i < sizeof cases / sizeof cases[0]; ++i) {
        struct sample s = estimate(cases[i].before, cases[i].after, cases[i].k,
                                   cases[i].ms, cases[i].limit);
        if (s.status != cases[i].expected || s.counts != cases[i].counts
            || !isfinite(s.rpm) || fabs(s.rpm - cases[i].rpm) > 1e-8) {
            fprintf(stderr, "Case %zu failed: status %d, delta %ld, rpm %.3f\n",
                    i + 1, s.status, (long)s.counts, s.rpm);
            return 1;
        }
        printf("Case %zu: status %d, delta %ld, rpm %.3f\n",
               i + 1, s.status, (long)s.counts, s.rpm);
    }
    return 0;
}
