(() => {
  const el=id=>document.getElementById(id);
  let uploading=false,activeFile=null;
  const bytes=n=>(n/1048576).toFixed(n<1048576?2:1)+' MiB';
  function error(message=''){el('filesError').textContent=message;el('filesError').hidden=!message;}
  async function responseData(response){
    let data;try{data=await response.json();}catch(_){throw new Error('Filserveren svarede ikke som forventet. Prøv igen.');}
    if(!response.ok)throw new Error(data.error||'Filhandlingen mislykkedes.');return data;
  }
  function button(text,action){const b=document.createElement('button');b.type='button';b.textContent=text;b.addEventListener('click',action);return b;}
  async function list(){
    const data=await responseData(await fetch('/api/capture/files',{cache:'no-store'}));
    el('fileUsage').textContent=bytes(data.usedBytes)+' i biblioteket · Uploadgrænser: '+bytes(data.maxFileBytes)+' pr. fil, '+bytes(data.maxTotalBytes)+' samlet og '+data.maxFiles+' filer';
    el('fileList').replaceChildren();
    if(!data.files.length){el('fileList').textContent='Ingen uploadede captures endnu.';return;}
    for(const file of data.files){
      const row=document.createElement('article');row.className='capture-file';
      const info=document.createElement('div'),name=document.createElement('strong'),meta=document.createElement('p');
      name.textContent=file.name;meta.className='capture-muted';
      meta.textContent=bytes(file.size)+' · '+(file.source==='wireshark'?'Gemt i Wireshark':'Uploadet')+' · '+file.format.toUpperCase()+' · '+new Date(file.uploadedAt).toLocaleString('da-DK');
      if(!file.available)meta.textContent+=' · Fil mangler på disken';
      info.append(name,meta);const actions=document.createElement('div');actions.className='capture-actions';
      const open=button('Åbn i Wireshark',()=>{
        activeFile=file.id;el('captureFilePath').value=file.path;el('openFileHelp').hidden=false;
        if(!el('openEmbedded').hidden)el('openEmbedded').click();
        el('openFileHelp').scrollIntoView({behavior:'smooth',block:'center'});
      });open.disabled=!file.available;
      const download=document.createElement('a');download.textContent='Download';download.className='capture-link';
      download.href='/api/capture/files/'+file.id;download.setAttribute('download','');
      const remove=button('Slet',async()=>{
        if(!confirm('Slet capture-filen “'+file.name+'”?'))return;
        remove.disabled=true;error();
        try{
          await responseData(await fetch('/api/capture/files/'+file.id,{method:'DELETE',headers:{'Content-Type':'application/json'},body:'{}'}));
          if(activeFile===file.id){el('openFileHelp').hidden=true;activeFile=null;}
          el('filesMessage').textContent='Filen er slettet fra lageret. En allerede åbnet Wireshark-visning kan stadig vise pakkerne.';await list();
        }catch(e){error(e.message);remove.disabled=false;}
      });
      actions.append(open,download,remove);row.append(info,actions);el('fileList').append(row);
    }
  }
  el('copyFilePath').addEventListener('click',async()=>{
    try{await navigator.clipboard.writeText(el('captureFilePath').value);el('filesMessage').textContent='Stien er kopieret. Brug File → Open i Wireshark.';}
    catch(_){el('captureFilePath').focus();el('captureFilePath').select();el('filesMessage').textContent='Kopiér den markerede sti med Ctrl+C.';}
  });
  el('refreshFiles').addEventListener('click',async()=>{error();try{await list();}catch(e){error(e.message);}});
  el('uploadCapture').addEventListener('submit',async e=>{
    e.preventDefault();if(uploading)return;
    const file=el('captureFile').files[0];if(!file)return;
    error();if(file.size>100*1048576){error('Filen må højst være 100 MiB.');return;}
    if(!/\.pcap(?:ng)?$/i.test(file.name)){error('Vælg en .pcap- eller .pcapng-fil.');return;}
    uploading=true;el('uploadFile').disabled=true;el('captureFile').disabled=true;
    el('uploadProgress').hidden=false;el('uploadProgress').value=0;el('filesMessage').textContent='Uploader…';
    const xhr=new XMLHttpRequest();xhr.open('POST','/api/capture/files?name='+encodeURIComponent(file.name));
    xhr.setRequestHeader('Content-Type','application/octet-stream');xhr.timeout=300000;
    xhr.upload.onprogress=e=>{if(e.lengthComputable)el('uploadProgress').value=100*e.loaded/e.total;};
    try{
      const result=await new Promise((resolve,reject)=>{
        xhr.onload=()=>{let data;try{data=JSON.parse(xhr.responseText);}catch(_){reject(new Error('Upload blev afvist af filserveren.'));return;}
          if(xhr.status>=200&&xhr.status<300)resolve(data);else reject(new Error(data.error||'Upload mislykkedes.'));};
        xhr.onerror=()=>reject(new Error('Forbindelsen blev afbrudt. Opdater fillisten før du prøver igen.'));
        xhr.ontimeout=()=>reject(new Error('Upload tog for lang tid. Opdater fillisten før du prøver igen.'));xhr.send(file);
      });
      el('filesMessage').textContent='Uploadet: '+result.name;el('captureFile').value='';await list();
    }catch(e){error(e.message);el('filesMessage').textContent='';}
    finally{uploading=false;el('uploadFile').disabled=false;el('captureFile').disabled=false;el('uploadProgress').hidden=true;}
  });
  (async()=>{
    try{
      const feature=await responseData(await fetch('/api/capture',{cache:'no-store'}));if(!feature.enabled)return;
      el('captureFiles').hidden=false;await list();
    }catch(e){error(e.message);}
  })();
})();
