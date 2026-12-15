'use strict';
/* Policy 4: bounded deck search over public data and the seat's own history.
 * No table/session object, future packs, storage or DOM is accepted here.
 * Objective values and source weights are heuristics, never win probabilities.
 */
((root)=>{
 const COLORS=[...'WUBRG'],MANA=[...COLORS,'C'],TYPES=['Plains','Island','Swamp','Mountain','Forest'];
 const STYLES={power:{},adaptive:{signals:.45},signals:{signals:1.35,open:.2},bomb:{anchor:.45},
  force:{},synergy:{synergy:1.25},aggro:{attack:.3,early:.3},control:{defense:.3,answers:.25},
  fixing:{splash:.25},denial:{denial:true}};
 const clamp=(x,a,b)=>Math.max(a,Math.min(b,x)),sum=a=>a.reduce((n,x)=>n+x,0);
 const compare=(a,b)=>String(a)<String(b)?-1:String(a)>String(b)?1:0;
 const stable=(a,b)=>compare(a.id,b.id)||compare(a.uid,b.uid);
 function create(format,requestedMatch){
  const config=format.botPolicy;if(!config?.available)throw Error('Politica v4 non disponibile: dati minimi incompleti');
  const profiles=config.profiles;
  // Only contextual planning sees the selected casting mode. The original
  // printing remains intact for the table, classic bots and replay identity.
  const byId=Object.fromEntries(format.cards.map(c=>{
   const mode=profiles[c.id]?.castMode;
   return [c.id,mode?{...c,mv:mode.mv,cost:mode.cost,colors:mode.colors,land:mode.land,creature:mode.creature}:c];
  }));
  const active=Object.keys(profiles).map(id=>byId[id]);
  if(active.some(c=>!c||(!c.basic&&!Number.isFinite(c.score))))throw Error('V4 richiede voti espliciti sulle stampe attive');
  const matchMode=requestedMatch??config.match??'BO3',empirical=config.empirical?.modes?.[matchMode],matchEvaluators=new Map();
  const profile=c=>profiles[c.id],observation=c=>empirical?.cards?.[c.catalogId||c.id];
  const fallback=c=>empirical?.fallbackModel?clamp(empirical.fallbackModel.intercept+empirical.fallbackModel.slope*c.score,0,5):c.score;
  // Color contexts identify sets of colors, independent of guild/shard order.
  const contextKeys=new Map();
  for(const name of Object.keys(format.archetypes||{})){
   contextKeys.set(name,COLORS.filter(c=>name.includes(c)).join(''));
  }
  function colorContext(row,lane){
   if(!row?.contexts||!lane)return;
   if(!contextKeys.has(lane))contextKeys.set(lane,COLORS.filter(color=>lane.includes(color)).join(''));
   return row.contexts[lane]??row.contexts[contextKeys.get(lane)];
  }
  const rating=(c,lane)=>c.basic?0:colorContext(observation(c),lane)?.utility??observation(c)?.utility??fallback(c);
  function quality(c,lane){
   const row=observation(c),context=colorContext(row,lane);
   if(c.basic)return {kind:'basic',utility:0,editorial:null};
   if(!row)return {kind:'editorial',utility:fallback(c),editorial:c.score,match:matchMode,reason:empirical?'Campione insufficiente o carta assente dalla fonte; recensione riportata sulla scala di utilità della coorte, senza inventare WR.':'Dataset idoneo assente per questo evento e contesto di match.'};
   return {kind:'empirical',utility:rating(c,lane),editorial:c.score,match:matchMode,event:empirical.event,cohort:empirical.cohort,sourceId:empirical.sourceId,
    method:config.empirical.method,asOf:empirical.asOf,retrieved:empirical.retrieved,datasetSha256:empirical.datasetSha256,
    rate:row.rate,games:row.games,estimate:row.estimate,priorRate:row.priorRate,reliability:row.reliability,
    ...(context?{context:{lane,rate:context.rate,games:context.games,adjustment:context.adjustment}}:{})};
  }
  function qualityReason(c,lane){const q=quality(c,lane);return q.kind==='empirical'?`Qualità regolarizzata ${q.utility.toFixed(2)}/5, GIH osservata ${q.rate.toFixed(1)}% su ${q.games} partite (${q.event}${q.cohort==='game-one'?', prima partita':''}). Prior editoriale calibrato; peso del campione ${Math.round(q.reliability*100)}%.${q.context?` Contesto ${q.context.lane}: ${q.context.rate.toFixed(1)}% su ${q.context.games}, correzione regolarizzata.`:''}`:q.kind==='editorial'?'Qualità da recensione: '+q.reason:'';}
  // An already freely addable basic offers no reserve when the objective ties.
  // Physical basics still compete normally when the event does not supply them.
  const redundantBasic=c=>c.basic&&profile(c).mana.abilities.some(a=>!a.restricted&&a.colors.length&&a.colors.every(color=>freeBasics.includes(color)));
  // Sub-nanounit roundoff is not strategic evidence. Quantized keys preserve
  // a transitive order while keeping the full score in logs and explanations.
  const scoreKey=value=>Math.round(value*1e9);
  const scoreOrder=(a,b)=>scoreKey(b.score)-scoreKey(a.score)||Number(redundantBasic(a.card))-Number(redundantBasic(b.card))||scoreKey(b.contextScore??b.score)-scoreKey(a.contextScore??a.score)||stable(a.entry,b.entry);
  const has=(c,r)=>profile(c)?.roles.includes(r),total=format.rounds*format.packSize;
  const target=config.minDeckSize,freeBasics=config.allowedBasics||[];
  // Stable expectation from declared recipe. Dependencies/exclusions are an
  // approximation here, not a second collator or a claim about unopened packs.
  const weights={};
  if(format.collation?.schemaVersion===1){
   // The collator removes a prefix. A pair's front and back therefore
   // have different survival probabilities, even when drawn together.
   const slots=new Map();
   for(const rule of format.collation.recipe){
    const count=rule.count??1,chance=rule.op==='replace'?rule.chance:1;
    const front={},back={};
    for(const branch of rule.branches){
     const ids=format.collation.groups[branch.group],mass=branch.weight/ids.length;
     for(const id of ids){
      front[id]=(front[id]||0)+mass;
      if(rule.op==='pair'){
       const pair=format.collation.partners.find(p=>p.includes(id)),other=pair.find(x=>x!==id);
       back[other]=(back[other]||0)+mass;
      }
     }
    }
    if(rule.op==='replace'){
     const target=slots.get(rule.target),next=new Map();
     for(const [offset,mass] of target.offsets){
      next.set(offset,(next.get(offset)||0)+mass*(1-chance));
      next.set(offset+count,(next.get(offset+count)||0)+mass*chance);
     }
     target.offsets=next;
    }
    slots.set(rule.id,{positions:Array.from({length:count},()=>rule.op==='pair'?[front,back]:[front]).flat(),
                       offsets:new Map([[0,chance]])});
   }
   for(const {positions,offsets} of slots.values())for(const [offset,mass] of offsets)
    for(const position of positions.slice(offset))for(const [id,p] of Object.entries(position))
     weights[id]=(weights[id]||0)+mass*p;
  }
  const weightTotal=sum(Object.values(weights).map(w=>Math.max(0,w)));
  const frequency=c=>weightTotal?Math.max(0,weights[c.id]||0)/weightTotal:1/Math.max(1,active.length);
  const availabilityCache=new Map();
  function axisAvailability(axis,lane,splash){
   const key=JSON.stringify([axis,lane,splash]);
   if(!availabilityCache.has(key)){
    const eligible=active.filter(c=>profile(c).synergy.enablers[axis]&&
     (!lane||fits(c,lane)||(splash&&canSplash(c,lane,splash))));
    availabilityCache.set(key,sum(eligible.map(c=>frequency(c)*profile(c).synergy.enablers[axis])));
   }
   return availabilityCache.get(key);
  }
  const orderedSymbols=new Map();
  function needs(c,colors,sources={},avoid=null){
   const need={};
   // Assign fixed pips first. An optional hybrid is not a splash requirement.
   if(!orderedSymbols.has(c.id))orderedSymbols.set(c.id,[...profile(c).symbols].sort((a,b)=>a.length-b.length||(a<b?-1:a>b?1:0)));
   for(const symbol of orderedSymbols.get(c.id)){
    const choices=symbol.split('/').filter(x=>MANA.includes(x));
    if(!choices.length||symbol.includes('P')||symbol.split('/').some(x=>/^\d+$/.test(x)))continue;
    const allowed=choices.filter(x=>x==='C'||colors.includes(x));if(!allowed.length)return null;
    const color=allowed.sort((a,b)=>(a===avoid)-(b===avoid)||(sources[b]||0)-(sources[a]||0)||(need[a]||0)-(need[b]||0)||MANA.indexOf(a)-MANA.indexOf(b))[0];need[color]=(need[color]||0)+1;
   }
   return need;
  }
  const fits=(c,lane)=>needs(c,lane)!==null;
  function canSplash(c,lane,color){
   if(c.land||rating(c)<3.5)return false;
   const n=needs(c,[...lane,color],{},color);
   return !!n&&(n[color]||0)<=1;
  }
  // The curve assumes life is available for Phyrexian pips and uses a
  // monocolored hybrid's cheaper branch only in a lane of that color.
  const twobrid=s=>/^2\/[WUBRG]$/.test(s);
  function discount(symbols,colors){
   let n=0;for(const s of symbols)if(s.includes('P')||twobrid(s)&&colors.includes(s[2]))n++;
   return n;
  }
  function turn(c,own,colors=MANA){
   const p=profile(c);if(p.variable)return Math.max(3,c.mv+2);
   if(!p.curve.reduction)return Math.max(1,c.mv-discount(p.symbols,colors));
   const available=own.filter(x=>x.creature&&x.mv<=4),resource=p.curve.reductionResource;
   const reduction=['power','toughness'].includes(resource)?Math.max(0,...available.map(x=>profile(x).curve[resource]||0)):
    resource==='creatures'?available.length*.5:resource==='artifacts'?own.filter(x=>profile(x).curve.artifact&&x.mv<=4).length:0;
   // Deployment and survival are uncertain. A printed reduction is never
   // silently converted into a guaranteed early play.
   return reduction?Math.min(Math.max(1,c.mv),Math.max(4,c.mv-reduction)):Math.max(1,c.mv);
  }
  function probability(size,sources,draws,required){
   // Hypergeometric tail, linearly interpolated for declared fractional sources.
   if(required<=0)return 1;
   if(sources<=0)return 0;
   const exact=k=>{k=clamp(k,0,size);let dist=Array(required).fill(0);dist[0]=1;let success=0;
    for(let d=0;d<Math.min(size,draws);d++){const next=Array(required).fill(0);for(let n=0;n<required;n++){const p=clamp((k-n)/(size-d),0,1);next[n]+=dist[n]*(1-p);if(n+1===required)success+=dist[n]*p;else next[n+1]+=dist[n]*p;}dist=next;}return clamp(success,0,1);};
   const low=Math.floor(sources);return exact(low)*(1-(sources-low))+exact(low+1)*(sources-low);
  }
  const probabilityCache=new Map();
  const sourceCache=new Map();
  const allocationCache=new Map();
  function chance(sources,t,pips=1){const s=clamp(sources,0,target),key=[s,t,pips].join(':');
   if(!probabilityCache.has(key))probabilityCache.set(key,probability(target,s,Math.min(target,7+Math.max(0,Math.ceil(t)-1)),pips));return probabilityCache.get(key);}
  // A filter land needs another source and cannot independently pay a pip.
  const requiresMana=a=>/\{[0-9WUBRGC]/.test(a.activation||'');
  const directColors=new Map();
  function direct(c){if(!directColors.has(c.id)){const m=profile(c).mana;directColors.set(c.id,[...new Set(m.abilities.filter(a=>!a.restricted&&!requiresMana(a)).flatMap(a=>a.colors))]);}return directColors.get(c.id);}
  function canActivateFetch(c,cost,lands,basics){
   const symbols=cost.filter(s=>s!=='T'&&s!=='0');
   if(!symbols.length)return true;
   // The searching land itself is tapped or sacrificed. Match each colored
   // cost to a distinct direct source, reserving remaining slots for generic.
   const self=lands.indexOf(c),sources=lands.filter((_,i)=>i!==self).map(direct).filter(a=>a.length);
   for(const color of MANA)for(let i=0;i<(basics[color]||0);i++)sources.push([color]);
   const pips=symbols.filter(s=>!/^\d+$/.test(s)).map(s=>s.split('/'));
   if(sources.length<pips.length+sum(symbols.map(s=>/^\d+$/.test(s)?Number(s):0)))return false;
   const assigned=[];
   function match(i,seen){
    for(let j=0;j<sources.length;j++){
     if(seen.has(j)||!sources[j].some(color=>pips[i].includes(color)))continue;
     seen.add(j);
     if(assigned[j]===undefined||match(assigned[j],seen)){assigned[j]=i;return true;}
    }
    return false;
   }
   return pips.every((_,i)=>match(i,new Set()));
  }
  function landColors(c,basics,t=6,lands=[]){const fetch=profile(c).mana.fetch;
   if(!fetch||fetch.restricted||t<(fetch.readyTurn||1)||!canActivateFetch(c,fetch.cost||[],lands,basics))return direct(c);
   const owned=lands.filter(x=>x.basic).flatMap(direct);
   return [...new Set([...direct(c),...owned,...COLORS.filter(color=>basics[color]>0)])];
  }
  function landWeight(c,color,t){
   const mana=profile(c).mana;
   const tapped=mana.tapped||(!direct(c).includes(color)&&mana.fetch?.tapped);
   return tapped&&t===1?0:tapped&&t<=3?.8:1;
  }
  function landSources(lands,basics,t){
   const counts=Object.fromEntries(MANA.map(x=>[x,basics[x]||0]));
   for(const c of lands)for(const color of landColors(c,basics,t,lands))counts[color]+=landWeight(c,color,t);
   return counts;
  }
  function landUnits(lands,basics,t){return [
   ...lands.map(c=>{const unit=Object.fromEntries(landColors(c,basics,t,lands).map(color=>[color,landWeight(c,color,t)]));
    if(c.basic)unit._basic=true;
    if(profile(c).mana.fetch&&MANA.some(color=>unit[color]>0&&!direct(c).includes(color))){
     unit._physical=direct(c);unit._fetch=true;
     if(profile(c).mana.fetch.cost?.includes('1'))unit._paidFetch=true;
    }
    return unit;}),
   ...Object.entries(basics).filter(([,n])=>n>0).map(([color,n])=>({[color]:n,_basic:true}))];}
  function sourceModel(spells,lands,basics,targetTurn=6){
   const cacheKey=[spells.map((c,i)=>c.id+':'+(c._entry?.uid??i)+':'+!!c._modeOnly).join(','),lands.map(c=>c.id).sort().join(','),...MANA.map(c=>basics[c]||0),targetTurn].join('|');
   if(sourceCache.has(cacheKey))return sourceCache.get(cacheKey);
   const base=landSources(lands,basics,targetTurn),sources={...base},uses={},units=landUnits(lands,basics,targetTurn);
   const targets=[...lands.map(c=>({colors:direct(c),basic:c.basic,subtypes:profile(c).mana.subtypes})),
    ...Object.entries(basics).flatMap(([color,count])=>Array.from({length:count},()=>({colors:[color],basic:true,subtypes:[TYPES[COLORS.indexOf(color)]]})))];
   const cyclers=spells.filter(c=>profile(c).mana.cycling.length),activationUnits=new Map([[targetTurn,[...units]]]);
   const availableAt=t=>{
    if(!activationUnits.has(t))activationUnits.set(t,landUnits(lands,basics,t));
    return activationUnits.get(t);
   };
   // Compete only for physical targets this copy can reach in time.
   const usable=new Map(),demand=new Map();
   for(const c of cyclers){
    const choices=[],reachable=new Set();
    for(const cycle of profile(c).mana.cycling){
     const eligible=targets.filter(x=>cycle.kind==='basic'?x.basic:x.subtypes.includes(cycle.type));
     const cost=sum([...cycle.cost.matchAll(/\{([^}]+)\}/g)].map(m=>Math.max(...m[1].split('/').map(x=>/^\d+$/.test(x)?+x:1))));
     const symbols=[...cycle.cost.matchAll(/\{([^}]+)\}/g)].map(m=>m[1]);
     if(!eligible.length||targetTurn<=cost)continue;
     const activationTurn=Math.max(1,cost);
     const access=symbolChance(symbols,MANA,availableAt(activationTurn),activationTurn,cost);
     if(access<.65)continue;
     choices.push({eligible,access});
     for(const target of eligible)reachable.add(target);
    }
    usable.set(c,choices);
    for(const target of reachable)demand.set(target,(demand.get(target)||0)+1);
   }
   for(const [index,c] of spells.entries()){const p=profile(c),entryUse={uid:c._entry?.uid??'spell-'+index,cycling:0,producer:0,alternativeLand:0,colors:[],weights:{}};
    if(!p.mana.cycling.length&&!p.mana.alternativeLand&&!direct(c).length){uses[c.id]=(uses[c.id]||[]).concat(entryUse);continue;}
    const alternate=p.mana.alternativeLand,independent=new Set();
    if(alternate&&!alternate.restricted&&!(alternate.tapped&&targetTurn<=1)){
     const weight=(alternate.tapped&&targetTurn<=3?.4:.5)*(c._modeOnly?2:1);entryUse.alternativeLand=weight;
     for(const color of alternate.colors){independent.add(color);entryUse.weights[color]=Math.max(entryUse.weights[color]||0,weight);entryUse.colors.push(color);}
    }
    for(const {eligible,access} of usable.get(c)||[]){
     for(const color of new Set(eligible.flatMap(x=>x.colors))){
      if(eligible.some(x=>!x.basic&&x.colors.includes(color)))independent.add(color);
      const share=sum(eligible.filter(x=>x.colors.includes(color)).map(x=>1/demand.get(x)));
      const weight=(c._modeOnly?1:.5)*access*Math.min(1,share);
      entryUse.cycling=Math.max(entryUse.cycling,weight);entryUse.weights[color]=Math.max(entryUse.weights[color]||0,weight);entryUse.colors.push(color);
     }
    }
    // Only direct, accessible nonlands can help. Restricted abilities do not
    // silently become unrestricted sources. Expensive producers are very slow.
    const producerColors=MANA.filter(color=>base[color]>0);
    const producerTurn=Math.ceil(turn(c,spells,producerColors));
    const ready=producerTurn+(p.castMode?.suspendTurns||0)+1;
    const cost=c.mv===discount(p.symbols,producerColors)?0:producerTurn;
    const cast=!c._modeOnly&&!p.variable&&direct(c).length&&targetTurn>=ready&&
      castability(c,producerColors,{units:availableAt(producerTurn)},producerTurn,cost)>=.65;
    if(cast)for(const color of direct(c)){
     independent.add(color);
     // direct() already requires a free, unrestricted ability for this color.
     const weight=producerTurn<=3?.35:producerTurn<=5?.15:0;
     entryUse.weights[color]=Math.max(entryUse.weights[color]||0,weight);entryUse.producer=Math.max(entryUse.producer,weight);entryUse.colors.push(color);
    }
    uses[c.id]=(uses[c.id]||[]).concat(entryUse);units.push({...entryUse.weights,...(entryUse.cycling?{_physical:[...independent]}:{}),_uid:entryUse.uid,_cardId:c.id,_spell:true});
   }
   for(const color of MANA)sources[color]=sum(units.map(u=>u[color]||0));
   const result={base,sources,uses,targets,units};if(sourceCache.size>4000)sourceCache.delete(sourceCache.keys().next().value);sourceCache.set(cacheKey,result);return result;
  }
  function castability(c,colors,model,t,minimum=0){
   const ownUid=c._entry?.uid??model.units.find(u=>u._spell&&u._cardId===c.id)?._uid;
   const symbols=profile(c).symbols;
   if(symbols.some(twobrid)){
    const optional=symbols.filter(s=>twobrid(s)&&colors.includes(s[2])).map(s=>s[2]);
    // The total budget partitions hands into disjoint classes. With one
    // extra mana a single optional colored pip may be paid as two generic.
    const floor=sum(symbols.map(s=>twobrid(s)?(colors.includes(s[2])?1:2):
      s.includes('P')||s==='X'?0:/^\d+$/.test(s)?+s:1));
    let value=0;
    // This estimate does not forecast acceleration beyond one mana
    // per turn. The last feasible class includes all larger hands.
    const maxSpare=Math.min(optional.length,Math.floor(t)-floor);
    for(let spare=0;spare<=maxSpare;spare++){
     const upper=floor+spare+1;
     const cost=Math.max(floor+spare,profile(c).variable?minimum:0);
     if(cost>t||spare<maxSpare&&cost>=upper)continue;
     const all=paymentConstraints([...symbols,...optional],colors);
     if(!all)return 0;
     const req=all.map(({mask,pips})=>({mask,pips:pips-Math.min(spare,optional.filter(x=>mask&(1<<MANA.indexOf(x))).length)})).filter(r=>r.pips);
     value+=symbolChance(symbols,colors,model.units,t,cost,ownUid,req);
     if(spare<maxSpare)value-=symbolChance(symbols,colors,model.units,t,cost+1,ownUid,req);
    }
    return clamp(value,0,1);
   }
   return symbolChance(symbols,colors,model.units,t,minimum,ownUid);
  }
  const symbolConstraints=new Map();
  const maskColors=Array.from({length:64},(_,mask)=>MANA.filter((_,i)=>mask&1<<i));
  function paymentConstraints(symbols,colors){
   const key=symbols.join(':')+'|'+colors.join('');if(symbolConstraints.has(key))return symbolConstraints.get(key);
   const groups=[];for(const symbol of symbols){
    if(symbol.includes('P')||symbol.split('/').some(x=>/^\d+$/.test(x)))continue;
    const options=symbol.split('/').filter(x=>MANA.includes(x)&&(x==='C'||colors.includes(x)));
    if(!options.length){if(/[WUBRGC]/.test(symbol)){symbolConstraints.set(key,null);return null;}continue;}
    groups.push(options.reduce((n,color)=>n|1<<MANA.indexOf(color),0));
   }
   const masks=new Set();for(const group of groups){const previous=[...masks];masks.add(group);for(const mask of previous)masks.add(mask|group);}
   const result=[...masks].map(mask=>({mask,pips:groups.filter(group=>(group&mask)===group).length}));
   if(symbolConstraints.size>4000)symbolConstraints.clear();symbolConstraints.set(key,result);return result;
  }
  function sourceAmount(units,mask,ownUid){let value=0;for(const unit of units){
   if(ownUid!=null&&unit._spell&&unit._uid===ownUid)continue;
   let weight=0;for(const color of maskColors[mask])weight=Math.max(weight,unit[color]||0);value+=weight;
  }return value;}
  // Joint hypergeometric probability. A dual is one unit with two options,
  // never two independent draws. For each union of payable pip colors, Hall's
  // condition requires enough distinct units to pay all pips confined to it.
  const jointCache=new Map(),chooseCache=new Map();
  function combinations(n,k){
   if(k<0||k>n)return 0;
   k=Math.min(k,n-k);
   if(!k)return 1;
   let row=chooseCache.get(n);
   if(!row){row=[1];chooseCache.set(n,row);}
   for(let i=row.length;i<=k;i++)row.push(row[i-1]*(n-i+1)/i);
   return row[k];
  }
  const HELPER=1<<12, ALONE=1<<13;
  function jointTail(groups,requirements,draws,minimum){
   // Count hands by the multiplicity drawn from each disjoint source class.
   // Sources paying only generic costs and non-sources finish the sample.
   const supply=requirements.map(()=>0);
   let generic=0,other=target;
   const colored=[];
   for(const [mask,n] of groups){
    if(!n)continue;
    other-=n;
    if(!mask)generic+=n;
    else colored.push({n,indices:requirements.flatMap((r,i)=>r.mask&mask?[i]:[])});
   }
   function hands(index,left,remaining){
    const need=Math.max(0,minimum-(draws-left));
    if(need>left||need>remaining+generic)return 0;
    let met=true;
    for(let i=0;i<requirements.length;i++){
     const deficit=requirements[i].pips-supply[i];
     if(deficit>left||deficit>remaining)return 0;
     if(deficit>0)met=false;
    }
    if(met){
     if(!need)return combinations(remaining+generic+other,left);
     let ways=0;
     for(let k=need;k<=Math.min(left,remaining+generic);k++)
      ways+=combinations(remaining+generic,k)*combinations(other,left-k);
     return ways;
    }
    if(index===colored.length)return 0;
    const {n,indices}=colored[index];
    let ways=0;
    for(let k=0;k<=Math.min(left,n);k++){
     for(const i of indices)supply[i]+=k;
     ways+=combinations(n,k)*hands(index+1,left-k,remaining-n);
     for(const i of indices)supply[i]-=k;
    }
    return ways;
   }
   let ways=hands(0,draws,target-other-generic);
   // A paid fetch with its own mana ability can assist another copy,
   // but cannot tap for mana and search by itself. Exclude exactly the
   // singleton hands that were counted solely via that search mode.
   if(minimum<=1&&requirements.every(r=>r.pips<=1)){
    for(const [mask,n] of groups)if((mask&ALONE)&&requirements.every(r=>r.mask&mask)){
     ways-=n*combinations(other,draws-1);
    }
   }
   return ways/combinations(target,draws);
  }
  function symbolChance(symbols,colors,units,t,minimum=0,ownUid,requirements=paymentConstraints(symbols,colors)){
   if(requirements===null)return 0;
   if(!requirements.length&&!minimum)return 1;
   // Access to a land through a search effect improves the chance of
   // finding it, but cannot create extra copies to pay simultaneous pips.
   if(units.some(u=>u._physical)){
    const capacity=mask=>sum(units.map(u=>{
     if(ownUid!=null&&u._spell&&u._uid===ownUid)return 0;
     const keys=maskColors[mask].filter(color=>!u._physical||u._physical.includes(color));
     return Math.ceil(Math.max(0,...keys.map(color=>u[color]||0)));
    }));
    if(minimum>capacity(63)||requirements.some(r=>r.pips>capacity(r.mask)))return 0;
   }
   // The high six bits represent production independent of basic lands.
   // If p pips compete for b targets, at least p-b must come from
   // independent sources in THIS hand, not merely somewhere in the deck.
   let limited=false;
   if(units.some(u=>u._fetch)){
    const basics=units.filter(u=>u._basic),extra=[];
    for(const {mask,pips} of [...requirements,{mask:63,pips:minimum}]){
     const n=Math.ceil(sourceAmount(basics,mask));
     if(pips>n)extra.push({mask:mask<<6,pips:pips-n});
    }
    if(extra.length){limited=true;requirements=[...requirements,...extra];}
   }
   const paid=units.some(u=>u._paidFetch);
   if(paid){
    limited=true;
    requirements=[...requirements,{mask:HELPER,pips:1}];
   }
   if(!limited&&requirements.length===1&&minimum<=requirements[0].pips){
    const {mask,pips}=requirements[0];
    return chance(sourceAmount(units,mask,ownUid),t,pips);
   }
   const draws=Math.min(target,7+Math.max(0,Math.ceil(t)-1));
   if(minimum>draws)return 0;
   // The common case has only one kind of pip. The population splits
   // into two groups irrespective of the number of different duals.
   if(!limited&&requirements.length<=1){
    const row=requirements[0],all=sourceAmount(units,63,ownUid);
    const matching=row?sourceAmount(units,row.mask,ownUid):0;
    if(Number.isInteger(all)&&Number.isInteger(matching)){
     if(!row||matching===all)return chance(all,t,minimum);
     if(matching<row.pips||all<minimum)return 0;
     const key='one|'+[draws,minimum,row.pips,matching,all].join(':');
     if(!jointCache.has(key)){
      const value=jointTail([[row.mask,matching],[0,all-matching]],requirements,draws,minimum);
      if(jointCache.size>=12000)jointCache.clear();
      jointCache.set(key,clamp(value,0,1));
     }
     return jointCache.get(key);
    }
   }
   const relevant=requirements.reduce((mask,r)=>mask|r.mask,0),buckets=new Map();
   for(const unit of units){
    if(ownUid!=null&&unit._spell&&unit._uid===ownUid)continue;
    // Alternative uses of the same card overlap. Decompose a fractional
    // source into nested masks without adding up its different abilities.
    let low=0;
    while(true){
     let high=Infinity,mask=0;
     for(let i=0;i<MANA.length;i++){
      const weight=unit[MANA[i]];
      if(weight>low){high=Math.min(high,weight);mask|=1<<i;}
     }
     if(!mask)break;
     if(limited&&!unit._basic){
      let independent=mask;
      if(unit._physical)independent&=unit._physical.reduce((bits,c)=>bits|(1<<MANA.indexOf(c)),0);
      mask|=independent<<6;
     }
     let key=mask&relevant;
     if(paid){
      const directMask=unit._paidFetch?mask&unit._physical.reduce((bits,c)=>bits|(1<<MANA.indexOf(c)),0):mask;
      if(directMask)key|=HELPER;
      if(unit._paidFetch&&directMask&&requirements.some(r=>r.mask<64&&!(r.mask&directMask)))key|=ALONE;
     }
     buckets.set(key,(buckets.get(key)||0)+high-low);
     low=high;
    }
   }
   const groups=[...buckets].sort((a,b)=>a[0]-b[0]);
   const key=draws+'|'+minimum+'|'+requirements.map(r=>r.mask+':'+r.pips).join(',')+'|'+groups.join(';');
   if(jointCache.has(key))return jointCache.get(key);
   // Interpolate fractional effective populations by rounding their cumulative
   // sums with a common offset. This preserves expected counts and total slots.
   const cuts=[0,1],prefix=[0];
   for(const [,n] of groups){
    const end=prefix.at(-1)+n;
    prefix.push(end);
    if(!Number.isInteger(end))cuts.push(Math.ceil(end)-end);
   }
   cuts.sort((a,b)=>a-b);
   let value=0;
   for(let i=1;i<cuts.length;i++){
    const width=cuts[i]-cuts[i-1];
    if(!width)continue;
    const offset=cuts[i-1]+width/2;
    const integral=cuts.length===2?groups:groups.map(([mask],j)=>[mask,Math.floor(prefix[j+1]+offset)-Math.floor(prefix[j]+offset)]);
    value+=width*jointTail(integral,requirements,draws,minimum);
   }
   value=clamp(value,0,1);
   if(jointCache.size>=12000)jointCache.clear();
   jointCache.set(key,value);
   return value;
  }
  // The catalogue is sparse. Do not scan a deck for unrelated axes.
  const relevantRelations=new Map();
  function synergy(c,own,remaining=0,lane=null,splash=null){
   if(!config.coverage.synergies)return {adjustment:0,option:0};
   const traits=profile(c).synergy;let adjustment=0,option=0;
   if(!relevantRelations.has(c.id))relevantRelations.set(c.id,config.relations.filter(r=>traits.payoffs[r.id]||traits.enablers[r.id]));
   const axes=relevantRelations.get(c.id);
   if(!axes.length)return {adjustment,option};
   const others=own.filter(x=>x!==c);
   for(const relation of axes){
    const axis=relation.id,payoff=traits.payoffs[axis]||0;
    if(payoff){
     const density=sum(others.map(x=>profile(x).synergy.enablers[axis]||0));
     const consumers=relation.resource?sum(own.map(x=>sum(config.relations
      .filter(r=>r.resource===relation.resource).map(r=>profile(x).synergy.payoffs[r.id]||0)))):0;
     const usable=n=>relation.resource?Math.min(n,(relation.resourceBudget??n)/Math.max(1,consumers)):n;
     const support=usable(density);
     const utility=n=>{
      const threshold=relation.threshold??0,saturation=relation.saturation??8;
      if(saturation<=threshold)return Number(n>threshold);
      return clamp((n-threshold)/(saturation-threshold),0,1);
     };
     const reference=profile(c).reference.support?.[axis]??relation.referenceSupport??0,strength=(relation.strength??.6)*payoff;
     adjustment+=(utility(support)-utility(reference))*strength;
     const expected=remaining>0?axisAvailability(axis,lane,splash)*remaining*.25:0;
     option+=Math.max(0,utility(usable(density+expected))-utility(support))*strength;
    }
    if(traits.enablers[axis]){const beneficiaries=sum(others.map(x=>profile(x).synergy.payoffs[axis]||0));
     // Enabler reference is explicit; it does not count each payoff at full value.
     adjustment+=clamp((beneficiaries-(profile(c).reference.payoffs?.[axis]??relation.referencePayoffs??0))*.06,-.2,.3)*Math.min(1,traits.enablers[axis]);}
   }
   return {adjustment,option};
  }
  const fillExpectations=new Map();
  function replacement(role,lane,remaining,holes){
   if(!holes||remaining<=0)return 0;
   const key=lane+':'+role;
   if(!fillExpectations.has(key)){
    const cards=active.filter(c=>!c.land&&fits(c,lane)&&(role==='spell'||role==='creature'&&c.creature||role==='interaction'&&has(c,'interaction')&&!c.creature));
    const mass=sum(cards.map(frequency));fillExpectations.set(key,{mass,value:mass?sum(cards.map(c=>rating(c,lane)*frequency(c)))/mass:0});
   }
   const row=fillExpectations.get(key);
   // Public marginal mass, remaining own picks and a conservative retention
   // factor estimate uncovered slots. Owned cards keep their absolute value.
   return holes*row.value*(1-Math.exp(-remaining*row.mass*.35/holes));
  }
  // Suspend pays now but cannot supply an early body until the counters expire.
  const impactTurn=(c,own,colors)=>turn(c,own,colors)+(profile(c).castMode?.suspendTurns||0);
  function tactical(c,style,own,earlyWeight=1,colors=MANA){
   const p=profile(c),early=impactTurn(c,own,colors)<=3;
   return (p.curve.attacker?(style.attack||0):0)+(p.curve.defensive?(style.defense||0):0)
    +(has(c,'interaction')&&(early||!c.creature)?(style.answers||0):0)+(c.creature&&early?(style.early||0)*earlyWeight:0)
    +(has(c,'evasion')?.06:0);
  }
  function build(pool,lane,strategy='adaptive',options={}){
   const style=STYLES[strategy]||STYLES.adaptive,remaining=options.remaining??Math.max(0,total-pool.length),match=options.match??matchMode;
   const futurePicks=options.futurePicks??remaining;
   const physical=pool.map(e=>({...byId[e.id],_entry:e})).filter(c=>profile(c));
   const splash=options.splash||null,colors=[...new Set([...lane,...(splash?[splash]:[])])];
   const landTarget=clamp(Math.round(target*(strategy==='aggro'?.4:strategy==='control'?.45:.425)),0,target),spellTarget=target-landTarget;
   const candidates=physical.filter(c=>!c.land&&(fits(c,lane)||(splash&&canSplash(c,lane,splash))));
   const alternativeColors=c=>{
    const m=profile(c).mana,produced=new Set(m.alternativeLand&&!m.alternativeLand.restricted?m.alternativeLand.colors:[]);
    for(const cy of m.cycling){
    const costs=[...cy.cost.matchAll(/\{([^}]+)\}/g)].map(m=>m[1]);
    if(!costs.every(symbol=>{const choices=symbol.split('/').filter(x=>COLORS.includes(x));return symbol.includes('P')||symbol.split('/').some(x=>/^\d+$/.test(x))||!choices.length||choices.some(x=>colors.includes(x));}))continue;
    if(cy.kind==='basic'){
     for(const color of freeBasics.filter(x=>colors.includes(x)))produced.add(color);
     for(const land of physical.filter(x=>x.land&&x.basic))for(const color of direct(land).filter(x=>colors.includes(x)))produced.add(color);
    }
    else{
     const color=COLORS[TYPES.indexOf(cy.type)];if(colors.includes(color)&&freeBasics.includes(color))produced.add(color);
     for(const land of physical.filter(x=>x.land&&profile(x).mana.subtypes.includes(cy.type)))for(const color of direct(land).filter(x=>colors.includes(x)))produced.add(color);
    }
    }return [...produced].filter(x=>colors.includes(x));
   };
   const canAlternate=c=>!c.land&&alternativeColors(c).length>0;
   const sourceUtility=c=>{
    const provides=new Set(alternativeColors(c));
    return (splash&&provides.has(splash)?10:0)+colors.filter(x=>provides.has(x)).length;
   };
   const expendable=c=>!fits(c,colors)||!fits(c,lane)&&rating(c)<3.5;
   const manaOnly=physical.filter(canAlternate).sort((a,b)=>sourceUtility(b)-sourceUtility(a)||Number(!expendable(a))-Number(!expendable(b))||rating(a)-rating(b)||stable(a._entry,b._entry)).slice(0,options.sourceModes||0).map(c=>({...c,_modeOnly:true}));
   let spells=[],choices=candidates.filter(c=>!manaOnly.some(x=>x._entry.uid===c._entry.uid)),rejected=new Set();
   const choose=()=>{
    while(spells.length<spellTarget&&choices.length){
     const early=spells.filter(c=>c.creature&&!profile(c).variable&&impactTurn(c,spells,colors)<=3).length,answers=spells.filter(c=>has(c,'interaction')&&!c.creature).length;
     let best=-1,value=-Infinity;
     for(let i=0;i<choices.length;i++){
      const c=choices[i];if(rejected.has(c._entry.uid)||config.maxCopies&&[...spells,...manaOnly].filter(x=>x.full===c.full).length>=config.maxCopies)continue;
      const syn=config.coverage.synergies?synergy(c,[...spells,c],futurePicks,lane,splash):{adjustment:0,option:0},earlyCard=c.creature&&!profile(c).variable&&impactTurn(c,spells,colors)<=3;
      const q=rating(c,lane)+tactical(c,style,spells,1,colors)+(syn.adjustment+syn.option)*(style.synergy||1)
       +(earlyCard&&early<spellTarget*(strategy==='aggro'?.38:strategy==='control'?.23:.3)?.3:0)
       +(has(c,'interaction')&&!c.creature&&answers<Math.max(2,spellTarget*.17)?.2:0)-(fits(c,lane)?0:.65-(style.splash||0));
      if(q>value||q===value&&best>=0&&stable(c._entry,choices[best]._entry)<0){best=i;value=q;}
     }
     if(best<0)break;spells.push(choices.splice(best,1)[0]);
    }
   };
   function allocate(){
    const lands=[],basics=Object.fromEntries(COLORS.map(x=>[x,0])),demand=Object.fromEntries(MANA.map(x=>[x,0])),rows=[];
    const grouped=new Map(),all=[...spells,...manaOnly],hasSource=c=>profile(c).mana.cycling.length||profile(c).mana.alternativeLand||direct(c).length;
    for(const c of spells){const n=needs(c,colors)||{},t=turn(c,spells,colors);
     const symbols=profile(c).symbols.map(s=>twobrid(s)&&colors.includes(s[2])?s[2]:s);
     for(const s of profile(c).symbols)if(twobrid(s)&&colors.includes(s[2]))n[s[2]]=(n[s[2]]||0)+1;
     const uid=hasSource(c)?c._entry.uid:null;
     for(const [color,pips] of Object.entries(n))demand[color]+=pips*(t<=3?2:1);
     const minimum=c.mv===discount(profile(c).symbols,colors)&&!profile(c).variable?0:Math.ceil(t);
     const key=JSON.stringify([symbols,t,uid,minimum]);if(!grouped.has(key))grouped.set(key,{symbols,t,uid,minimum,weight:0});grouped.get(key).weight+=rating(c,lane);}
    const permitted=colors.filter(c=>freeBasics.includes(c));
    if(!permitted.length&&freeBasics.length)permitted.push(freeBasics[0]);
    const needsC=demand.C>0;
    let available=physical.filter(c=>{
     if(!c.land)return false;const m=profile(c).mana,relevant=direct(c).filter(x=>colors.includes(x)||x==='C'&&needsC);
     if(m.tapped&&!m.fetch&&relevant.length<2&&relevant.length>0&&relevant.every(x=>freeBasics.includes(x)))return false;
     return relevant.length>0||!freeBasics.length&&direct(c).includes('C')||m.fetch&&!m.fetch.restricted;
    }).sort((a,b)=>Number(profile(a).mana.tapped||profile(a).mana.fetch?.tapped)-Number(profile(b).mana.tapped||profile(b).mana.fetch?.tapped)||stable(a._entry,b._entry));
    // When every slot produces immediately, changing its color cannot
    // change the total. Keep the marginal color objective in that case.
    const timedLands=available.some(c=>profile(c).mana.tapped||profile(c).mana.fetch);
    rows.push(...grouped.values());
    for(const row of rows){
     const req=paymentConstraints(row.symbols,colors);
     row.requirements=timedLands&&req&&row.minimum>0&&!req.some(r=>r.pips>=row.minimum)
      ?[...req,{mask:63,pips:row.minimum}]:req;
    }
    const values=new Map(),turns=[...new Set(rows.map(row=>Math.ceil(row.t)))],masks=[...new Set(rows.flatMap(row=>(row.requirements||[]).map(r=>r.mask)))];let indirect={};
    const allocationCounts=(ls,bs)=>{const base=!timedLands?landUnits(ls,bs,6):null,common=base?Object.fromEntries(masks.map(mask=>[mask,sourceAmount(base,mask)])):null;
     const supplies=Object.fromEntries(turns.map(t=>{if(common)return [t,common];const units=landUnits(ls,bs,t);return [t,Object.fromEntries(masks.map(mask=>[mask,sourceAmount(units,mask)]))];}));
     return {...landSources(ls,bs,6),_supplies:supplies};};
    const utility=counts=>{const key=JSON.stringify(counts._supplies);if(!values.has(key))values.set(key,sum(rows.map(row=>{
     if(row.requirements===null)return 0;let value=1;const extra=indirect[Math.ceil(row.t)]||[],own=row.uid===null?[]:extra.filter(u=>u._uid===row.uid);
     for(const {mask,pips} of row.requirements){const n=counts._supplies[Math.ceil(row.t)][mask]+sourceAmount(extra,mask)-sourceAmount(own,mask);value=Math.min(value,chance(n,row.t,pips));}
     return row.weight*value;
    })));return values.get(key);};
    const capacity=Math.max(0,landTarget-manaOnly.length);
    const allocationKey=JSON.stringify([colors,rows,all.filter(hasSource).map(c=>[c.id,c._entry.uid,!!c._modeOnly]),available.map(c=>[c.id,c._entry.uid]),permitted,capacity,options.splashBasics??2]);
    const cached=allocationCache.get(allocationKey);
    if(cached){lands.push(...cached.lands.map(uid=>physical.find(c=>c._entry.uid===uid)));Object.assign(basics,cached.basics);indirect=cached.indirect;}
    const choices=()=>[...available.filter(c=>c.basic||!config.maxCopies||lands.filter(x=>x.full===c.full).length<config.maxCopies).map(c=>({card:c})),...permitted.map(color=>({color}))];
    const increment=(before,produced,weight)=>{
     const result={...before,_supplies:{}};for(const color of produced)result[color]=(result[color]||0)+weight(6);
     const mask=produced.reduce((n,color)=>n|1<<MANA.indexOf(color),0);
     for(const t of turns)result._supplies[t]=Object.fromEntries(masks.map(m=>[m,before._supplies[t][m]+(m&mask?weight(t):0)]));return result;
    };
    const after=(choice,before)=>{
     const fetch=lands.some(c=>profile(c).mana.fetch);
     if(choice.card){const m=profile(choice.card).mana;if(!fetch&&!m.fetch)return increment(before,direct(choice.card),t=>m.tapped&&t===1?0:m.tapped&&t<=3?.8:1);
      return allocationCounts([...lands,choice.card],basics);}
     if(!fetch||basics[choice.color]>0)return increment(before,[choice.color],()=>1);
     return allocationCounts(lands,{...basics,[choice.color]:basics[choice.color]+1});
    };
    const commit=choice=>{if(choice.card){lands.push(choice.card);available=available.filter(c=>c!==choice.card);}else basics[choice.color]++;};
    if(!cached){
    const originalAvailable=[...available];
    const passes=all.some(hasSource)?2:1;
    for(let allocationPass=0;allocationPass<passes;allocationPass++){
    lands.length=0;for(const color of COLORS)basics[color]=0;available=[...originalAvailable];values.clear();
    // Bootstrap every demanded color equally, including primary colors. Multi-
    // pip tails can have zero marginal gain before their first required sources.
    for(const color of MANA.filter(c=>demand[c]>0)){
     const minimum=Math.max(options.splashBasics??2,...spells.map(c=>needs(c,colors,{},color)?.[color]||0));
     while(lands.length+sum(Object.values(basics))<capacity){const supplied=allocationCounts(lands,basics),extra=sum((indirect[6]||indirect[turns.at(-1)]||[]).map(unit=>unit[color]||0));if(supplied[color]+extra>=minimum)break;
      const best=choices().map(choice=>({choice,counts:after(choice,supplied)})).filter(x=>x.counts[color]>supplied[color]).sort((a,b)=>utility(b.counts)-utility(a.counts))[0];
      if(!best)break;commit(best.choice);
     }
    }
    while(lands.length+sum(Object.values(basics))<capacity){const supplied=allocationCounts(lands,basics),best=choices().map(choice=>({choice,value:utility(after(choice,supplied))})).sort((a,b)=>b.value-a.value)[0];if(!best)break;commit(best.choice);}
    // Bounded coordinate ascent removes greedy artifacts in the added basics.
    for(let pass=0;pass<capacity*Math.max(1,permitted.length);pass++){
     const before=utility(allocationCounts(lands,basics));let best=null;
     for(const from of permitted.filter(c=>basics[c]>0))for(const to of permitted.filter(c=>c!==from)){
      const candidate={...basics,[from]:basics[from]-1,[to]:basics[to]+1},value=utility(allocationCounts(lands,candidate));
      if(value>before+1e-9&&(!best||value>best.value+1e-9))best={candidate,value};
     }
     if(!best)break;Object.assign(basics,best.candidate);
    }
    if(allocationPass+1<passes){indirect=Object.fromEntries([...new Set([...turns,6])].map(t=>[t,sourceModel(all,lands,basics,t).units.filter(unit=>unit._spell)]));}
    }
    if(allocationCache.size>2000)allocationCache.clear();allocationCache.set(allocationKey,{lands:lands.map(c=>c._entry.uid),basics:{...basics},indirect});
    }
    const chooseBasic=()=>permitted.map(color=>({color,value:utility(allocationCounts(lands,{...basics,[color]:basics[color]+1}))})).sort((a,b)=>b.value-a.value)[0]?.color;
    return {lands,basics,demand,permitted,chooseBasic};
   }
   // Reject and refill to a fixed point. A removed card cannot remain a source,
   // reduction resource, curve play or synergy support in the final objective.
   choose();let allocation;
   for(let pass=0;pass<=candidates.length;pass++){
    allocation=allocate();const all=[...spells,...manaOnly],models=new Map(),bad=[];
    for(const c of spells){const t=turn(c,spells,colors)+(!fits(c,lane)?2:0),key=Math.ceil(t);if(!models.has(key))models.set(key,sourceModel(all,allocation.lands,allocation.basics,key));
     const m=models.get(key),p=castability(c,colors,m,t),n=needs(c,colors,m.sources,splash),off=!fits(c,lane);
     const required=c.mv===discount(profile(c).symbols,colors)&&!profile(c).variable?0:Math.ceil(turn(c,spells,colors));
     if(!n||p===0||off&&(p<.65||Object.entries(n).some(([color,pips])=>color===splash&&pips>1))||
        required>0&&castability(c,colors,m,t,required)===0)bad.push(c);
    }
    if(!bad.length)break;
    for(const c of bad)rejected.add(c._entry.uid);
    spells=spells.filter(c=>!rejected.has(c._entry.uid));choose();
   }
   allocation=allocate();const {lands,basics,demand,permitted}=allocation;
   const missingSpells=Math.max(0,spellTarget-spells.length),manaErrors=[];
   if(remaining===0&&freeBasics.length){let fill=target-spells.length-manaOnly.length-lands.length-sum(Object.values(basics));
    while(fill>0&&permitted.length){const color=allocation.chooseBasic();basics[color]++;fill--;}
   }
   if(remaining===0&&!freeBasics.length){
    const used=new Set([...spells,...manaOnly,...lands].map(c=>c._entry.uid));
    for(const c of physical.filter(c=>!used.has(c._entry.uid)).sort((a,b)=>Number(fits(b,colors))-Number(fits(a,colors))||rating(b)-rating(a)||stable(a._entry,b._entry))){
     if(spells.length+manaOnly.length+lands.length>=target)break;
     if(!c.basic&&config.maxCopies&&[...spells,...lands,...manaOnly].filter(x=>x.full===c.full).length>=config.maxCopies)continue;
     (c.land?lands:spells).push(c);manaErrors.push({id:c.id,reason:'Ripiego per completare il main senza basi aggiungibili: mana o piano insufficienti.'});
    }
   }
   const all=[...spells,...manaOnly],model=sourceModel(all,lands,basics),timed=new Map(),manaEstimates=[];let score=0,manaPenalty=0,creatures=0,early=0,answers=0;
   for(const c of spells){const costTurn=turn(c,spells,colors),t=costTurn,key=Math.ceil(t);if(!timed.has(key))timed.set(key,sourceModel(all,lands,basics,key));
    const m=timed.get(key),colored=castability(c,colors,m,t),ownUid=c._entry.uid;
    const requiredSources=c.mv===discount(profile(c).symbols,colors)&&!profile(c).variable?0:Math.ceil(costTurn);
    const mana=castability(c,colors,m,t,requiredSources);
    manaEstimates.push({id:c.id,uid:c._entry.uid,turn:t,...(profile(c).castMode?.suspendTurns?{impactTurn:impactTurn(c,spells,colors)}:{}),latestTurn:t+(!fits(c,lane)?2:0),requiredSources,probability:mana});
    const ownUse=(m.uses[c.id]||[]).find(u=>u.uid===ownUid),use=Math.max(ownUse?.cycling||0,ownUse?.alternativeLand||0);
    if(colored>0){if(c.creature){creatures+=1-use;if(impactTurn(c,spells,colors)<=3&&!profile(c).variable)early+=(1-use)*mana;}if(has(c,'interaction'))answers+=c.creature?.4:1;}
    const penalty=(1-mana)*(fits(c,lane)?1:1.8),syn=config.coverage.synergies?synergy(c,spells,futurePicks,lane,splash):{adjustment:0,option:0};manaPenalty+=penalty;
    score+=(colored?rating(c,lane):0)+(colored?tactical(c,style,spells,mana,colors)+(syn.adjustment+syn.option)*(style.synergy||1):0)-penalty;
   }
   const progress=clamp(1-remaining/Math.max(1,total),0,1),deficits={early:Math.max(0,spellTarget*(strategy==='aggro'?.38:strategy==='control'?.23:.3)-early),
    creatures:Math.max(0,spellTarget*(strategy==='control'?.52:.65)-creatures),interaction:Math.max(0,spellTarget*.16-answers)};
   const creatureHoles=Math.min(missingSpells,Math.ceil(deficits.creatures)),answerHoles=Math.min(missingSpells-creatureHoles,Math.ceil(deficits.interaction));
   score+=replacement('creature',lane,remaining,creatureHoles)+replacement('interaction',lane,remaining,answerHoles)+replacement('spell',lane,remaining,missingSpells-creatureHoles-answerHoles);
   score+=spells.length*progress*.65;score-=progress*(deficits.early*.14+deficits.creatures*.08+deficits.interaction*.12+missingSpells*.25);
   const used=new Set([...all,...lands].map(c=>c._entry.uid)),excluded=physical.filter(c=>!used.has(c._entry.uid));
   const sideboard=match==='BO3'?excluded.filter(c=>has(c,'sideboard')&&fits(c,lane)).map(c=>c._entry):[];
   return {lane,colors:colors.join(''),splash,spells:all.map(c=>c._entry),manaOnly:manaOnly.map(c=>c._entry),lands:lands.map(c=>c._entry),basics,
    excluded:excluded.map(c=>c._entry),sideboard,holes:{spells:missingSpells,lands:Math.max(0,landTarget-lands.length-manaOnly.length-sum(Object.values(basics)))},
    targetSize:target,slots:all.length+lands.length+sum(Object.values(basics)),score,deficits,manaPenalty,manaErrors,
    sources:model.sources,sourceTurn:6,alternativeUses:model.uses,manaEstimates,match,
    assumptions:['Ricerca limitata per piani, fonti indirette frazionarie, lancio ipergeometrico senza mulligan; vincoli di pagamento approssimati.',
     'Costi ridotti stimati con prudenza; accesso allo splash ammesso fino a due turni dopo, ma il punteggio paga il rischio al turno nominale. Attese di riempimento con fattore prudenziale 0,35. Carte solo fixing non sono minacce.',
     ...(match==='unknown'?['Contesto match sconosciuto: nessun valore di sideboarding.']:[])]};
  }
  function bestBuild(pool,lane,strategy,options={}){
   const alternate=pool.some(e=>{const m=profile(byId[e.id]).mana;return m.cycling.length||m.alternativeLand&&!m.alternativeLand.restricted;});
   let best=build(pool,lane,strategy,options);
   if(alternate){const mode=build(pool,lane,strategy,{...options,sourceModes:1});if(mode.score>best.score+.05)best=mode;}
   const off=pool.map(e=>byId[e.id]).filter(c=>!c.land&&!fits(c,lane)&&rating(c)>=3.5);
   // The allocator now optimizes the basic split; the old fixed 2/3-basic grid
   // is redundant. Do not search colors for spells this policy cannot splash.
   const colors=[...new Set(off.flatMap(c=>c.colors.filter(x=>!lane.includes(x))))].filter(color=>off.some(c=>canSplash(c,lane,color))).filter(color=>pool.some(e=>{
    const c=byId[e.id];return freeBasics.includes(color)||direct(c).includes(color)||profile(c).mana.alternativeLand?.colors.includes(color)||profile(c).mana.fetch&&freeBasics.includes(color)||profile(c).mana.cycling.some(cy=>cy.kind==='basic'||cy.type===TYPES[COLORS.indexOf(color)]);
   })).sort();
   for(const color of colors)for(const sourceModes of alternate?[0,1]:[0]){const candidate=build(pool,lane,strategy,{...options,splash:color,sourceModes});if(candidate.score>best.score+.05)best=candidate;}
   return best;
  }
  function finalBuild(pool,strategy='adaptive',options={}){
   const lanes=options.target?[options.target]:Object.keys(format.archetypes).sort();
   return lanes.map(lane=>bestBuild(pool,lane,strategy,{...options,remaining:0})).sort((a,b)=>b.score-a.score||compare(a.lane,b.lane))[0];
  }
  function observe(bot,pack,round,pick){
   bot.memory??={sides:{},observations:{},packets:{},demand:Object.fromEntries(COLORS.map(c=>[c,0]))};
   const memory=bot.memory,key=[round,pick,pack.packetId].join(':');if(memory.observations[key])return;
   memory.observations[key]=true;const direction=String(format.directions[round-1]),side=memory.sides[direction]??={values:Object.fromEntries(COLORS.map(c=>[c,0])),count:0};
   const previous=memory.packets[pack.packetId],now=new Set(pack.cards.map(e=>e.uid));
   if(previous)for(const entry of previous)if(!now.has(entry.uid)){const c=byId[entry.id];for(const color of c.colors)memory.demand[color]+=Math.max(0,rating(c)-2.5)/Math.max(1,c.colors.length);}
   // The opener has no upstream signal. Its return informs demand
   // but does not increase the number of independent packs observed.
   side.packets??={};
   if(!Object.hasOwn(side.packets,pack.packetId)){
    side.packets[pack.packetId]=true;
    if(pick>1)side.count++;
   }
   if(pick>1){
    for(const color of COLORS){
     const actual=sum(pack.cards.map(e=>byId[e.id]).filter(c=>!c.land&&c.colors.includes(color)).map(c=>Math.max(0,rating(c)-2.3)));
     const expected=sum(active.filter(c=>!c.land&&c.colors.includes(color)).map(c=>frequency(c)*Math.max(0,rating(c)-2.3)))*pack.cards.length/Math.max(1,Math.sqrt(pick));
     const confidence=Math.min(1,(pick-1)/Math.max(2,format.seats-1)),wheel=previous?1.25:1;
     side.values[color]=clamp(side.values[color]*.88+(actual-expected)*confidence*wheel,-5,5);
    }
   }
  }
  function context(bot,round,options={}){
   const direction=String(format.directions[round-1]),side=bot.memory?.sides[direction],sig=side?.values||{},style=STYLES[bot.strategy]||STYLES.adaptive;
   const lanes=bot.target?[bot.target]:[...new Set([...Object.keys(format.archetypes),...(bot.pool.length<total*(.28+(style.open||0))?COLORS:[])])].sort();
   const remaining=Math.max(0,total-bot.pool.length),plans=lanes.map(lane=>{
    const deck=bestBuild(bot.pool,lane,bot.strategy,{...options,remaining}),signal=sum([...lane].map(c=>sig[c]||0))/Math.max(1,lane.length);
    const confidence=side?Math.min(1,side.count/4):0;
    const signalValue=signal*(style.signals??.45)*confidence*.2;
    return {lane,deck,signalValue,value:deck.score+signalValue};
   }).sort((a,b)=>b.value-a.value||compare(a.lane,b.lane));
   return {pool:bot.pool.map(e=>byId[e.id]),sig,plans,lane:plans[0].lane,remaining,confidence:side?Math.min(1,side.count/4):0};
  }
  function phase(bot,ctx){const progress=bot.pool.length/total,style=STYLES[bot.strategy]||STYLES.adaptive;return progress>.7?3:progress>.35+(style.open||0)&&ctx.confidence>.3?2:progress>.12?1:0;}
  function rank(bot,pack,round,pick,random,transition=true,options={}){
   // Compare both configurations at the same horizon, excluding this pick.
   options={...options,futurePicks:options.futurePicks??Math.max(0,total-bot.pool.length-1)};
   const direction=String(format.directions[round-1]),side=bot.memory?.sides[direction];
   const ctx=bot.strategy==='power'?{lane:bot.lane||'libero',remaining:Math.max(0,total-bot.pool.length),confidence:side?Math.min(1,side.count/4):0,plans:[]}:context(bot,round,options),style=STYLES[bot.strategy]||STYLES.adaptive,before=ctx.plans[0];
   const opening=bot.pool.length===0;
   const scores=pack.map(entry=>{
    const c=byId[entry.id];if(!profile(c)||!Number.isFinite(rating(c)))throw Error('Carta senza profilo/voto v4: '+entry.id);
    if(bot.strategy==='power')return {entry,card:c,score:rating(c),lane:ctx.lane,playable:!c.land,components:{potenza:rating(c)},reasons:['Profilo di confronto sulla sola qualità individuale.',qualityReason(c)],signature:'power|'+c.id};
    const candidatePlans=opening?ctx.plans.filter(p=>fits(c,p.lane)):ctx.plans.slice(0,style.open?3:2);
    // A genuinely new color must be allowed to challenge the current shortlist.
    if(!bot.target&&!opening){const challenger=ctx.plans.find(p=>fits(c,p.lane)&&!candidatePlans.includes(p));if(challenger)candidatePlans.push(challenger);}
    const evaluated=(candidatePlans.length?candidatePlans:ctx.plans.slice(0,1)).map(plan=>{
     const alternateMana=profile(c).mana.cycling.length||profile(c).mana.alternativeLand;
     // An excluded off-plan spell below the splash threshold, with no land
     // mode, cannot alter any configuration. Reuse that exact prior main.
     const irrelevant=!c.land&&!fits(c,plan.lane)&&rating(c)<3.5&&!alternateMana;
     const retain=deck=>({...deck,excluded:[...deck.excluded,entry],
      sideboard:deck.match==='BO3'&&has(c,'sideboard')&&fits(c,deck.lane)?[...deck.sideboard,entry]:deck.sideboard});
     let after=irrelevant?retain(plan.deck):bestBuild([...bot.pool,entry],plan.lane,bot.strategy,{...options,remaining:ctx.remaining});
     // Adding a card permits retaining every previous configuration.
     if(after.score<plan.deck.score)after=retain(plan.deck);
     const used=[...after.spells,...after.lands].some(e=>e.uid===entry.uid),delta=after.score+plan.signalValue-before.value;
     const signal=used?sum(c.colors.map(color=>ctx.sig[color]||0))/Math.max(1,c.colors.length)*(style.signals??.45)*ctx.confidence*.08:0;
     const replaces=plan.deck.spells.filter(e=>!after.spells.some(x=>x.uid===e.uid));
     const pivot=plan.lane!==before.lane&&after.score+plan.signalValue>before.value+1e-9?{from:before.lane,to:plan.lane,out:before.deck.spells.filter(e=>!after.spells.some(x=>x.uid===e.uid)).map(e=>e.id)}:null;
     const active=plan.lane===before.lane||!!pivot;
     const own=after.spells.filter(e=>!after.manaOnly.some(m=>m.uid===e.uid)).map(e=>({...byId[e.id],_entry:e}));
     const selected=own.find(x=>x._entry.uid===entry.uid);
     const support=selected?synergy(selected,own,options.futurePicks,plan.lane,after.splash):{adjustment:0,option:0};
     const components={mazzo:delta,segnali:signal,ancora:bot.anchor&&style.anchor&&after.spells.some(e=>e.id===bot.anchor)?style.anchor:0};
     let side=0;if(!used&&after.match==='BO3'&&after.sideboard.some(e=>e.uid===entry.uid)&&before.deck.holes.spells===0)side=.12;
     components.sideboard=side;
     let denial=0;if(style.denial&&!used&&ctx.remaining<total*.35&&rating(c)>=3.5&&Object.values(before.deck.deficits).every(x=>x<2)){
      const demand=Math.max(0,...c.colors.map(color=>bot.memory?.demand[color]||0));denial=Math.min(.15,demand*.01);}
     components.negazione=denial;
     const reasons=[!active?'Conserva una carta per il piano alternativo '+plan.lane+'; il main corrente resta '+before.lane+'.':used?(replaces.length?'Migliora uno slot del main provvisorio.':'Copre un posto ancora disponibile nel mazzo.'):'Non migliora il main in questa configurazione.',
      pivot?'Cambio di piano da '+pivot.from+' a '+pivot.to+'.':'',
      after.deficits.early<plan.deck.deficits.early?'Aumenta le giocate iniziali affidabili.':'',
      after.splash?'Lo splash è confrontato con basi e consistenza dei colori principali.':'',
      after.manaOnly.some(e=>e.uid===entry.uid)?'Usata soltanto come fixing: il corpo non conta fra le minacce.':'',
      config.coverage.synergies?'Sinergie stimate rispetto alla densità di riferimento.':'Sinergie contestuali disattivate uniformemente: copertura incompleta.',
      side?'Riserva di sideboard, senza rinunciare al completamento del main.':''].filter(Boolean);
     return {entry,card:c,score:sum(Object.values(components)),components,lane:active?plan.lane:before.lane,evaluatedLane:plan.lane,playable:active&&used,
      deck:active?after:retain(before.deck),replaces:active?replaces.map(e=>e.id):[],pivot,
      optionGain:Math.max(0,after.score-plan.deck.score),afterPlanValue:after.score+plan.signalValue,
      synergy:support,reasons,signature:[c.id,plan.lane,used,after.manaOnly.some(e=>e.uid===entry.uid),profile(c).roles.slice().sort().join(','),after.holes.spells>0,after.manaErrors.length>0].join('|')};
    }).sort((a,b)=>b.score-a.score||compare(a.evaluatedLane,b.evaluatedLane));
    const best=evaluated[0],remaining=Math.max(0,ctx.remaining-1),temperature=.5+2*remaining/Math.max(1,total);
    const realizedValue=Math.max(before.value,best.afterPlanValue);
    const alternatives=evaluated.filter(p=>p.evaluatedLane!==best.lane&&p.optionGain>0).map(p=>({...p,weight:Math.exp(-Math.max(0,realizedValue-p.afterPlanValue)/temperature)}));
    const option=Math.min(.35,sum(alternatives.map(p=>p.optionGain*p.weight))*.25*(1+(style.open||0))*remaining/Math.max(1,total));
    best.components.opzioni=option;best.score+=option;
    if(option>0)best.reasons.push('Mantiene aperto il piano alternativo '+alternatives.sort((a,b)=>b.optionGain*b.weight-a.optionGain*a.weight)[0].evaluatedLane+', con valore limitato alle pick restanti.');
    // With no owned cards, a hypothetical 40-card build is not evidence of a
    // color commitment or a curve deficit. Start from the Limited grade and
    // let actual owned cards progressively replace that prior. The prior is
    // exhausted after one pack; mana, signals and construction then govern.
    const initialWeight=(!bot.target||fits(c,bot.target))?Math.max(0,1-bot.pool.length/Math.max(1,format.packSize))/(1+bot.pool.length):0;
    best.contextScore=best.score;
    if(initialWeight>0){
     best.initialQuality={utility:rating(c),weight:initialWeight};
     best.components.qualitaIniziale=initialWeight*(best.initialQuality.utility-best.components.mazzo);
     best.score+=best.components.qualitaIniziale;
     best.reasons.push('Voto iniziale globale '+best.initialQuality.utility.toFixed(2)+'/5, peso '+(100*initialWeight).toFixed(1)+'%. Il contributo si esaurisce nella prima busta.');
    }
    best.reasons.push(qualityReason(c,best.evaluatedLane));
    return best;
   }).sort(scoreOrder);
   if(style.denial&&scores.some(s=>s.playable&&s.components.mazzo>1e-6||s.components.sideboard>0||s.components.opzioni>0)){
    for(const s of scores){
     const bonus=s.components.negazione;
     if(!bonus)continue;
     s.score-=bonus;
     s.contextScore-=bonus;
     s.components.negazione=0;
    }
    scores.sort(scoreOrder);
   }else if(style.denial){
    for(const s of scores)if(s.components.negazione)s.reasons.push('Negazione incerta dedotta dal wheel, con beneficio limitato.');
   }
   if(transition)bot.phase=phase(bot,ctx);
   return {scores,ctx};
  }
  function take(bot,pack,round,pick,random,options={}){
   observe(bot,pack,round,pick);const prior=bot.pool.map(e=>({...e})),{scores,ctx}=rank(bot,pack.cards,round,pick,random,true,options),best=scores[0];
   const close=options.deterministic?[best]:scores.filter(s=>s.signature===best.signature&&s.score>=best.score-.04);
   const selected=close[Math.floor(random()*close.length)];
   bot.lane=selected.lane;bot.pool.push(selected.entry);if(!bot.anchor&&!selected.card.land&&rating(selected.card)>=4)bot.anchor=selected.entry.id;
   bot.memory.packets[pack.packetId]=pack.cards.filter(e=>e.uid!==selected.entry.uid).map(e=>({...e}));
   bot.log.push({round,pick,packetId:pack.packetId,id:selected.entry.id,uid:selected.entry.uid,phase:['esplora','orienta','consolida','completa'][bot.phase],lane:bot.lane,
    score:selected.score,components:selected.components,quality:quality(selected.card,selected.evaluatedLane),initialQuality:selected.initialQuality,observed:pack.cards.map(e=>e.id),poolBefore:prior,bestId:best.entry.id,randomized:selected!==best,
    reasons:selected.reasons,replaces:selected.replaces||[],pivot:selected.pivot||null,gaps:config.gaps,deck:selected.deck||null,
    alternatives:scores.slice(0,3).map(s=>({id:s.entry.id,score:s.score,lane:s.lane,reasons:s.reasons,replaces:s.replaces||[]}))});
   return selected.entry;
  }
  function takeGroup(bot,pack,round,pick,count,random,options={}){
   if(count<=1)return [take(bot,pack,round,pick,random,options)];
   // The other cards selected from this packet are evaluated explicitly.
   options={...options,futurePicks:Math.max(0,total-bot.pool.length-Math.min(count,pack.cards.length))};
   observe(bot,pack,round,pick);
   // Bounded beam, evaluating combinations on cloned own state. No observation
   // is counted twice; only the final committed choices reach the real bot.
   const initial=rank(bot,pack.cards,round,pick,random,false,options),first=initial.scores.slice(0,4);let best=null;
   for(const candidate of first){const clone=JSON.parse(JSON.stringify({...bot,log:[]}));
    const left={packetId:pack.packetId,cards:[...pack.cards]};let value=0;const selected=[];
    for(let n=0;n<Math.min(count,pack.cards.length);n++){
     const scored=n===0?initial.scores:rank(clone,left.cards,round,pick,random,false,options).scores;
     const choice=n===0?scored.find(s=>s.entry.uid===candidate.entry.uid):scored[0];value+=choice.score;
     clone.pool.push(choice.entry);clone.lane=choice.lane;if(!clone.anchor&&!choice.card.land&&rating(choice.card)>=4)clone.anchor=choice.entry.id;selected.push(choice.entry);left.cards=left.cards.filter(e=>e.uid!==choice.entry.uid);
    }
    if(!best||value>best.value)best={selected,value};
   }
   const result=[];for(const selected of best.selected){
    // Reuse normal logging, but restrict selection to the jointly selected card.
    observe(bot,pack,round,pick);const ranked=result.length===0?initial:rank(bot,pack.cards,round,pick,random,false,options),ranking=ranked.scores,scored=ranking.find(s=>s.entry.uid===selected.uid);
    const prior=bot.pool.map(e=>({...e}));bot.phase=phase(bot,ranked.ctx);bot.pool.push(selected);bot.lane=scored.lane;if(!bot.anchor&&!scored.card.land&&rating(scored.card)>=4)bot.anchor=selected.id;
    bot.log.push({round,pick,packetId:pack.packetId,id:selected.id,uid:selected.uid,phase:['esplora','orienta','consolida','completa'][bot.phase],lane:bot.lane,components:scored.components,score:scored.score,
     quality:quality(scored.card,scored.evaluatedLane),initialQuality:scored.initialQuality,poolBefore:prior,bestId:ranking[0].entry.id,randomized:false,joint:true,reasons:[...scored.reasons,'Combinazione valutata con ricerca limitata nella stessa busta.'],replaces:scored.replaces||[],pivot:scored.pivot||null,deck:scored.deck||null,gaps:config.gaps,
     observed:pack.cards.map(e=>e.id),alternatives:ranking.slice(0,3).map(s=>({id:s.entry.id,score:s.score}))});
    pack.cards=pack.cards.filter(e=>e.uid!==selected.uid);result.push(selected);
   }
   bot.memory.packets[pack.packetId]=pack.cards.map(e=>({...e}));return result;
  }
  const api={byId,rating,quality,frequency,profile,needs,fits,turn,probability,chance,sourceModel,castability,synergy,build,bestBuild,finalBuild,observe,context,rank,take,takeGroup,
   assumptions:{frequency:'Marginali della ricetta; dipendenze ed esclusioni approssimate soltanto per le attese, non per generare buste.'}};
  // A match cohort owns its caches. Switching BO1/BO3 must never reuse values
  // normalized on another population, including in worker final-deck review.
  for(const [name,index] of Object.entries({build:3,bestBuild:3,finalBuild:2,context:2,rank:6,take:5,takeGroup:6,quality:2})){
   const operation=api[name];api[name]=(...args)=>{
    const mode=args[index]?.match??matchMode;
    if(mode!==matchMode){if(!matchEvaluators.has(mode))matchEvaluators.set(mode,create(format,mode));return matchEvaluators.get(mode)[name](...args);}
    return operation(...args);
   };
  }
  return api;
 }
 const api={create,STYLES};if(typeof module!=='undefined')module.exports=api;else root.DraftPolicy=api;
})(globalThis);
