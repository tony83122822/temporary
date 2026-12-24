import subprocess,re,sys
from spicelib.editor.qsch_editor import QschEditor
from spicelib import AscEditor
O='/mnt/project-files/lesson-01-rc-low-pass/circuits/'
P={'voltage':[(0,16),(0,96)],'res':[(16,16),(16,96)],'cap':[(16,0),(16,64)]}
for n in('ac','step'):
    e=QschEditor(O+f'rc_lowpass_{n}.qsch'); e.save_netlist(f'q_{n}.net'); print(open(f'q_{n}.net').read())
    # independent connectivity check of the .asc
    L=open(O+f'rc_lowpass_{n}.asc').read().splitlines(); par={}
    def f(x):
        par.setdefault(x,x)
        while par[x]!=x:x=par[x]
        return x
    fl={};S=[]
    W=[tuple(map(int,l.split()[1:])) for l in L if l.startswith('WIRE')]
    for l in L:
        w=l.split()
        if w[0]=='FLAG': fl[(int(w[1]),int(w[2]))]=w[3]
        if w[0]=='SYMBOL':
            x,y=int(w[2]),int(w[3]); S.append((w[1],[(x-b,y+a) if w[4]=='R90' else (x+a,y+b) for a,b in P[w[1]]]))
    for a,b,c,d in W:
        par[f((a,b))]=f((c,d))
        for p in list(fl)+[p for s in S for p in s[1]]:
            if min(a,c)<=p[0]<=max(a,c) and min(b,d)<=p[1]<=max(b,d): par[f(p)]=f((a,b))
    nm={f(p):v for p,v in fl.items()}
    print([(s,[nm.get(f(p)) for p in ps]) for s,ps in S])
