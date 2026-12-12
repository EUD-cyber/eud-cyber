/* Git content is data: sanitize Markdown, never execute embedded HTML/scripts. */
(() => {
  'use strict';
  const $=id=>document.getElementById(id);
  const HOME='EXERCISES/README.md', REPO='https://github.com/EUD-cyber/eud-cyber/blob/';
  let catalogue=null, selected='', anchor='', pending=0, syncing=false, needsPage=true;
  const slug=text=>text.toLowerCase().replace(/[^\p{L}\p{N}\s_-]/gu,'').trim().replace(/\s/g,'-');
  function chosen() { return new URLSearchParams(location.hash.slice(1)).get('page')||HOME; }
  // A stage and subject form one pair: independent arrays would create false matches.
  const tags=page=>Array.isArray(page.curriculum)?page.curriculum:[];
  const tagText=page=>tags(page).map(tag=>`${tag.stage} · ${tag.subject}`);
  const goalText=page=>tags(page).flatMap(tag=>(tag.goals||[]).map(goal=>`${tag.stage} ${tag.subject} ${goal.number} ${goal.text}`));
  function learning(meta) {
    const box=$('exerciseLearning');box.replaceChildren();box.hidden=true;
    if(!meta)return;
    const plan=meta.progression||{}, mapped=tags(meta).filter(tag=>tag.goals?.length);
    if(!mapped.length&&!plan.knowledge?.length)return;
    box.hidden=false;
    if(meta.placement==='extra') {
      const extra=document.createElement('p');extra.textContent='Extra exercise · '+(meta.placement_reason||'No direct curriculum alignment is claimed.');box.append(extra);
    }
    const heading=document.createElement('h2');heading.textContent='Before you start';box.append(heading);
    if(/^https:\/\/(?:[A-Za-z0-9-]+\.)?notion\.(?:site|so)\//.test(meta.notion_url||'')) {
      const danish=document.createElement('a');danish.href=meta.notion_url;danish.textContent='Read this exercise in Danish ↗';danish.target='_blank';danish.rel='noopener noreferrer';box.append(danish);
    }
    const paragraph=document.createElement('p');paragraph.textContent='Required exercises are prerequisites for this learning path. Completion is checked with your instructor; this portal does not record student progress.';box.append(paragraph);
    function section(label,items,links=false) {
      const title=document.createElement('h3');title.textContent=label;box.append(title);
      const list=document.createElement('ul');
      if(!items?.length) {const item=document.createElement('li');item.textContent=links?'None.':'See the preparation section below.';list.append(item);}
      for(const value of items||[]) {
        const item=document.createElement('li');
        if(links) {
          const target=catalogue.pages.find(page=>page.path===value);if(!target)continue;
          const link=document.createElement('a');link.href='#'+new URLSearchParams({page:value});link.textContent=target.title;item.append(link);
        } else item.textContent=value;
        list.append(item);
      }
      box.append(list);
    }
    section('Required knowledge',plan.knowledge);
    section('Complete first',plan.required,true);
    section('Recommended preparation',plan.recommended,true);
    section('Continue with',plan.next,true);
    if(mapped.length) {
      const details=document.createElement('details'),summary=document.createElement('summary');summary.textContent='Curriculum objectives · '+mapped.length+' course/subject links';details.append(summary);
      const note=document.createElement('p');note.textContent='These are proposed partial alignments to the written tasks, not certification of an entire objective. Source objective wording is retained in Danish.';details.append(note);
      for(const tag of mapped) {
        const title=document.createElement('h3');title.textContent=tag.stage+' · '+tag.subject;details.append(title);
        const evidence=document.createElement('p');evidence.textContent=tag.coverage;details.append(evidence);
        const list=document.createElement('ul');
        for(const goal of tag.goals) {const item=document.createElement('li');item.lang='da';item.textContent=goal.number+'. '+goal.text;list.append(item);}details.append(list);
        const source=document.createElement('a');
        if(/^https:\/\/(?:[A-Za-z0-9-]+\.)?notion\.(?:site|so)\//.test(tag.source||'')) {source.href=tag.source;source.target='_blank';source.rel='noopener noreferrer';source.textContent='View curriculum source ↗';details.append(source);}
      }
      box.append(details);
    }
  }
  function options(id,label,values) {
    const select=$(id),previous=select.value;
    select.replaceChildren(new Option(label,''));
    for(const value of [...new Set(values)].sort((a,b)=>a.localeCompare(b,'en',{numeric:true})))select.append(new Option(value,value));
    if([...select.options].some(option=>option.value===previous))select.value=previous;
  }
  function subjects() {
    if(!catalogue)return;
    const stage=$('exerciseStage').value;
    options('exerciseSubject','All subjects',catalogue.pages.flatMap(page=>tags(page))
      .filter(tag=>!stage||tag.stage===stage).map(tag=>tag.subject));
  }
  async function json(url) {
    const response=await fetch(url,{cache:'no-store'}),data=await response.json();
    if(!response.ok)throw new Error(data.error||'Exercises could not be loaded.');
    return data;
  }
  function list() {
    if(!catalogue)return;
    const search=$('exerciseSearch').value.toLowerCase(),category=$('exerciseCategory').value;
    const stage=$('exerciseStage').value,subject=$('exerciseSubject').value;
    const placement=$('exercisePlacement').value;
    // The overview already contains the library; show sidebar results only on
    // exercise pages or when a search/filter is actively narrowing the list.
    const hideList=chosen()===HOME&&![search,category,stage,subject,placement].some(Boolean);
    $('exerciseList').hidden=hideList;
    $('exerciseCount').hidden=hideList;
    const pages=catalogue.pages.filter(p=>(!placement||p.placement===placement)&&(!category||p.category===category)&&
      ((!stage&&!subject)||tags(p).some(tag=>(!stage||tag.stage===stage)&&(!subject||tag.subject===subject)))&&
      [p.title,p.summary,p.category,p.path,p.difficulty,...p.objectives,...tagText(p),...goalText(p)].join(' ').toLowerCase().includes(search));
    $('exerciseList').replaceChildren();
    for(const page of pages) {
      const link=document.createElement('a');link.className='exercise-link';
      link.href='#'+new URLSearchParams({page:page.path});link.dataset.path=page.path;
      link.setAttribute('aria-current',page.path===selected?'page':'false');
      link.append(document.createTextNode(page.title));
      const detail=document.createElement('small');detail.textContent=page.summary||page.category;link.append(detail);
      if(tags(page).length) {
        const courses=document.createElement('small');courses.textContent=tagText(page).join(' / ');link.append(courses);
      }
      $('exerciseList').append(link);
    }
    $('exerciseCount').textContent=`${pages.length} of ${catalogue.pages.length} pages`;
    if(!pages.length) { const empty=document.createElement('p');empty.textContent='No exercises match your search.';$('exerciseList').append(empty); }
  }
  function render(data) {
    needsPage=Boolean(data.stale);
    const clean=DOMPurify.sanitize(marked.parse(data.markdown,{gfm:true}),{
      USE_PROFILES:{html:true},SANITIZE_NAMED_PROPS:true,
      FORBID_TAGS:['form','input','button','textarea','select','style','iframe','video','audio','svg','math'],
      FORBID_ATTR:['style','srcset','target'],ALLOW_DATA_ATTR:false
    });
    const content=$('exerciseContent');content.innerHTML=clean;
    const used=new Map();
    for(const heading of content.querySelectorAll('h1,h2,h3,h4,h5,h6')) {
      const base=slug(heading.textContent),count=used.get(base)||0;used.set(base,count+1);
      heading.id=base+(count?'-'+count:'');
    }
    const base='https://github.com/EUD-cyber/eud-cyber/blob/'+data.revision+'/'+data.path;
    for(const link of content.querySelectorAll('a')) {
      const raw=link.getAttribute('href');
      if(!raw)continue;
      // Only links may leave the portal; untrusted protocols have no action.
      let url;try {url=new URL(raw,base);} catch (_) {link.removeAttribute('href');continue;}
      if(!['http:','https:','mailto:'].includes(url.protocol)) {link.removeAttribute('href');continue;}
      const prefix='/EUD-cyber/eud-cyber/blob/'+data.revision+'/';
      const local=url.origin==='https://github.com'&&url.pathname.startsWith(prefix);
      let path='';try {path=local?decodeURIComponent(url.pathname.slice(prefix.length)):'';}catch (_) {link.removeAttribute('href');continue;}
      if(path.endsWith('/'))path+='README.md';
      if(catalogue.pages.some(p=>p.path===path)) {
        link.href='#'+new URLSearchParams({page:path,...(url.hash?{section:decodeURIComponent(url.hash.slice(1))}:{})});
      } else {link.href=url.href;link.target='_blank';link.rel='noopener noreferrer';}
    }
    for(const image of content.querySelectorAll('img')) {
      const raw=image.getAttribute('src')||'';
      // Relative repository images only; external image tracking stays disabled.
      if(/^(?:[a-z]+:|\/\/)/i.test(raw)) { image.replaceWith(document.createTextNode(image.alt||'[image]'));continue; }
      let url;try {url=new URL(raw,base);}catch (_) {image.remove();continue;}
      image.src='https://raw.githubusercontent.com'+url.pathname.replace('/blob/','/');
      image.loading='lazy';
    }
    $('exerciseSource').href=data.source;
    $('exercisePageStatus').textContent=data.stale?'Cached copy ('+data.revision.slice(0,7)+'): Git could not provide the latest version of this page.':'';
    content.setAttribute('aria-busy','false');
    if(anchor)content.querySelector('#'+CSS.escape(anchor))?.scrollIntoView();
  }
  async function show() {
    if(!catalogue)return;
    const path=chosen(),token=++pending;selected=path;
    anchor=new URLSearchParams(location.hash.slice(1)).get('section')||'';list();
    $('exerciseError').hidden=true;$('exerciseContent').setAttribute('aria-busy','true');
    if(!catalogue.pages.some(p=>p.path===path)) {
      needsPage=false;
      learning(null);
      $('exerciseMeta').textContent='';$('exercisePageStatus').textContent='';$('exerciseSource').href=catalogue.source||REPO+catalogue.revision+'/'+HOME;
      $('exerciseContent').textContent='This page is no longer available on Git. Choose an exercise from the menu.';
      $('exerciseContent').setAttribute('aria-busy','false');return;
    }
    const meta=catalogue.pages.find(p=>p.path===path);
    learning(meta);
    $('exerciseSource').href=REPO+catalogue.revision+'/'+path;
    $('exerciseMeta').textContent=[meta.category,meta.difficulty,...meta.objectives,...tagText(meta)].filter(Boolean).join(' · ');
    try {const data=await json('/api/exercises/page?'+new URLSearchParams({path}));if(token===pending)render(data);}
    catch(error) {if(token!==pending)return;needsPage=true;$('exerciseContent').textContent='The page could not be loaded.';$('exerciseContent').setAttribute('aria-busy','false');$('exerciseError').textContent=error.message;$('exerciseError').hidden=false;}
  }
  async function sync(force=false) {
    if(syncing)return;syncing=true;$('exerciseRefresh').disabled=true;
    try {
      const next=await json('/api/exercises'+(force?'?refresh=1':''));
      const changed=!catalogue||next.revision!==catalogue.revision||next.stale!==catalogue.stale;catalogue=next;
      options('exerciseCategory','All categories',next.pages.map(p=>p.category));
      options('exerciseStage','All main courses',next.pages.flatMap(p=>tags(p).map(tag=>tag.stage)));
      subjects();
      $('exerciseSync').textContent=(next.stale?'Cached overview · Git is unavailable. Last checked ':'Updated from Git ')+new Date(next.checkedAt*1000).toLocaleString('en-GB')+' · '+next.revision.slice(0,7);
      list();if(changed||force||needsPage)await show();
    } catch(error) {needsPage=true;$('exerciseSync').textContent='Could not contact Git.';$('exerciseError').textContent=error.message;$('exerciseError').hidden=false;}
    finally {syncing=false;$('exerciseRefresh').disabled=false;}
  }
  $('exerciseSearch').addEventListener('input',list);$('exerciseCategory').addEventListener('change',list);
  $('exercisePlacement').addEventListener('change',list);
  $('exerciseStage').addEventListener('change',()=>{subjects();list();});
  $('exerciseSubject').addEventListener('change',list);
  $('exerciseRefresh').addEventListener('click',()=>sync(true));
  window.addEventListener('hashchange',show);
  sync();setInterval(()=>{if(!document.hidden)sync();},60000);
  document.addEventListener('visibilitychange',()=>{if(!document.hidden)sync();});
})();
