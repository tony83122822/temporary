"""C11 PWM/ADC regression tests. Run from C/."""
import os
import csv, math, subprocess, tempfile
from pathlib import Path
with tempfile.TemporaryDirectory() as tmp:
    exe=str(Path(tmp)/'pad')
    subprocess.run([os.environ.get('CC', 'cc'),'-std=c11','-O2','-Wall','-Wextra','-Werror','-pedantic',
                    'pad.c','-lm','-o',exe],check=True)
    print('rpm,tau_us,bus_V,mean_est_rpm,adcA_rmse_mA,ia_rms_A,min_before_sample_us')
    for rpm,tau,bus in [(0,.5,24),(1000,.5,24),(1000,5,24),(1000,.5,22),(1500,.5,24)]:
        raw=subprocess.check_output([exe,str(rpm),str(tau),str(bus)],text=True)
        rows=[list(map(float,row)) for row in list(csv.reader(raw.splitlines()))[1:]]
        assert len(rows)==4000
        for k,r in enumerate(rows):
            assert r[0]==k and all(map(math.isfinite,r))
            assert all(31<=c<=219 and c.is_integer() for c in r[1:4])
            assert max(map(abs,r[4:6]))<32767 and abs(sum(r[6:9]))<2e-8
        d=rows[-1000:]
        avg=lambda fn:sum(map(fn,d))/len(d)
        estimate=avg(lambda r:r[9])
        error=1000*math.sqrt(avg(lambda r:(r[6]+r[4]*3.3/32768/.02)**2))
        rms=math.sqrt(avg(lambda r:r[6]**2))
        margin=(250-max(max(r[1:4]) for r in rows))*.1
        if tau==.5 and bus==24:
            assert abs(estimate-rpm)<3 and error<5
        if tau==5: assert error>100
        if bus==22: assert estimate-rpm>50
        print(f'{rpm},{tau},{bus},{estimate:.2f},{error:.2f},{rms:.3f},{margin:.1f}')
