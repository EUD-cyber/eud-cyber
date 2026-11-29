const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');
(async () => {
  const browser = await chromium.launch({headless:true});
  const page = await browser.newPage({viewport:{width:1280,height:1000}});
  const errors = []; page.on('pageerror',e=>errors.push(e.message));
  try {
    for (let i=0;;i++) {
      try { await page.goto('http://127.0.0.1:5055/pages/settings.html'); break; }
      catch(e) {if(i===30) throw e;await new Promise(r=>setTimeout(r,300));}
    }
    await page.locator('.vm-row').first().waitFor();
    const count = await page.locator('.vm-row').count();
    assert(count>=23);
    assert.equal(await page.getByRole('button',{name:'Rediger',exact:true}).count(),count);
    assert.equal(await page.getByRole('button',{name:'Fjern',exact:true}).count(),count);
    await page.getByRole('button',{name:'Tilføj forbindelse',exact:true}).click();
    assert.deepEqual(await page.locator('[name=protocol] option').allTextContents(),['RDP','SSH','VNC','HTTP','HTTPS']);
    assert.equal(await page.locator('[name=name]').getAttribute('placeholder'),'Skriv systemnavn her');
    assert.equal(await page.locator('[placeholder*=MrNobody]').count(),0);
    await page.getByRole('button',{name:'Annuller',exact:true}).click();
    // Empty portal state must still permit creation; leave fixture DB rows intact.
    const removeAll = await page.evaluate(async () => {
      const {connections} = await (await fetch('/api/vm-connections')).json();
      for(const r of connections) {
        const response = await fetch('/api/vm-connections/'+r.key,{method:'DELETE',headers:{'Content-Type':'application/json','Idempotency-Key':crypto.randomUUID()},body:JSON.stringify({version:r.version})});
        if(!response.ok) return await response.text();
      }
      return '';
    });
    assert.equal(removeAll,'');
    await page.getByRole('button',{name:'Opdater liste',exact:true}).click();
    await page.getByText('Ingen forbindelser. Tilføj den første ovenfor.').waitFor();
    await page.getByRole('button',{name:'Tilføj forbindelse',exact:true}).click();
    await page.locator('[name=name]').fill('MrNobody Slave');
    await page.locator('[name=label]').fill('Slave SSH');
    await page.locator('[name=protocol]').selectOption('ssh');
    assert.equal(await page.locator('[name=port]').inputValue(),'22');
    await page.locator('[name=host]').fill('192.168.1.50');
    await page.locator('[name=username]').fill('ubuntu');
    await page.locator('[name=password]').fill('browser-fixture-secret');
    await page.getByRole('button',{name:'Gem forbindelse',exact:true}).click();
    await page.locator('#editConnection').waitFor({state:'hidden'});
    await page.locator('.vm-row').filter({hasText:'Slave SSH'}).waitFor();
    const data = await page.evaluate(async()=>await (await fetch('/api/vm-connections')).json());
    assert(!JSON.stringify(data).includes('browser-fixture-secret'));
    assert(data.connections[0].connectionId>0);
    await page.getByRole('button',{name:'Rediger',exact:true}).click();
    assert.equal(await page.locator('[name=password]').inputValue(),'');
    await page.locator('[name=label]').fill('Slave SSH renamed');
    await page.getByRole('button',{name:'Gem forbindelse',exact:true}).click();
    await page.locator('#editConnection').waitFor({state:'hidden'});
    await page.getByText('MrNobody Slave · Slave SSH renamed',{exact:true}).waitFor();
    fs.mkdirSync('guacvm-evidence',{recursive:true});
    await page.screenshot({path:'guacvm-evidence/settings-desktop.png',fullPage:true});
    await page.setViewportSize({width:390,height:844});
    await page.screenshot({path:'guacvm-evidence/settings-mobile.png',fullPage:true});
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    await page.goto('http://127.0.0.1:5055/');
    await page.getByRole('heading',{name:'MrNobody Slave',exact:true}).waitFor();
    await page.locator('.card-button').click();
    assert.match(await page.getByRole('link',{name:/Slave SSH renamed/}).getAttribute('href'),/^\/guacamole\/#\/client\//);
    await page.goto('http://127.0.0.1:5055/pages/settings.html');
    page.on('dialog',d=>d.accept());
    await page.getByRole('button',{name:'Fjern',exact:true}).click();
    await page.getByText('Ingen forbindelser. Tilføj den første ovenfor.').waitFor();
    for (const [protocol,port] of [['http',8080],['https',8443]]) {
      await page.getByRole('button',{name:'Tilføj forbindelse',exact:true}).click();
      await page.locator('[name=name]').fill('Web '+protocol);
      await page.locator('[name=label]').fill('Åbn '+protocol);
      await page.locator('[name=protocol]').selectOption(protocol);
      assert.equal(await page.locator('[name=port]').inputValue(),protocol==='http'?'80':'443');
      assert(await page.locator('#credentialFields').isHidden());
      assert(await page.locator('#externalPortField').isVisible());
      assert.equal(await page.locator('[name=externalPort]').count(),0);
      assert.equal(await page.locator('#assignedExternalPort').textContent(),'Vælges automatisk ved gemning');
      await page.locator('[name=host]').fill('172.20.0.99');
      await page.locator('[name=port]').fill(String(port));
      const sent=page.waitForRequest(r=>r.method()==='PUT' && r.url().includes('/api/vm-connections/'));
      await page.getByRole('button',{name:'Gem forbindelse',exact:true}).click();
      const payload=(await sent).postDataJSON();
      assert.equal(payload.port,port);
      assert(!Object.hasOwn(payload,'externalPort'));
      await page.locator('#editConnection').waitFor({state:'hidden'});
      await page.locator('.vm-row').filter({hasText:'Web '+protocol}).waitFor();
    }
    const webData=await page.evaluate(async()=>await (await fetch('/api/vm-connections')).json());
    const ports=Object.fromEntries(webData.connections.map(r=>[r.protocol,r.externalPort]));
    assert(Number.isInteger(ports.http) && Number.isInteger(ports.https));
    assert.notEqual(ports.http,ports.https);
    const httpRow=page.locator('.vm-row').filter({hasText:'Web http ·'});
    await httpRow.getByRole('button',{name:'Rediger',exact:true}).click();
    assert.equal(await page.locator('#assignedExternalPort').textContent(),String(ports.http));
    assert.equal(await page.locator('[name=port]').inputValue(),'8080');
    await page.locator('[name=protocol]').selectOption('https');
    assert.equal(await page.locator('[name=port]').inputValue(),'8080');
    assert.equal(await page.locator('#assignedExternalPort').textContent(),String(ports.http));
    await page.getByRole('button',{name:'Annuller',exact:true}).click();
    await page.setViewportSize({width:1280,height:1000});
    await page.screenshot({path:'guacvm-evidence/web-settings-desktop.png',fullPage:true});
    await page.setViewportSize({width:390,height:844});
    await page.screenshot({path:'guacvm-evidence/web-settings-mobile.png',fullPage:true});
    await page.getByRole('button',{name:'Tilføj forbindelse',exact:true}).click();
    await page.locator('[name=protocol]').selectOption('https');
    assert.equal(await page.locator('#connectionForm').evaluate(f=>f.scrollTop),0);
    const heading=await page.locator('#editHeading').boundingBox();
    assert(heading.y>=0 && heading.y+heading.height<=844);
    await page.screenshot({path:'guacvm-evidence/web-form-mobile.png',fullPage:true});
    await page.getByRole('button',{name:'Annuller',exact:true}).click();
    await page.goto('http://127.0.0.1:5055/');
    for (const protocol of ['http','https']) {
      const external=ports[protocol];
      const card=page.locator('.system-card').filter({has:page.getByRole('heading',{name:'Web '+protocol,exact:true})});
      await card.locator('.card-button').click();
      assert.equal(await page.getByRole('link',{name:'Åbn '+protocol}).getAttribute('href'),`${protocol}://127.0.0.1:${external}`);
      await page.evaluate(()=>document.getElementById('connectionDialog').close());
    }
    await page.goto('http://127.0.0.1:5055/pages/documentation.html#connections');
    await page.getByRole('heading',{name:'Tilføj og administrer forbindelser',exact:true}).waitFor();
    await page.getByRole('heading',{name:'Tilføj via Settings',exact:true}).waitFor();
    await page.getByRole('heading',{name:'CLI: opret HTTP/HTTPS med automatisk NAT',exact:true}).waitFor();
    await page.setViewportSize({width:1280,height:1000});
    await page.screenshot({path:'guacvm-evidence/connections-guide-desktop.png',fullPage:true});
    await page.setViewportSize({width:390,height:844});
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    await page.screenshot({path:'guacvm-evidence/connections-guide-mobile.png',fullPage:true});
    await page.getByRole('button',{name:'Frontend',exact:true}).click();
    await page.getByRole('link',{name:'CLI/API guide',exact:true}).click();
    await page.getByRole('heading',{name:'Tilføj og administrer forbindelser',exact:true}).waitFor();
    await page.getByRole('link',{name:'Settings → VM Connections',exact:true}).click();
    await page.getByRole('button',{name:'Tilføj forbindelse',exact:true}).waitFor();
    assert.deepEqual(errors,[]);
    console.log('Browser: Guacamole CRUD, HTTP/HTTPS automatic external ports, user-specified destination ports, assigned port display, generated URLs, Settings/CLI documentation navigation and mobile layout passed.');
  } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
