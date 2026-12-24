const {chromium}=require('playwright');const L=require('./links.json');
(async()=>{const b=await chromium.launch();
await Promise.all([['sine',null],['sine','159.15'],['sine','15915'],['square',null]].map(async([n,f])=>{
 const p=await b.newPage({viewport:{width:1200,height:800}});const u=f?L[n].replace('1591.5',f):L[n];
 await p.goto(u,{waitUntil:'load'});await p.waitForFunction(()=>window.CircuitJS1&&CircuitJS1.getTime()>0);
 const r=await p.evaluate(()=>new Promise(res=>{let m=0,t0=CircuitJS1.getTime(),S=[];const e=()=>CircuitJS1.getElements()[2].getVoltageDiff();
  CircuitJS1.ontimestep=()=>{const t=CircuitJS1.getTime(),v=e();if(t>t0+1e-3)m=Math.max(m,v);S.push([t,v])};
  setTimeout(()=>res({m,n:S.length,t0,t1:CircuitJS1.getTime(),S:S.filter(s=>{const x=s[0]%0.002;return Math.abs(x-1e-4)<6e-7||Math.abs(x-5e-4)<6e-7}).slice(0,4)}),20000)}));
 console.log(n,f,JSON.stringify(r));if(!f)await p.screenshot({path:`cj_${n}.png`})}));
await b.close()})()
