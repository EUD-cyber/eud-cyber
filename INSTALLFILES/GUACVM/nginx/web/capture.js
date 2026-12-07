(() => {
  const el=id=>document.getElementById(id);
  let catalog=null,busy=false,poll=null,viewerBusy=false;
  const directions={both:'Begge retninger',rx:'Indgående (RX)',tx:'Udgående (TX)'};
  function error(message=''){el('captureError').textContent=message;el('captureError').hidden=!message;}
  async function api(path,body){
    const response=await fetch('/api/capture'+path,body===undefined?{cache:'no-store'}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
    const data=await response.json();
    if(!response.ok)throw new Error(data.error||'Capture-helperen svarede ikke.');
    return data;
  }
  function selected(){
    if(!catalog)return;
    const port=catalog.ports.find(p=>p.port===el('sourcePort').value);
    if(!port)return;
    el('portConnection').textContent=catalog.connectionsStale?'VM-tilkoblinger afventer opdatering fra Proxmox.':
      port.connections?.length?'Tilkoblet: '+port.connections.map(p=>p.name+' ('+p.nic+')').join(', '):'Ingen VM tilkoblet';
    el('startCapture').disabled=busy||!port.mappingValid;
    if(!port.mappingValid)el('portConnection').textContent+=' · NIC-mapping skal kontrolleres før start.';
  }
  function session(data){
    const names={configured:'Regler aktive',stopped:'Stoppet',degraded:'Kræver kontrol'};
    el('captureState').textContent=names[data.state]||'Ukendt status';
    el('captureState').dataset.state=data.state;
    el('activePort').textContent=data.desired?.port||'—';
    el('activeDirection').textContent=directions[data.desired?.direction]||'—';
    const packets=Object.values(data.counters||{}).reduce((n,s)=>n+Number(s.basic?.packets??s.packets??0),0);
    el('captureCounters').textContent=data.rulesInstalled?'Filtertæller: '+packets+' pakker. Pakkelevering ses i Wireshark.':'Der sendes ingen kopier fra vores spejlingsregler.';
    error(data.error||'');
  }
  async function ports(){
    const previous=el('sourcePort').value;
    catalog=await api('/ports');
    el('switchIdentity').textContent=(catalog.switch?.name||'SONiC')+(catalog.switch?.address?' · '+catalog.switch.address:'');
    el('sourcePort').replaceChildren();
    for(const port of catalog.ports){
      const option=document.createElement('option');option.value=port.port;
      const vlans=port.vlans.map(v=>v.vlan.replace(/^Vlan/,'')).join(', ')||'intet VLAN';
      option.textContent=port.port+' — '+(port.description||'Uden beskrivelse')+' — VLAN '+vlans;
      el('sourcePort').append(option);
    }
    if(catalog.ports.some(p=>p.port===previous))el('sourcePort').value=previous;
    selected();session(catalog.session);
  }
  async function action(path,body){
    if(busy)return;busy=true;error();
    for(const id of ['startCapture','stopCapture','refreshPorts'])el(id).disabled=true;
    try{session(await api(path,body));}
    catch(e){error(e.message);el('captureState').textContent='Status skal opdateres';}
    finally{busy=false;el('stopCapture').disabled=false;el('refreshPorts').disabled=false;selected();}
  }
  async function status(){
    if(!busy){try{session(await api('/status'));}catch(e){error(e.message);el('captureState').textContent='Forbindelse mistet';}}
    poll=setTimeout(status,5000);
  }
  el('sourcePort').addEventListener('change',selected);
  el('captureForm').addEventListener('submit',e=>{e.preventDefault();action('/start',{port:el('sourcePort').value,direction:el('direction').value});});
  el('stopCapture').addEventListener('click',()=>action('/stop',{}));
  el('refreshPorts').addEventListener('click',async()=>{error();try{await ports();if(!poll)poll=setTimeout(status,5000);}catch(e){error(e.message);}});
  el('openEmbedded').addEventListener('click',()=>{el('wiresharkFrame').src='/wireshark/';el('wiresharkFrame').hidden=false;el('openEmbedded').hidden=true;el('viewerHint').hidden=true;});
  el('restartWireshark').addEventListener('click',async()=>{
    if(viewerBusy||!confirm('Genstart Wireshark for labbets brugere? Ikke-gemte optagelser mistes. Gemte filer og switchens spejling bevares.'))return;
    viewerBusy=true;el('restartWireshark').disabled=true;
    el('viewerStatus').textContent='Genstarter Wireshark og tilslutter mirror0…';
    try{
      await api('/restart-viewer',{});
      let ready=false;
      for(let attempt=0;attempt<30;attempt++){
        try{const response=await fetch('/wireshark/',{cache:'no-store',signal:AbortSignal.timeout(2000)});if(response.ok){ready=true;break;}}catch(e){}
        await new Promise(resolve=>setTimeout(resolve,1000));
      }
      if(!ready)throw new Error('Wireshark er genstartet, men visningen er ikke klar. Prøv Vis Wireshark her om lidt.');
      el('wiresharkFrame').src='/wireshark/?restart='+Date.now();el('wiresharkFrame').hidden=false;
      el('openEmbedded').hidden=false;el('viewerHint').hidden=true;
      el('viewerStatus').textContent='Wireshark er genstartet. Vælg mirror0 for at starte en ny optagelse.';
    }catch(e){el('viewerStatus').textContent=e.message;el('openEmbedded').hidden=false;}
    finally{viewerBusy=false;el('restartWireshark').disabled=false;}
  });
  addEventListener('pagehide',()=>clearTimeout(poll));
  (async()=>{
    try{
      const feature=await api('');
      if(!feature.enabled){el('switchIdentity').textContent='Packet Capture er ikke installeret i dette lab.';return;}
      el('captureControls').hidden=false;el('wiresharkPanel').hidden=false;
      await ports();poll=setTimeout(status,5000);
    }catch(e){error(e.message);el('switchIdentity').textContent='Capture er ikke klar. Prøv Opdater porte.';}
  })();
})();
