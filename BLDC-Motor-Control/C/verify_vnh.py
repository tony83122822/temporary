"""Run in C/ with Python 3 and cc. No hardware required."""
import os
import csv, subprocess, tempfile
from pathlib import Path
with tempfile.TemporaryDirectory() as work:
    exe=str(Path(work)/'vnh')
    subprocess.run([os.environ.get('CC', 'cc'),'-std=c11','-Wall','-Wextra','-pedantic','-Werror',
                    'vnh.c','-lm','-o',exe],check=True)
    for model,top,skew in [('401',4200,4.5714),('429',9000,0)]:
        data=subprocess.check_output([exe,model],text=True)
        rows=list(csv.DictReader(data.splitlines()))
        assert len(rows)==240
        for r in rows:
            assert int(r['arr'])+1==top and int(r['cc3'])==top//10
            assert 0<=int(r['code'])<4096 and 0<float(r['sample_us'])<50
        t=lambda i:float(rows[i]['sample_us'])
        assert abs(t(1)-t(0)-skew)<.0002
        m1=[float(r['indicated_A']) for r in rows[::2]]
        assert 5.8<m1[39]<6.2 and 1.8<m1[79]<2.2
        assert m1[80]>1 and m1[-1]<.02
        assert 1.8<float(rows[-1]['indicated_A'])<2.2
        print(model,'skew_us',round(t(1)-t(0),4),'M1 at 39/79/80/119',*[m1[i] for i in (39,79,80,119)])
