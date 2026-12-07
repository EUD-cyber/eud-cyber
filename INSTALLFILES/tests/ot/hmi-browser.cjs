const http=require('node:http'),path=require('node:path'),fs=require('node:fs'),assert=require('node:assert/strict');
const {chromium}=require('playwright');
const root=path.resolve(__dirname,'../../DOCKERFILES/OT-PROCESS');
let status='running',fail=false,enabled=1,actuator=75,target=600;
const server=http.createServer((req,res)=>{
  if(req.url==='/api/state'){
    if(fail){res.statusCode=503;res.end();return;}
    res.setHeader('Content-Type','application/json');res.end(JSON.stringify({'water-tank':{status,data:{value:650,target,actuator,automatic:1,enabled,disturbance:20,alarm:0,tick:42,model:1},ageSeconds:status==='offline'?15:0,lastRead:Date.now()/1000,target:{host:'192.168.3.20',port:502}},cooling:{status:'offline',data:null,ageSeconds:null,target:{host:'192.168.3.20',port:1502}}}));return;
  }
  const name=req.url==='/'?'hmi.html':req.url.slice(1);
  if(!['hmi.html','hmi.js','hmi.css'].includes(name)){res.statusCode=404;res.end();return;}
  res.setHeader('Content-Type',name.endsWith('.js')?'text/javascript':name.endsWith('.css')?'text/css':'text/html');res.end(fs.readFileSync(path.join(root,name)));
});
(async()=>{
  await new Promise(r=>server.listen(0,'127.0.0.1',r));const browser=await chromium.launch({headless:true});
  const page=await browser.newPage({viewport:{width:1366,height:1050}}),errors=[];page.on('pageerror',e=>errors.push(e.message));
  try{
    await page.goto('http://127.0.0.1:'+server.address().port);await page.waitForFunction(()=>document.getElementById('status').textContent==='RUNNING');await page.waitForTimeout(1200);
    assert.equal(await page.locator('#value').innerText(),'65.0 %');
    assert.equal(await page.locator('#rotor').evaluate(el=>getComputedStyle(el).animationName),'spin');
    fs.mkdirSync('guacvm-evidence',{recursive:true});await page.screenshot({path:'guacvm-evidence/ot-hmi-running.png',fullPage:true});
    target=720;await page.waitForFunction(()=>document.getElementById('setpoint').textContent==='72.0 %');
    assert.match(await page.locator('#events').innerText(),/target 600 → 720/);
    status='stopped';enabled=0;actuator=0;await page.waitForFunction(()=>document.getElementById('status').textContent==='STOPPED');
    assert.equal(await page.locator('#rotor').evaluate(el=>getComputedStyle(el).animationName),'none');
    status='offline';await page.waitForFunction(()=>document.getElementById('status').textContent==='OFFLINE');
    assert.match(await page.locator('#notice').innerText(),/unknown/);assert.equal(await page.locator('#value').innerText(),'65.0 %');
    await page.screenshot({path:'guacvm-evidence/ot-hmi-offline.png',fullPage:true});
    await page.locator('#model').selectOption('cooling');assert.equal(await page.locator('#value').innerText(),'—');
    await page.locator('#model').selectOption('water-tank');status='running';actuator=50;enabled=1;
    await page.waitForFunction(()=>document.getElementById('status').textContent==='RUNNING');
    fail=true;await page.waitForFunction(()=>document.getElementById('notice').textContent.startsWith('OBSERVER UNAVAILABLE'));
    fail=false;await page.waitForFunction(()=>document.getElementById('status').textContent==='RUNNING');
    await page.emulateMedia({reducedMotion:'reduce'});assert.equal(await page.locator('#rotor').evaluate(el=>getComputedStyle(el).animationName),'none');
    await page.setViewportSize({width:390,height:844});assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false);
    assert.deepEqual(errors,[]);console.log('OT HMI browser: animation, controls, offline, observer failure, recovery and responsive layout passed.');
  }finally{await browser.close();await new Promise(r=>server.close(r));}
})().catch(error=>{console.error(error);process.exitCode=1;server.close();});
