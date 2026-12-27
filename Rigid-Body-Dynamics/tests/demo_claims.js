// Runs the figures' own code without a browser and checks what the captions say.
const fs=require('fs'),vm=require('vm'),W=__dirname+'/../web/';
globalThis.matchMedia=()=>({matches:false});
let d=fs.readFileSync(W+'demos.js','utf8');d=d.slice(0,d.indexOf('  // ---- line chart'))+' globalThis.D=D;}';
vm.runInThisContext(fs.readFileSync(W+'physics.js','utf8')+';globalThis.RBD=RBD;');vm.runInThisContext(d);
const go=(n,o,T,each)=>{const x=D[n],s={};x.controls.forEach(c=>s[c.id]=c.value);Object.assign(s,o);x.start(s);for(let i=0;i<T*60;i++){x.tick(1/60,s);each&&each(s,i/60)}return s};
const job=process.argv[2];
if(job==='track')for(const c of[0,1,2])for(const pay of[0,1]){let e=0,n=0;go('track',{c,pay},5,(s,t)=>{if(t>1){e+=s.err.at(-1)**2;n++}});console.log('track',c,pay,(Math.sqrt(e/n)*57.3).toFixed(2)+' deg')}
if(job==='elastic')for(const pay of[0,.05,.1,.3])for(const c of[0,1,2]){const s=go('elastic',{c,pay},5);console.log('elastic',pay,c,(Math.sqrt(s.err.reduce((a,x)=>a+x*x,0)/s.err.length)*57.3).toFixed(4)+' deg')}
if(job==='acro')for(const dd of[1.5,1.7,2,2.3,2.6,3])for(const lim of[5,10,30]){const s=go('acrobot',{d:dd,lim},4);console.log('acrobot',dd,lim,s.fell?'falls':'ok')}
if(job==='quad')for(const mu of[.6,.4,.3,.2,.1])for(const push of[0,1]){let p0,slip=0,h=9,re=0;const s=go('quadruped',{mu},4,(s,t)=>{const T=RBD.fk(s.m,s.q),F=s.feet.map(([i,r])=>RBD.act(T[i],r));if(t<.5){p0=F;return}if(push&&!s.done){s.push=.15;s.done=1}F.forEach((x,k)=>slip=Math.max(slip,Math.hypot(x[0]-p0[k][0],x[1]-p0[k][1])));h=Math.min(h,RBD.pos(s.q[0])[2]);});console.log('quad',mu,push?'push':'    ','slip mm',(slip*1000).toFixed(1),'min height',h.toFixed(3),'t',s.t.toFixed(1))}
if(job==='drop')for(const b of[0,.2,1])for(const h of[4,10]){let mx=0;const s=go('drop',{b,h,e:0},5,(s,t)=>{});const low=Math.min(...s.B.pts.map(([,r])=>RBD.act(s.q[0],r)[2]));console.log('drop beta',b,'h',h,'rest depth mm',(low*1000).toFixed(3))}
if(job==='lim')for(const lim of[1,2,3,4])console.log('acrobot 1.5 limit',lim,go('acrobot',{d:1.5,lim},4).fell?'falls':'ok');
if(job==='pen')for(const b of[0,.2,1])for(const h of[1,4,10]){let mn=0,mv=0;go('drop',{b,h,e:0},3,s=>{mn=Math.min(mn,...s.B.pts.map(([,r])=>RBD.act(s.q[0],r)[2]))});console.log('deepest mm beta',b,'h',h,(mn*1000).toFixed(2))}
