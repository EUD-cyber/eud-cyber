(() => {
  'use strict';const $=id=>document.getElementById(id);let samples={},previous={},busy=false;
  function record(text) {const li=document.createElement('li');li.textContent=new Date().toLocaleTimeString()+' · '+text;if($('events').dataset.ready!=='yes'){$('events').replaceChildren();$('events').dataset.ready='yes';}$('events').prepend(li);while($('events').children.length>30)$('events').lastChild.remove();}
  function show() {
    const model=$('model').value,s=samples[model]||{status:'connecting',data:null},d=s.data;
    const connected=['running','stopped'].includes(s.status),cooling=model==='cooling';
    document.body.className=s.status+(connected&&d?.actuator>0?' pumping':'')+(connected&&d?.alarm?' alarm':'');
    $('status').textContent=s.status.toUpperCase();$('target').textContent=s.target?s.target.host+':'+s.target.port+' · Modbus unit 1':'';
    const age=s.lastRead==null?s.ageSeconds:Math.max(0,Math.round(Date.now()/1000-s.lastRead));
    $('age').textContent=age==null?'No sample yet':'Last read '+age+' seconds ago';
    $('notice').textContent=connected?(s.status==='stopped'?'Process disabled: actuator is stopped; physical simulation/disturbance may continue.':'Live observations. Changes are not automatically classified as an attack.'):
      s.status==='stale'?'STALE: the simulation tick or observer samples are not advancing. Values below are last observations.':
      s.status==='offline'?'OFFLINE: communication lost. The actual process state is unknown; values below are last observations.':'Connecting to the configured process…';
    $('processTitle').textContent=cooling?'Cooling loop':'Water tank';
    const format=v=>(v/10).toFixed(1)+(cooling?' °C':' %');
    $('value').textContent=d?format(d.value):'—';$('setpoint').textContent=d?format(d.target):'—';
    $('actuator').textContent=d?d.actuator+' %':'—';$('mode').textContent=d?(d.automatic?'Automatic':'Manual'):'—';
    $('alarm').textContent=d?(d.alarm?'Active':'Clear'):'—';$('tick').textContent=d?d.tick:'—';
    $('diagramValue').textContent=d?format(d.value):'—';$('diagramUnit').textContent=cooling?'temperature':'tank level';
    const max=cooling?800:1000,fill=d?Math.min(1,Math.max(0,d.value/max)):0,target=d?d.target/max:0;
    $('water').setAttribute('y',305-245*fill);$('water').setAttribute('height',245*fill);
    $('targetLine').setAttribute('y1',305-245*target);$('targetLine').setAttribute('y2',305-245*target);
    $('diagramNote').textContent=cooling?'Fluid height represents temperature (0–80 °C). The rotating actuator represents cooling output.':'Fluid height represents level (0–100%). Animation follows observed pump output.';
  }
  async function poll() {
    if(busy)return;busy=true;
    try {const response=await fetch('/api/state',{cache:'no-store',signal:AbortSignal.timeout(6000)});if(!response.ok)throw new Error('Observer unavailable');const next=await response.json();
      for(const [model,s] of Object.entries(next)){const old=previous[model];if(!old||old.status!==s.status)record(model+': '+s.status);
        if(old?.data&&s.data)for(const key of ['target','enabled','automatic','disturbance','alarm'])if(old.data[key]!==s.data[key])record(model+': '+key+' '+old.data[key]+' → '+s.data[key]);}
      samples=next;previous=next;show();
    }catch(_){for(const key of ['water-tank','cooling'])samples[key]={...samples[key],status:'offline'};show();$('notice').textContent='OBSERVER UNAVAILABLE: the browser cannot reach the HMI service. Process state is unknown.';}
    finally{busy=false;}
  }
  $('model').addEventListener('change',show);poll();setInterval(poll,1000);
})();
