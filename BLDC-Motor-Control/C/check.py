"""Run with python3 check.py. Only the standard library and a C11 compiler are needed."""
import os
import subprocess as sp, csv, math, tempfile, pathlib
def run(sub,*args):
    with tempfile.TemporaryDirectory() as tmp:
        exe=str(pathlib.Path(tmp)/'sim')
        sp.run([os.environ.get('CC', 'cc'),'-std=c11','-O2','-Wall','-Wextra',f'-DSUB={sub}','motor.c','-lm','-o',exe],check=True)
        rows=list(csv.reader(sp.check_output([exe,*args],text=True).splitlines()))
    data=[list(map(float,r)) for r in rows[1:]]
    assert len(data)==24000 and all(math.isfinite(x) for r in data for x in r)
    assert max(abs(sum(r[4:7])) for r in data)<2e-6
    assert max(max(r[9:12])-min(r[9:12]) for r in data)<24.00001
    print('SUB',sub,'args',args,'peak A',round(max(abs(x) for r in data for x in r[4:7]),3))
    for a,b in [(0,2000),(4000,6000),(10000,12000),(20000,24000)]:
        d=data[a:b]
        avg=lambda j:sum(r[j] for r in d)/len(d)
        rmse=math.sqrt(sum((r[2]-r[1])**2 for r in d)/len(d))
        print('%4.2f-%4.2f  true %8.2f  estimate %8.2f  RMSE %6.2f rpm'%(a/20000,b/20000,avg(1),avg(2),rmse))
    if not args: assert abs(avg(1)-2200)<5 and rmse<5
    return avg(1)
base=run(10)
assert abs(run(20)-base)<2
run(10,'.5')
run(10,'.4','.00072')
run(10,'.4','.0006','.1')
