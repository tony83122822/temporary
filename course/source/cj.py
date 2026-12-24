"""circuitjs1 files: link builder and a check on the live falstad.com simulator."""
import urllib.parse,json,subprocess,os
def link(t): return "https://www.falstad.com/circuit/circuitjs.html?cct="+urllib.parse.quote_plus(t)
def run(jobs,ms=9000,shots=None):
    """jobs {name:(text,[element numbers],"v"/"d")}: returns {name:{t:[..],y:[[..]]}}; y is voltage difference across each element"""
    js="""const {chromium}=require('playwright');const J=JSON.parse(require('fs').readFileSync(process.argv[2]));
(async()=>{const b=await chromium.launch();const R={};await Promise.all(Object.entries(J.jobs).map(async([n,[u,els]])=>{
const p=await b.newPage({viewport:{width:1100,height:900},deviceScaleFactor:J.shots?2:1});await p.goto(u,{waitUntil:'load'});await p.waitForFunction(()=>window.CircuitJS1&&CircuitJS1.getTime()>0,null,{timeout:60000});
R[n]=await p.evaluate(([els,ms])=>new Promise(res=>{const S=[];const E=CircuitJS1.getElements();CircuitJS1.ontimestep=()=>S.push([CircuitJS1.getTime(),...els.map(i=>E[i].getVoltageDiff())]);setTimeout(()=>res({types:E.map(e=>e.getType()),S}),ms)}),[els,J.ms]);
if(J.shots)await p.screenshot({path:J.shots+'/cj_'+n+'.png'});}));require('fs').writeFileSync(process.argv[3],JSON.stringify(R));await b.close()})().catch(e=>{console.error(e);process.exit(1)})"""
    d="/tmp/w/cjrun"; os.makedirs(d,exist_ok=True); open(d+"/r.js","w").write(js)
    json.dump(dict(jobs={n:(link(t)+('&whiteBackground=true' if shots else ''),e) for n,(t,e) in jobs.items()},ms=ms,shots=shots),open(d+"/j.json","w"))
    r=subprocess.run(["node",d+"/r.js",d+"/j.json",d+"/o.json"],capture_output=True,text=True,timeout=110)
    if r.returncode: raise SystemExit(r.stderr[-800:])
    return json.load(open(d+"/o.json"))

def pic(n,d="/tmp/w/figs",box=None):
    """crop the screenshot of job n (white background) to the drawing"""
    from PIL import Image,ImageChops
    a=Image.open(f"{d}/cj_{n}.png").convert("RGB"); a=a.crop(box or (8,62,1850,a.height-172)); k=ImageChops.difference(a,Image.new("RGB",a.size,"white")).convert("L").point(lambda v:255*(v>24)).getbbox()
    p=f"{d}/cjp_{n}.png"; a.crop((max(k[0]-16,0),max(k[1]-16,0),k[2]+16,k[3]+16)).save(p); return p
