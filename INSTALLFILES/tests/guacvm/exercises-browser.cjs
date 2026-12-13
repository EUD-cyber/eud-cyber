/* Real portal rendering with deterministic Git API fixtures; no production writes. */
const http=require('node:http'),fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {chromium}=require('playwright');
const root=path.resolve(__dirname,'../../../'),web=path.join(root,'INSTALLFILES/GUACVM/nginx/web');
const sourceMetadata=JSON.parse(fs.readFileSync(path.join(root,'EXERCISES/metadata.json')));
const metadata=structuredClone(sourceMetadata.pages);
for(const p of Object.values(metadata))for(const tag of p.curriculum||[]) {
  const course=sourceMetadata.curriculum_catalog[tag.stage],subject=course.subjects[tag.subject];
  tag.source=course.source;tag.goals=(tag.goals||[]).map(number=>({number,text:subject.goals[number]}));
}
let revision='a'.repeat(40),stale=false,fail=false,delay=false;
const pages=()=>[...Object.entries(metadata).map(([p,v])=>({path:p,...v})),...(revision[0]==='b'?[{path:'EXERCISES/NEW/README.md',title:'New Git exercise',category:'New',summary:'Appears without reinstall',difficulty:'',objectives:[]}]:[]),{path:'EXERCISES/UNSAFE/README.md',title:'Unsafe content fixture',category:'Testing',summary:'',difficulty:'',objectives:[],placement:'extra',placement_reason:'Optional unassigned exercise',progression:{knowledge:['Basic lab skills'],required:[],recommended:[],next:[]}}];
const server=http.createServer(async(req,res)=>{
  const url=new URL(req.url,'http://localhost');
  if(url.pathname==='/api/capture'){res.setHeader('Content-Type','application/json');res.end('{"enabled":false}');return;}
  if(url.pathname.startsWith('/api/exercises')) {
    res.setHeader('Content-Type','application/json');
    if(fail){res.statusCode=503;res.end('{"error":"Git unavailable; no cached page"}');return;}
    if(url.pathname==='/api/exercises') {res.end(JSON.stringify({pages:pages(),revision,checkedAt:1796650000,stale}));return;}
    const p=url.searchParams.get('path');let markdown;
    if(p==='EXERCISES/NEW/README.md')markdown='# Newly published exercise\n\nUpdated automatically.';
    else if(p==='EXERCISES/UNSAFE/README.md')markdown='# Untrusted\n\n<script>window.pwned=1</script><img src="https://tracker.invalid/image" onerror="window.pwned=1"><iframe srcdoc="x"></iframe><form><input name="exerciseSearch"></form>\n\n[Bad](javascript:alert(1))\n\n[Malformed](http://[)\n\n```html\n<script>example only</script>\n```';
    else markdown=fs.readFileSync(path.join(root,p),'utf8');
    if(p==='EXERCISES/PATH/APPSEC/APPSEC-004.03/README.md')await new Promise(r=>setTimeout(r,80));
    if(delay&&p==='EXERCISES/PATH/OT/OT-001.02/README.md')await new Promise(r=>setTimeout(r,350));
    res.end(JSON.stringify({path:p,revision,markdown,fetchedAt:1796650000,stale,source:'https://github.com/EUD-cyber/eud-cyber/blob/'+revision+'/'+p}));return;
  }
  const file=path.join(web,url.pathname==='/'?'index.html':url.pathname);
  if(!file.startsWith(web+path.sep)||!fs.existsSync(file)){res.statusCode=404;res.end();return;}
  res.setHeader('Content-Type',file.endsWith('.js')?'text/javascript':file.endsWith('.css')?'text/css':'text/html');res.end(fs.readFileSync(file));
});
(async()=>{
  await new Promise(r=>server.listen(0,'127.0.0.1',r));const base='http://127.0.0.1:'+server.address().port;
  const browser=await chromium.launch({headless:true});const page=await browser.newPage({viewport:{width:1440,height:1000}});
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  try {
    await page.goto(base+'/pages/exercises.html');await page.locator('#exerciseContent h1').waitFor();
    assert.match(await page.locator('#exerciseContent').innerText(),/CyberLab exercises/);
    assert.equal(await page.locator('nav.tabs a.active').innerText(),'Exercises');
    assert.equal(await page.locator('html').getAttribute('lang'),'en');
    assert.equal(await page.locator('.exercise-sidebar h1').innerText(),'Exercises');
    assert.equal(await page.getByLabel('Search exercises').getAttribute('placeholder'),'Title, topic or learning objective…');
    assert.equal(await page.locator('#exerciseCategory option').first().innerText(),'All categories');
    assert.match(await page.locator('#exerciseCount').textContent(),/^\d+ of \d+ pages$/);
    assert.equal(await page.locator('#exerciseList').isVisible(),false);
    assert.equal(await page.locator('#exerciseCount').isVisible(),false);
    assert.equal(await page.locator('#exerciseContent h2').filter({hasText:'New learning-path exercises'}).count(),0);
    const library=page.locator('#exerciseContent h2').filter({hasText:/^Exercise library$/});
    assert.equal(await library.count(),1);
    // Every exercise link belongs to the same table, including the later Hx tasks.
    const table=page.locator('#exerciseContent table').first();
    assert.equal(await table.locator('tbody tr').count(),Object.keys(metadata).filter(p=>p!=='EXERCISES/README.md').length);
    assert.equal(await table.getByRole('link',{name:'Apache TLS and mTLS: before and after client import',exact:true}).count(),1);
    assert.equal(await table.locator('a').filter({hasText:'Design and verify a small backup'}).count(),1);
    assert.equal(await table.getByRole('link',{name:'Juice Shop',exact:true}).count(),1);
    assert.equal(await table.getByRole('columnheader',{name:'Code',exact:true}).count(),1);
    const exampleCode=metadata['EXERCISES/PATH/APPSEC/APPSEC-001.01/README.md'].exercise_code;
    assert.equal(await table.getByRole('cell',{name:exampleCode,exact:true}).count(),1);
    // Both path tables render the agreed areas; path links open original tasks.
    const pathNames=['Networks and network security','Offensive security','Web and application security','Defensive security and hardening','Log analysis, detection and incident response','Identity and access management','Data security and recovery','GRC, risk and security management','OT and IoT security'];
    const focus=page.locator('#exerciseContent table').nth(1);
    const routes=page.locator('#exerciseContent table').nth(2);
    assert.equal(await focus.locator('tbody tr').count(),9);
    assert.equal(await routes.locator('tbody tr').count(),9);
    for(const name of pathNames) {
      assert.equal(await focus.getByRole('cell',{name,exact:true}).count(),1);
      assert.equal(await routes.getByRole('cell',{name,exact:true}).count(),1);
    }
    const routeTargets=await routes.locator('a').evaluateAll(links=>links.map(a=>new URLSearchParams(new URL(a.href).hash.slice(1)).get('page')));
    assert.deepEqual([...new Set(routeTargets)].sort(),Object.keys(metadata).filter(p=>p!=='EXERCISES/README.md').sort());
    fs.mkdirSync('guacvm-evidence',{recursive:true});
    await page.screenshot({path:'guacvm-evidence/exercises-overview-desktop.png',fullPage:true});
    await page.setViewportSize({width:390,height:844});
    assert.equal(await page.locator('#exerciseList').isVisible(),false);
    assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false);
    await page.screenshot({path:'guacvm-evidence/exercises-overview-mobile.png',fullPage:true});
    await page.setViewportSize({width:1440,height:1000});
    await routes.locator('tr').filter({has:page.getByRole('cell',{name:'Identity and access management',exact:true})}).getByRole('link',{name:'Apache TLS and mTLS',exact:true}).click();
    await page.locator('#exerciseContent h1').filter({hasText:'TLS and mTLS'}).waitFor();
    assert.match(await page.locator('#exerciseMeta').innerText(),/Network Security/);
    await page.goBack();await page.locator('#exerciseContent h1').filter({hasText:'CyberLab exercises'}).waitFor();
    const newIds=new Set(['cloud-security-transparency','grc-risk-register','proactive-export-control','windows-login-events','windows-logon-wazuh','radius-accounting-session','token-after-password-change','data-breach-tabletop','ospf-hello','ospf-md5','ospf-faults','ospf-lsa','ospf-areas']);
    const newTasks=Object.entries(metadata).filter(([p,v])=>newIds.has(v.id));
    assert.equal(newTasks.length,13);
    for(const [path,item] of newTasks) {
      await table.getByRole('link',{name:item.title,exact:true}).click();
      await page.locator('#exerciseContent h1').filter({hasText:item.title}).waitFor();
      assert.equal(await page.locator('#exerciseContent h2').filter({hasText:/^CyberLab preparation$/}).count(),1);
      assert.equal(await page.locator('#exerciseContent h2').filter({hasText:/^Lab requirements$/}).count(),1);
      if(item.id==='windows-login-events'||item.id==='windows-logon-wazuh')assert.match(await page.locator('#exerciseContent').innerText(),/Windows is not installed by default/);
      assert.match(await page.locator('#exerciseContent').innerText(),/Complete first/);
      assert.match(await page.locator('#exerciseLearning').innerText(),/Required knowledge/);
      assert.equal(await page.getByRole('link',{name:'Read this exercise in Danish ↗',exact:true}).getAttribute('href'),item.notion_url);
      if(item.id==='windows-login-events')await page.screenshot({path:'guacvm-evidence/exercises-windows-login.png',fullPage:true});
      if(item.id.startsWith('ospf-')) {
        assert.match(await page.locator('#exerciseContent').innerText(),/SHA256 OK/);
        assert.match(await page.locator('#exerciseContent').innerText(),/ospf\.msg == 1/);
        if(item.id==='ospf-areas')assert.match(await page.locator('#exerciseLearning').innerText(),/Extra exercise/);
        if(item.id==='ospf-hello')await page.screenshot({path:'guacvm-evidence/exercises-ospf-hello.png',fullPage:true});
      }
      await page.goBack();await page.locator('#exerciseContent h1').filter({hasText:'CyberLab exercises'}).waitFor();
    }
    await table.getByRole('link',{name:'Juice Shop',exact:true}).click();
    await page.locator('#exerciseList').waitFor({state:'visible'});
    await page.waitForFunction(()=>document.getElementById('exerciseContent').getAttribute('aria-busy')==='false');
    assert.equal(await page.locator('#exerciseList').isVisible(),true);
    await page.goBack();await page.locator('#exerciseContent h1').filter({hasText:'CyberLab exercises'}).waitFor();
    assert.equal(await page.locator('#exerciseList').isVisible(),false);
    assert.match(await page.locator('#exerciseSync').innerText(),/^Updated from Git /);
    assert.equal(await page.locator('#exerciseRefresh').innerText(),'Refresh from Git');
    assert.equal(await page.locator('#exerciseSource').innerText(),'View on Git ↗');
    await page.locator('#exerciseSearch').fill('no-matching-exercise-123');
    assert.equal(await page.locator('#exerciseList').isVisible(),true);
    assert.equal(await page.locator('#exerciseList').innerText(),'No exercises match your search.');
    await page.locator('#exerciseSearch').fill('');
    assert.equal(await page.locator('#exerciseList').isVisible(),false);
    await page.locator('#exerciseSearch').fill(exampleCode);
    assert.equal(await page.locator('#exerciseList a').count(),1);
    await page.locator('#exerciseList a').click();
    await page.locator('#exerciseContent h1').filter({hasText:exampleCode}).waitFor();
    assert.match(await page.locator('#exerciseContent h1').innerText(),new RegExp(exampleCode.replace('.','\\.')));
    assert.match(await page.locator('#exerciseContent').innerText(),new RegExp('Exercise code: '+exampleCode.replace('.','\\.')));
    await page.locator('#exerciseSearch').fill('');
    await page.locator('#exercisePlacement').selectOption('extra');
    assert.equal(await page.locator('#exerciseList a').count(),1+Object.values(metadata).filter(p=>p.placement==='extra').length);
    await page.locator('#exercisePlacement').selectOption('');
    await page.locator('#exerciseStage').selectOption('H5');
    await page.locator('#exerciseSubject').selectOption('Application Security 3');
    const app5=Object.values(metadata).filter(p=>(p.curriculum||[]).some(t=>t.stage==='H5'&&t.subject==='Application Security 3')).length;
    assert.ok(app5>0);assert.equal(await page.locator('#exerciseList a').count(),app5);
    await page.locator('#exerciseCategory').selectOption('Supply chain');
    assert.equal(await page.locator('#exerciseList a').count(),2);
    await page.locator('#exerciseList a').filter({hasText:'Container SBOM'}).click();
    await page.locator('#exerciseMeta').filter({hasText:'H5 · Application Security 3'}).waitFor();
    assert.match(await page.locator('#exerciseMeta').innerText(),/H5 · Application Security 3/);
    // Both filters survive a Git refresh, including a cached response.
    stale=true;await page.locator('#exerciseRefresh').click();
    await page.waitForFunction(()=>!document.getElementById('exerciseRefresh').disabled);
    assert.equal(await page.locator('#exerciseStage').inputValue(),'H5');
    assert.equal(await page.locator('#exerciseSubject').inputValue(),'Application Security 3');
    assert.equal(await page.locator('#exerciseList a').count(),2);
    stale=false;
    await page.locator('#exerciseStage').selectOption('H3');
    assert.equal(await page.locator('#exerciseSubject').inputValue(),'');
    assert.equal(await page.locator('#exerciseSubject option[value="Application Security 3"]').count(),0);
    await page.locator('#exerciseSubject').selectOption('Application Security 1');
    const supply3=Object.values(metadata).filter(p=>p.category==='Supply chain'&&(p.curriculum||[]).some(t=>t.stage==='H3'&&t.subject==='Application Security 1')).length;
    assert.ok(supply3>0);assert.equal(await page.locator('#exerciseList a').count(),supply3);
    await page.locator('#exerciseCategory').selectOption('');
    await page.locator('#exerciseStage').selectOption('H4');
    assert.equal(await page.locator('#exerciseSubject').inputValue(),'Application Security 1');
    const app4=Object.values(metadata).filter(p=>(p.curriculum||[]).some(t=>t.stage==='H4'&&t.subject==='Application Security 1')).length;
    assert.equal(await page.locator('#exerciseList a').count(),app4);
    await page.locator('#exerciseStage').selectOption('');await page.locator('#exerciseSubject').selectOption('');
    await page.locator('#exerciseSearch').fill('Network Security 3');
    assert.ok(await page.locator('#exerciseList a').count()>0);
    await page.locator('#exerciseSearch').fill('machine learning');
    assert.ok(await page.locator('#exerciseList a').filter({hasText:'Wazuh SSH'}).count());
    await page.locator('#exerciseList a').filter({hasText:'Wazuh SSH'}).click();
    await page.locator('#exerciseContent h1').filter({hasText:'SSH authentication'}).waitFor();
    assert.match(await page.locator('#exerciseLearning').innerText(),/Complete first/);
    assert.match(await page.locator('#exerciseLearning').innerText(),/Wazuh: trace the log chain/);
    await page.locator('#exerciseLearning summary').click();
    assert.match(await page.locator('#exerciseLearning').innerText(),/Lærlingen/);
    assert.match(await page.locator('#exerciseLearning').innerText(),/H3 · Information and Cybersecurity 3/);
    assert.match(await page.locator('#exerciseLearning').innerText(),/H5 · Detection and Response 2/);
    await page.locator('#exerciseLearning a').filter({hasText:'Wazuh: trace the log chain'}).click();
    await page.locator('#exerciseContent h1').filter({hasText:'Follow one event'}).waitFor();
    await page.locator('#exerciseSearch').fill('water tank');await page.locator('#exerciseList a').filter({hasText:'OT: water tank'}).click();
    await page.locator('#exerciseContent h1').filter({hasText:'Observe and control'}).waitFor();
    assert.ok(await page.locator('#exerciseContent pre').count()>0);
    await page.locator('#exerciseSearch').fill('');
    const link=page.locator('#exerciseContent a').filter({hasText:'visual HMI'});await link.click();
    await page.locator('#exerciseContent h1').filter({hasText:'Build a visual HMI'}).waitFor();
    assert.match(page.url(),/OT-003\.03/);
    await page.goBack();await page.locator('#exerciseContent h1').filter({hasText:'Observe and control'}).waitFor();
    await page.locator('#exerciseCategory').selectOption('OT / ICS');
    assert.equal(await page.locator('#exerciseList a').count(),Object.values(metadata).filter(p=>p.category==='OT / ICS').length);
    fs.mkdirSync('guacvm-evidence',{recursive:true});
    await page.evaluate(()=>window.scrollTo(0,0));await page.waitForTimeout(100);
    await page.screenshot({path:'guacvm-evidence/exercises-desktop.png',fullPage:true});
    // New content is discovered by sync, without reloading/installing the portal.
    revision='b'.repeat(40);await page.locator('#exerciseRefresh').click();
    await page.waitForFunction(()=>!document.getElementById('exerciseRefresh').disabled);
    await page.locator('#exerciseCategory').selectOption('');
    await page.locator('#exerciseList a').filter({hasText:'New Git exercise'}).click();
    await page.locator('#exerciseContent h1').filter({hasText:'Newly published'}).waitFor();
    stale=true;await page.evaluate(()=>document.dispatchEvent(new Event('visibilitychange')));
    await page.locator('#exercisePageStatus').filter({hasText:'Cached copy'}).waitFor();
    assert.match(await page.locator('#exerciseSync').innerText(),/^Cached overview · Git is unavailable\. Last checked /);
    stale=false;await page.evaluate(()=>document.dispatchEvent(new Event('visibilitychange')));
    await page.waitForFunction(()=>document.getElementById('exercisePageStatus').textContent==='');
    await page.locator('#exerciseList a').filter({hasText:'Unsafe content fixture'}).click();
    await page.locator('#exerciseContent h1').filter({hasText:'Untrusted'}).waitFor();
    assert.equal(await page.evaluate(()=>window.pwned),undefined);
    assert.match(await page.locator('#exerciseLearning').innerText(),/Extra exercise/);
    assert.equal(await page.locator('#exerciseContent script,#exerciseContent iframe,#exerciseContent img,#exerciseContent form,#exerciseContent input,#exerciseContent a[href^="javascript:"]').count(),0);
    assert.match(await page.locator('#exerciseContent pre').innerText(),/<script>example only/);
    assert.equal(await page.locator('#exerciseSearch').count(),1);
    fail=true;await page.locator('#exerciseRefresh').click();
    await page.locator('#exerciseError').filter({hasText:'Git unavailable'}).waitFor();
    assert.equal(await page.locator('#exerciseSync').innerText(),'Could not contact Git.');
    fail=false;stale=false;delay=true;
    await page.locator('#exerciseList a').filter({hasText:'OT: water tank'}).click();
    await page.locator('#exerciseList a').filter({hasText:'OT: cooling loop'}).click();
    await page.locator('#exerciseContent h1').filter({hasText:'Cooling loop:'}).waitFor();
    await page.waitForTimeout(500);assert.match(await page.locator('#exerciseContent h1').innerText(),/Cooling loop:/);
    await page.setViewportSize({width:390,height:844});
    await page.evaluate(()=>window.scrollTo(0,0));await page.waitForTimeout(100);
    await page.screenshot({path:'guacvm-evidence/exercises-mobile.png',fullPage:true});
    assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false);
    assert.deepEqual(errors,[]);console.log('Exercises browser: navigation, live update, cached mode, XSS, race and mobile passed.');
  } finally {await browser.close();await new Promise(r=>server.close(r));}
})().catch(error=>{console.error(error);process.exitCode=1;server.close();});
