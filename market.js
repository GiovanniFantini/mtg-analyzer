'use strict';
(() => {
 const $=id=>document.getElementById(id);
 const money=new Intl.NumberFormat('it-IT',{style:'currency',currency:'EUR'});
 const euro=n=>n==null?'–':money.format(n);
 const pct=n=>n==null?'–':n.toLocaleString('it-IT',{style:'percent',signDisplay:'exceptZero',maximumFractionDigits:1});
 const date=s=>s.split('-').reverse().join('/');
 const valid=n=>typeof n==='number' && Number.isFinite(n) && n>=0;
 const fields=['avg1','avg7','avg30','avg1-foil','avg7-foil','avg30-foil'];
 const filters={finish:['any','foil'],language:'any',condition:'any',sellerCountry:'any',shippingIncluded:false};
 function compatible(data,day){
  return data?.date===day&&data.currency==='EUR'&&JSON.stringify(data.fields)===JSON.stringify(fields)&&
   data.filters&&Object.keys(data.filters).length===Object.keys(filters).length&&
   Object.keys(filters).every(k=>JSON.stringify(data.filters[k])===JSON.stringify(filters[k]))&&
   data.prices&&Object.values(data.prices).every(v=>Array.isArray(v)&&v.length===fields.length&&v.every(n=>n===null||valid(n)))&&
   Object.values(data.prices).some(v=>v.some(valid));
 }
 const mean=a=>a.length?a.reduce((s,n)=>s+n,0)/a.length:null;
 function median(a){
  const sorted=[...a].sort((a,b)=>a-b),mid=Math.floor(a.length/2);
  return a.length?(sorted[mid]+sorted[Math.floor((a.length-1)/2)])/2:null;
 }
 function el(tag,text,cls){
  const node=document.createElement(tag);
  if(text!=null)node.textContent=text;
  if(cls)node.className=cls;
  return node;
 }
 const opt=(id,name,val)=>$(id).add(new Option(name,val));
 const get=async path=>{
  const response=await fetch('market/'+path+'.json',{cache:'no-cache'});
  if(!response.ok)throw Error('Rilevazione non disponibile');
  return response.json();
 };
 let sets,days,db,archive,shown,previous,version=0,localDays=[];
 const cache=new Map();
 function storage(){
  return new Promise((resolve,reject)=>{
   const req=indexedDB.open('mtg-market-cardmarket-v1',1);
   req.onupgradeneeded=()=>req.result.createObjectStore('days',{keyPath:'date'});
   req.onerror=()=>reject(req.error);
   req.onsuccess=()=>resolve(req.result);
  });
 }
 function stored(action,key,expectedKeys){
  return new Promise((resolve,reject)=>{
   const tx=db.transaction('days',action==='add'?'readwrite':'readonly');
   const store=tx.objectStore('days');
   const request=action==='add'?store.getAllKeys():store[action](key);
   if(action==='add')request.onsuccess=()=>{
    // Recheck the read set inside the exclusive IndexedDB transaction.
    if(JSON.stringify(request.result)!==JSON.stringify(expectedKeys)){
     reject(Error('Storico aggiornato in un’altra scheda. Ricarica e riprova.'));
     tx.abort();return;
    }
    store.add(key);
   };
   tx.oncomplete=()=>resolve(request.result);
   tx.onabort=()=>reject(tx.error);
  });
 }
 async function load(day){
  if(!day)return null;
  if(!cache.has(day)){
   const data=archive.includes(day)?await get(day):await stored('get',day);
   if(!compatible(data,day))throw Error('Serie incompatibile o senza quotazioni.');
   if(cache.size>=8)cache.delete(cache.keys().next().value);
   cache.set(day,data);
  }
  return cache.get(day);
 }
 function orderedDays(keys){return [...new Set([...archive,...keys])].sort().reverse();}
 function dates(){
  days=orderedDays(localDays);
  $('market-day').replaceChildren();
  days.forEach(d=>opt('market-day',date(d)+(archive.includes(d)?'':' · locale'),d));
 }
 async function refresh(focusDate=false){
  const rev=++version,day=$('market-day').value;
  $('failure').textContent='';$('market-view').hidden=true;
  try{
   if(!day)throw Error('Nessuna rilevazione. Importa una guida Cardmarket.');
   const now=await load(day);
   let prior=null;
   try{prior=await load(days[days.indexOf(day)+1]);}
   catch{if(rev===version)$('failure').textContent='Rilevazione precedente non disponibile o incompatibile. Confronto sospeso.';}
   if(rev!==version)return;
   shown=now;previous=prior;
   $('stamp').textContent='Guida del '+date(day)+' · '+(archive.includes(day)?'Dati del sito':'Importazione locale');
   render();$('market-view').hidden=false;
  }catch(e){if(rev===version){$('stamp').textContent='';$('failure').textContent=e.message;}}
  finally{if(rev===version&&focusDate===true)$('market-day').focus();}
 }
 function stats(set){
  const offset=Number($('finish').value),col=offset+Number($('window').value);
  const rows=set.cards.map(([name,image,id,rarity,number])=>{
   const prices=shown.prices[id]||[],value=prices[col]??null,old=previous?.prices[id]?.[col]??null;
   return {name,image,id,rarity,number,value,old,week:prices[offset+1],month:prices[offset+2],
    change:old>0&&valid(value)?value/old-1:null};
  });
  const a=rows.map(r=>r.value).filter(valid);
  const common=rows.filter(r=>valid(r.value)&&valid(r.old)),before=mean(common.map(r=>r.old));
  return {...set,rows,value:mean(a),median:median(a),n:a.length,common:common.length,
   change:before>0?mean(common.map(r=>r.value))/before-1:null};
 }
 function choose(code,focusTitle=true){
  $('market-set').value=code;$('market-query').value='';
  const url=new URL(location.href);
  if(code)url.searchParams.set('set',code);else url.searchParams.delete('set');
  history.replaceState(null,'',url);
  render();
  if(focusTitle){$('market-heading').focus({preventScroll:true});$('market-heading').scrollIntoView({block:'start'});}
 }
 function delta(value){
  return el('span',pct(value),value>0?'gain':value<0?'loss':'');
 }
 let hideTimer;
 const keepPreview=()=>clearTimeout(hideTimer);
 function leavePreview(){
  keepPreview();
  hideTimer=setTimeout(()=>{$('market-hover').hidden=true;},180);
 }
 function preview(card){
  const button=el('button',card.name,'market-link');
  button.type='button';
  const hover=$('market-hover');
  function show(){
   if(!card.image||matchMedia('(max-width:760px)').matches)return;
   keepPreview();
   const box=button.getBoundingClientRect();
   hover.firstElementChild.alt=card.name;
   hover.firstElementChild.src=card.image;
   hover.style.left=Math.min(innerWidth-265,box.right)+'px';
   hover.style.top=Math.max(6,Math.min(innerHeight-360,box.top-128))+'px';
   hover.hidden=false;
  }
  button.onmouseenter=button.onfocus=show;
  button.onmouseleave=leavePreview;
  button.onblur=()=>{if(!hover.matches(':hover'))hover.hidden=true;};
  button.onclick=()=>{
   const dialog=$('market-card'),img=dialog.querySelector('img');
   dialog.setAttribute('aria-label','Anteprima di '+card.name);
   img.alt=card.name;img.src=card.image;hover.hidden=true;dialog.showModal();
  };
  return button;
 }
 let seriesVersion=0;
 async function historyRows(set){
  const seq=++seriesVersion,zone=$('history'),list=$('series');
  zone.hidden=!set||days.length<2;
  if(zone.hidden||!zone.open)return;
  const col=Number($('finish').value)+Number($('window').value);
  const values=[];
  list.textContent='Caricamento…';
  try{
   for(const day of days.slice(0,30)){
    const data=await load(day);
    if(seq!==seriesVersion)return;
    values.push([day,mean(set.cards.map(c=>data.prices[c[2]]?.[col]).filter(valid))]);
   }
   const max=Math.max(0,...values.map(v=>v[1]||0));
   list.replaceChildren();
   for(const [d,n] of values){
    const button=el('button'),bar=el('i');
    bar.style.width=(max&&n?100*n/max:0)+'%';
    button.append(el('span',date(d)),bar,el('span',euro(n)));
    if(d===shown.date)button.setAttribute('aria-current','date');
    button.onclick=()=>{$('market-day').value=d;refresh(true);};
    list.append(button);
   }
  }catch{if(seq===seriesVersion)list.textContent='Storico non disponibile.';}
 }
 function render(){
  if(!shown)return;
  $('market-hover').hidden=true;
  const code=$('market-set').value,all=sets.filter(s=>!code||s.code===code).map(stats);
  const set=code?all[0]:null,rows=set?set.rows:all;
  $('history').ontoggle=()=>historyRows(set);
  historyRows(set);
  $('all-sets').hidden=!set;$('market-heading').textContent=set?set.name:'Confronta le espansioni';
  const figures=$('figures');figures.replaceChildren();
  function metric(label,value){
   const box=el('div');box.append(el('span',label),el('strong',value));figures.append(box);
  }
  if(set){
   metric('Media per carta',euro(set.value));metric('Mediana',euro(set.median));
   metric('Carte quotate',set.n+' / '+set.cards.length);
   metric(previous?'Variazione · '+set.common+' comuni':'Variazione',pct(set.change));
  }else{
   metric('Espansioni quotate',all.filter(s=>s.n).length+' / '+all.length);
   metric('Carte quotate',all.reduce((a,s)=>a+s.n,0).toLocaleString('it-IT'));
   metric('Rilevazioni',days.length);
  }
  $('hint').textContent=(previous?'Variazione rispetto al '+date(previous.date)+' sui prodotti in comune.':$('failure').textContent?'':'Prima rilevazione. La variazione sarà disponibile dalla seconda data.')+
   (set?' Le colonne 7 e 30 giorni si riferiscono alla stessa guida.':' Seleziona un set per vedere le singole carte.');
  $('market-query').placeholder=set?'Nome della carta':'Nome o codice';
  const query=$('market-query').value.toLowerCase().trim(),order=$('market-order').value;
  const filtered=rows.filter(r=>(r.name+' '+(r.code||'')).toLowerCase().includes(query));
  const key=['change','down'].includes(order)?'change':'value';
  filtered.sort((a,b)=>{
   const alpha=a.name.localeCompare(b.name,'it');
   if(order==='name')return alpha;
   if(a[key]==null||b[key]==null)return Number(a[key]==null)-Number(b[key]==null)||alpha;
   return (['asc','down'].includes(order)?1:-1)*(a[key]-b[key])||alpha;
  });
  const table=$('market-table');table.replaceChildren();table.removeAttribute('role');
  if(!filtered.length){table.append(el('p',set&&!rows.length?'Nessuna carta cartacea del set principale nel catalogo.':'Nessun risultato.'));return;}
  const heading=el('div',null,'market-row headings');
  table.setAttribute('role','table');heading.setAttribute('role','row');
  const label=$('window').selectedOptions[0].textContent;
  const extra=Number($('window').value)===1?[['30 giorni','month']]:Number($('window').value)===2?[['7 giorni','week']]:[['7 giorni','week'],['30 giorni','month']];
  const columns=set?['Carta','Media '+label,...extra.map(a=>a[0]),'Variazione']:['Espansione','Media '+label,'Mediana','Quotate','Variazione'];
  table.classList.toggle('four',columns.length===4);
  columns.forEach(t=>{
   const th=el('span',t);th.setAttribute('role','columnheader');heading.append(th);
  });table.append(heading);
  const max=Math.max(0,...filtered.map(r=>r.value||0));
  for(const row of filtered){
   const line=el('div',null,'market-row');
   line.setAttribute('role','row');
   const name=el('div');
   if(set){
    name.append(preview(row),el('small','#'+row.number+(row.id?' · CM '+row.id:' · Prodotto non abbinato')));
   }else{
    const b=el('button',row.name,'market-link');b.onclick=()=>choose(row.code);
    name.append(b,el('small',row.code+(row.n?'':row.cards.length?' · Nessuna quotazione':' · Nessuna stampa cartacea')));
   }
   line.append(name);
   const main=el('strong',euro(row.value));
   if(max&&row.value)main.style.setProperty('--share',(100*row.value/max)+'%');
   line.append(main);
   if(set)extra.forEach(([,k])=>line.append(el('span',euro(row[k]))));
   else line.append(el('span',euro(row.median)),el('span',row.n+' / '+row.cards.length));
   const change=delta(row.change);
   if(previous&&!set)change.append(el('small',row.common+' comuni'));
   line.append(change);
   [...line.children].forEach((item,i)=>{
    item.dataset.label=columns[i];item.setAttribute('role',i?'cell':'rowheader');
   });
   table.append(line);
  }
 }
 async function importGuide(file){
  const status=$('import-status');
  $('import-guide').disabled=true;
  try{
   if(!db)throw Error('Archivio locale non disponibile in questo browser.');
   status.textContent='Verifica della guida…';
   const raw=await file.text(),data=JSON.parse(raw);
   const dateKey=data.createdAt?.slice(0,10);
   if(!/^\d{4}-\d{2}-\d{2}$/.test(dateKey)||!Number.isFinite(Date.parse(data.createdAt))||
      !Number.isFinite(Date.parse(dateKey))||new Date(dateKey).toISOString().slice(0,10)!==dateKey||
      !Array.isArray(data.priceGuides))throw Error('Formato della guida non riconosciuto.');
   const keys=await stored('getAllKeys'),available=orderedDays(keys);
   if(available.includes(dateKey))throw Error('Questa data è già presente. Nessun dato sostituito.');
   const today=new Date();
   if(dateKey>new Date(today.getTime()-today.getTimezoneOffset()*60000).toISOString().slice(0,10))throw Error('Guida con data futura.');
   const ids=new Set(sets.flatMap(s=>s.cards.map(c=>c[2])).filter(Boolean)),prices={};
   for(const r of data.priceGuides){
    if(r.idCategory!==1||!ids.has(r.idProduct))continue;
    if(prices[r.idProduct])throw Error('Prodotto duplicato nella guida.');
    const values=fields.map(k=>r[k]);
    if(values.some(v=>v!==null&&!valid(v)))throw Error('Valori non validi nella guida.');
    prices[r.idProduct]=values;
   }
   if(Object.keys(prices).length<ids.size*.95||!Object.values(prices).some(a=>a.some(valid)))throw Error('Guida incompleta. Nessuna modifica.');
   const baseline=await load(available.find(d=>d<dateKey)||available.at(-1));
   if(baseline)fields.forEach((field,i)=>{
    const quoted=[...ids].filter(id=>valid(baseline.prices[id]?.[i]));
    if(quoted.filter(id=>valid(prices[id]?.[i])).length<quoted.length*.95)
     throw Error('Guida incompleta per '+field+'. Copertura calata di oltre il 5%. Nessuna modifica.');
   });
   await stored('add',{date:dateKey,createdAt:data.createdAt,imported:new Date().toISOString(),fields,prices,currency:'EUR',
    source:'https://downloads.s3.cardmarket.com/productCatalog/priceGuide/price_guide_1.json',file:file.name,
    filters},keys);
   localDays=[...keys,dateKey];dates();$('market-day').value=dateKey;
   await refresh();status.textContent='Rilevazione del '+date(dateKey)+' salvata nel browser.';
  }catch(e){status.textContent=e instanceof SyntaxError?'File JSON non valido.':e.message;}
  finally{$('import-guide').value='';$('import-guide').disabled=!db;}
 }
 async function start(){
  const data=await get('index');sets=data.sets;archive=data.days;
  sets.forEach(s=>opt('market-set',s.name+' · '+s.code,s.code));
  const code=new URL(location.href).searchParams.get('set');
  if(sets.some(s=>s.code===code))$('market-set').value=code;
  try{db=await storage();localDays=await stored('getAllKeys');}catch{db=null;}
  dates();
  $('market-day').onchange=refresh;
  $('market-set').onchange=e=>choose(e.target.value,false);
  $('all-sets').onclick=()=>choose('');
  for(const id of ['window','finish','market-order','market-query'])$(id).oninput=render;
  $('close-preview').onclick=()=>$('market-card').close();
  // Restoring focus to the card fires its focus handler before the close event.
  $('market-card').onclose=()=>{keepPreview();$('market-hover').hidden=true;};
  $('market-hover').onmouseenter=keepPreview;
  $('market-hover').onmouseleave=leavePreview;
  document.addEventListener('keydown',e=>{if(e.key==='Escape')$('market-hover').hidden=true;});
  window.addEventListener('scroll',()=>{
   if(!document.activeElement?.matches('.market-link'))$('market-hover').hidden=true;
  },{passive:true});
  $('import-guide').onchange=e=>{if(e.target.files[0])importGuide(e.target.files[0]);};
  $('import-guide').disabled=!db;
  $('import-status').textContent=db?'':'Archivio locale non disponibile. Puoi consultare le rilevazioni del sito.';
  await refresh();
 }
 start().catch(()=>{
  $('stamp').textContent='';$('failure').textContent='Impossibile leggere il catalogo dei prezzi.';
  $('import-guide').disabled=true;$('import-status').textContent='Importazione non disponibile. Ricarica la pagina.';
 });
})();
