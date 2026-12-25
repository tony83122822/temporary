"""Build and check event sequence, timing, noise rejection and fault latching."""
import os
import csv, subprocess, tempfile
from pathlib import Path
with tempfile.TemporaryDirectory() as work:
    exe = str(Path(work) / 'events')
    subprocess.run([os.environ.get('CC', 'cc'),'-std=c11','-Wall','-Wextra','-Werror','-pedantic',
                    'startup.c','-o',exe],check=True)
    for mode,reason,tick in [('normal','OK',None),('noise','OK',None),
            ('lost','LOST',5050),('stall','START_TIMEOUT',8000),
            ('oc','OC',5000),('uv','UV',5000),('ov','OV',5000),('hot','HOT',5000)]:
        rows=list(csv.DictReader(subprocess.check_output([exe,mode],text=True).splitlines()))
        first=lambda state:next((int(r['tick']) for r in rows if r['state']==state),None)
        assert first('RAMP')==2000 and first('TRIP')==tick
        assert first('RUN')==(None if mode=='stall' else 3600)
        assert rows[-1]['tick']=='8999' and rows[-1]['fault']==reason
        for r in rows:
            off=tick is not None and int(r['tick'])>=tick
            assert r['enable_request']==str(int(not off))
            assert r['fault']==(reason if off else 'OK')
        changes=[(r['tick'],r['sector']) for i,r in enumerate(rows)
                 if i and r['sector']!=rows[i-1]['sector']]
        if mode=='normal':
            reference=changes
            assert ('3652','5') in changes and ('3750','0') in changes
        if mode=='noise':
            assert changes==reference and rows[-1]['streak']==normal_streak
        if mode=='normal': normal_streak=rows[-1]['streak']
        print(f'{mode:7} RUN={str(first("RUN")):4} TRIP={str(tick):4} {reason}')
