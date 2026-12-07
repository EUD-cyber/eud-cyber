/* Test the actual capture page with deterministic HTTP fixtures, no lab writes. */
const http=require('node:http'),fs=require('node:fs'),path=require('node:path');
const assert=require('node:assert/strict');
const {chromium}=require('playwright');
const root=path.resolve(__dirname,'../../GUACVM/nginx/web');
const evidence=path.resolve('guacvm-evidence');fs.mkdirSync(evidence,{recursive:true});
let enabled=true,failPorts=false,failRestart=false,desired=null,requests=[];
let captures=[{id:'w'+'b'.repeat(64),name:'earlier.pcapng',size:28,source:'wireshark',format:'pcapng',available:true,path:'/captures/saved/earlier.pcapng',uploadedAt:'2026-12-06T10:00:00Z'}];
const session=()=>({state:desired?'configured':'stopped',desired,rulesInstalled:!!desired,counters:desired?{ingress:{basic:{packets:42}}}:{},packetDeliveryVerified:false});
const server=http.createServer(async(req,res)=>{
  if(req.url.startsWith('/api/capture')){
    res.setHeader('Content-Type','application/json');
    if(req.url.startsWith('/api/capture/files')){
      const url=new URL(req.url,'http://localhost');
      if(req.method==='POST'){
        const chunks=[];for await(const chunk of req)chunks.push(chunk);
        const file={id:'a'.repeat(32),name:url.searchParams.get('name'),size:Buffer.concat(chunks).length,source:'upload',format:'pcap',available:true,path:'/captures/'+ 'a'.repeat(32)+'.pcap',uploadedAt:new Date().toISOString()};
        captures.push(file);res.statusCode=201;res.end(JSON.stringify(file));return;
      }
      if(req.method==='DELETE'){captures=captures.filter(f=>f.id!==url.pathname.split('/').at(-1));res.end('{"deleted":true}');return;}
      res.end(JSON.stringify({files:captures,usedBytes:captures.reduce((n,f)=>n+f.size,0),maxTotalBytes:1073741824,maxFileBytes:104857600,maxFiles:100}));return;
    }
    let text='';for await(const chunk of req)text+=chunk;
    const body=text?JSON.parse(text):{};
    if(req.url==='/api/capture'){res.end(JSON.stringify({enabled}));return;}
    if(req.url==='/api/capture/restart-viewer'){
      requests.push({url:req.url,body});
      if(failRestart){res.statusCode=503;res.end('{"error":"Wireshark restart unavailable"}');return;}
      res.end('{"restarted":true,"interface":"mirror0"}');return;
    }
    if(req.url.endsWith('/ports')){
      if(failPorts){res.statusCode=503;res.end('{"error":"Switch offline"}');return;}
      res.end(JSON.stringify({switch:{name:'SW-LAN1',address:'172.20.0.201'},connectionsStale:false,
        ports:Array.from({length:20},(_,i)=>({port:'Ethernet'+i*4,description:i===1?'Kali01':i===2?'<img src=x onerror=alert(1)>':'',mappingValid:true,vlans:[{vlan:i<7?'Vlan100':'Vlan200'}],connections:i===1?[{name:'lab1-KALI01',nic:'net0'}]:[]})),session:session()}));return;
    }
    if(req.method==='POST'){
      requests.push({url:req.url,body});
      desired=req.url.endsWith('/start')?body:null;
    }
    res.end(JSON.stringify(session()));return;
  }
  if(req.url.startsWith('/wireshark/')){res.setHeader('Content-Type','text/html');res.end('<h1>Wireshark fixture — mirror0</h1>');return;}
  const file=path.join(root,req.url==='/'?'index.html':req.url.split('?')[0]);
  if(!file.startsWith(root)||!fs.existsSync(file)){res.statusCode=404;res.end();return;}
  res.setHeader('Content-Type',file.endsWith('.js')?'text/javascript':file.endsWith('.css')?'text/css':'text/html');res.end(fs.readFileSync(file));
});
(async()=>{
  await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
  const browser=await chromium.launch({headless:true});
  try{
    const page=await browser.newPage({viewport:{width:1440,height:1100}});
    const errors=[];page.on('pageerror',e=>errors.push(e.message));
    const base='http://127.0.0.1:'+server.address().port;
    await page.goto(base+'/pages/capture.html');
    await page.waitForFunction(()=>document.querySelectorAll('#sourcePort option').length===20);
    assert.equal(await page.locator('.tabs a[href="/pages/capture.html"]').count(),1);
    assert.equal(await page.locator('#sourcePort option[value="Ethernet80"]').count(),0);
    await page.locator('#captureFiles').waitFor({state:'visible'});
    assert.match(await page.locator('#fileList').innerText(),/earlier.pcapng/);
    assert.match(await page.locator('#fileList').innerText(),/Gemt i Wireshark/);
    const body=Buffer.alloc(24);body.writeUInt32LE(0xa1b2c3d4);body.writeUInt16LE(2,4);body.writeUInt16LE(4,6);body.writeUInt32LE(65535,16);body.writeUInt32LE(1,20);
    await page.setInputFiles('#captureFile',{name:'ping-test.pcap',mimeType:'application/octet-stream',buffer:body});
    await page.click('#uploadFile');await page.waitForFunction(()=>document.querySelector('#fileList').textContent.includes('ping-test.pcap'));
    await page.locator('.capture-file').filter({hasText:'ping-test.pcap'}).getByRole('button',{name:'Åbn i Wireshark'}).click();
    assert.equal(await page.locator('#captureFilePath').inputValue(),'/captures/'+ 'a'.repeat(32)+'.pcap');
    await page.locator('#wiresharkFrame').waitFor({state:'visible'});
    page.once('dialog',dialog=>dialog.accept());
    await page.locator('.capture-file').filter({hasText:'ping-test.pcap'}).getByRole('button',{name:'Slet',exact:true}).click();
    await page.waitForFunction(()=>!document.querySelector('#fileList').textContent.includes('ping-test.pcap'));
    await page.selectOption('#sourcePort','Ethernet4');
    assert.match(await page.locator('#portConnection').innerText(),/lab1-KALI01/);
    await page.selectOption('#sourcePort','Ethernet76');
    assert.match(await page.locator('#portConnection').innerText(),/Ingen VM/);
    await page.selectOption('#direction','rx');await page.click('#startCapture');
    await page.waitForFunction(()=>document.querySelector('#activePort').textContent==='Ethernet76');
    assert.deepEqual(requests.at(-1),{url:'/api/capture/start',body:{port:'Ethernet76',direction:'rx'}});
    await page.selectOption('#sourcePort','Ethernet4');await page.selectOption('#direction','both');await page.click('#startCapture');
    await page.waitForFunction(()=>document.querySelector('#activePort').textContent==='Ethernet4');
    await page.locator('#wiresharkFrame').waitFor({state:'visible'});
    const beforeRestart=requests.length;
    page.once('dialog',dialog=>dialog.dismiss());await page.click('#restartWireshark');
    assert.equal(requests.length,beforeRestart);
    page.once('dialog',dialog=>dialog.accept());await page.click('#restartWireshark');
    await page.waitForFunction(()=>document.querySelector('#viewerStatus').textContent.includes('Vælg mirror0'));
    assert.deepEqual(requests.at(-1),{url:'/api/capture/restart-viewer',body:{}});
    assert.equal(desired.port,'Ethernet4');
    assert.match(await page.locator('#wiresharkFrame').getAttribute('src'),/restart=/);
    failRestart=true;page.once('dialog',dialog=>dialog.accept());await page.click('#restartWireshark');
    await page.waitForFunction(()=>document.querySelector('#viewerStatus').textContent.includes('restart unavailable'));
    assert.equal(await page.locator('#restartWireshark').isEnabled(),true);failRestart=false;
    await page.screenshot({path:path.join(evidence,'packet-capture-desktop.png'),fullPage:true});
    await page.click('#stopCapture');await page.waitForFunction(()=>document.querySelector('#captureState').textContent==='Stoppet');
    await page.selectOption('#sourcePort','Ethernet8');
    assert.equal(await page.locator('#sourcePort img').count(),0);
    failPorts=true;await page.click('#refreshPorts');await page.locator('#captureError').waitFor({state:'visible'});
    assert.match(await page.locator('#captureError').innerText(),/Switch offline/);
    failPorts=false;await page.click('#refreshPorts');await page.locator('#captureError').waitFor({state:'hidden'});
    await page.setViewportSize({width:390,height:844});
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'Mobile horizontal overflow');
    await page.screenshot({path:path.join(evidence,'packet-capture-mobile.png'),fullPage:true});
    enabled=false;await page.reload();
    await page.waitForFunction(()=>document.querySelector('#switchIdentity').textContent.includes('ikke installeret'));
    assert.equal(await page.locator('.tabs a[href="/pages/capture.html"]').count(),0);
    assert.equal(await page.locator('#captureControls').isVisible(),false);
    assert.equal(await page.locator('#wiresharkPanel').isVisible(),false);
    assert.equal(await page.locator('#captureFiles').isVisible(),false);
    assert.equal(await page.locator('#wiresharkFrame').getAttribute('src'),null);
    assert.deepEqual(errors,[]);
    console.log('Capture browser: 20 ports, VM labels, empty ports, RX/both, start/switch/stop, iframe, error recovery, mobile and disabled profile passed.');
  }finally{await browser.close();server.close();}
})().catch(error=>{console.error(error);server.close();process.exitCode=1;});
