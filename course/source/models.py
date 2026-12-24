N1=".model N1 NMOS(Level=1 Vto=0.5 Kp=170u Lambda=0.1 Gamma=0.45 Phi=0.8 Tox=4n Cgso=0.3n Cgdo=0.3n Cj=1m Cjsw=0.2n)"
P1=".model P1 PMOS(Level=1 Vto=-0.5 Kp=60u Lambda=0.1 Gamma=0.45 Phi=0.8 Tox=4n Cgso=0.3n Cgdo=0.3n Cj=1m Cjsw=0.2n)"
QN=".model QN NPN(Is=1e-16 Bf=150 Vaf=80 Tf=0.3n Cje=0.5p Cjc=0.3p)"
QP=".model QP PNP(Is=1e-16 Bf=50 Vaf=50 Tf=5n Cje=0.5p Cjc=0.5p)"
