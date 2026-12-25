"""Independent truth-table and timer budget checks. No hardware tests."""
from pathlib import Path
import os
import subprocess as sp, tempfile,csv,math

with tempfile.TemporaryDirectory() as tmp:
    exe=str(Path(tmp)/'multiboard')
    sp.run([os.environ.get('CC', 'cc'),'-std=c11','-Wall','-Wextra','-Werror','-pedantic','multiboard.c',
            '-lm','-o',exe],check=True)
    for mode in ['star','isolated']:
        for speed in [250,500,1500,2200]:
            data=sp.check_output([exe,mode,'4',str(speed)],text=True)
            rows=list(csv.DictReader(data.splitlines()))
            assert len(rows)==36
            for r in rows:
                s=int(r['sector'])
                phase=r['phase']
                src,sink=['CB','AB','AC','BC','BA','CA'][s]
                on=r['pulse']=='1'
                if mode=='star':
                    assert r['ina']==r['inb']
                    want='HH' if phase==src else 'LL' if phase==sink and on else 'ZZ'
                    assert (r['pwm']=='1')==(phase==sink and on)
                else:
                    want='ZZ'
                    if phase==src: want='HL' if on else 'HZ'
                    if phase==sink: want='LH' if on else 'ZH'
                assert r['outA']+r['outB']==want
                assert (r['board'],r['channel'])==dict(A=('1','1'),B=('1','2'),C=('2','1'))[phase]
                assert math.isclose(float(r['sector_us']),2.5e6/speed,abs_tol=.0001)
                assert math.isclose(float(r['stress_fraction']),.00064*speed,abs_tol=1e-6)
            print(mode,speed,rows[0]['sector_us'],rows[0]['stress_fraction'])
    assert sp.run([exe,'star','4','0']).returncode!=0
