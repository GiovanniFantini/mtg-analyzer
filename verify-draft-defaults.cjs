'use strict';
const assert = require('node:assert/strict');
const E = require('./draft-engine.js');
const {fixture} = require('./tests/draft-policy-fixture.cjs');
{
  const variants=[['2','R/G','R'],['2','R','R/G']].map(symbols=>{
    const f=fixture();
    Object.assign(f.cards.find(c=>c.id==='red'),{colors:['R','G'],cost:symbols.map(s=>'{'+s+'}').join('')});
    f.botPolicy.profiles.red.symbols=symbols;
    const pool=['early','early','early','early','red'].map((id,uid)=>({id,uid}));
    const deck=E.createEvaluator(f,4).bestBuild(pool,'WG','adaptive',{remaining:0});
    assert.ok(deck.spells.some(c=>c.id==='red'));
    return deck.basics;
  });
  assert.deepEqual(...variants);
}
{
  const f=fixture();
  f.botPolicy.profiles['basic-cycler'].mana.cycling[0].cost='{5}';
  const ev=E.createEvaluator(f,4);
  const support=ids=>ev.sourceModel(ids.map(id=>ev.byId[id]),[],{W:14,R:1},4).uses.cycler[0].cycling;
  assert.ok(support(['cycler'])>0);
  assert.equal(support(['cycler','basic-cycler']),support(['cycler']));
  assert.equal(support(['cycler','cycler']),support(['cycler'])/2);
}
{
  const f=fixture(),p=f.botPolicy.profiles;
  f.botPolicy.allowedBasics=['W'];
  Object.assign(f.cards.find(c=>c.id==='red'),{colors:[],cost:'{1}',mv:1});
  p.red.symbols=['1'];
  Object.assign(f.cards.find(c=>c.id==='red-base'),{basic:false,score:2});
  p['red-base'].mana={abilities:[],subtypes:[],cycling:[],fetch:{kind:'basic',cost:['T'],readyTurn:2,tapped:true,restricted:false}};
  const ev=E.createEvaluator(f,4);
  const deck=ev.build([...Array.from({length:23},(_,uid)=>({id:'red',uid})),{id:'red-base',uid:23}],'W','adaptive',{remaining:0});
  assert.equal(deck.basics.W,17);
  assert.equal(deck.spells[0].id,'red');
}
{
  const f=fixture(),bot=E.botState('force','WU');
  bot.pool=['early','reducer','variable'].map((id,uid)=>({id,uid}));
  const candidate={id:'basic-cycler',uid:4};
  f.botPolicy.profiles[candidate.id].roles.push('sideboard');
  const ev=E.createEvaluator(f,4);
  const {deck}=ev.rank(bot,[candidate],2,1,E.rng('retain'),false).scores[0];
  assert.deepEqual(deck.excluded,[candidate]);
  assert.deepEqual(deck.sideboard,[candidate]);
  assert.equal(deck.spells.length,3);
}
for(const saturation of [.5,0]){
  const f=fixture();
  Object.assign(f.botPolicy.relations[0],{threshold:0,saturation,referenceSupport:0,strength:1});
  f.botPolicy.profiles.enabler.synergy.enablers.life=.5;
  const ev=E.createEvaluator(f,4);
  const {payoff,enabler}=ev.byId;
  assert.equal(ev.synergy(payoff,[payoff]).adjustment,0);
  assert.equal(ev.synergy(payoff,[payoff,enabler]).adjustment,1);
}
for (const picksPerTurn of [1,2]) {
  const f = fixture();
  f.picksPerTurn = picksPerTurn;
  f.botPolicy.defaultEngineVersion = 4;
  const configs = Array.from({length:f.seats-1},()=>({strategy:'signals'}));
  assert.equal(E.createSession(f,'default',configs).engineVersion,4);
  for (const prior of [2,3]) {
    const saved = E.createSession(f,'previous',configs,prior).export();
    assert.equal(E.replay(f,saved).engineVersion,prior);
  }
  for (const invalid of [{strategy:'toString'},{strategy:'signals',target:'Z'},
                         {strategy:'force',target:'constructor'}]) {
    assert.throws(()=>E.createSession(f,'invalid',[invalid,...configs.slice(1)]),/configuration/);
  }
  const context = {utility:2,rate:50,games:150,adjustment:-1};
  const row = {utility:4,rate:55,games:800,reliability:.8,contexts:{WG:context,UBG:context}};
  f.botPolicy.empirical = {modes:{BO3:{cards:{early:row},event:'TradDraft'}}};
  const ev = E.createEvaluator(f,4);
  const {resource,consumer}=ev.byId;
  const rival={...consumer};
  const saturated=[consumer,rival,resource,resource,resource,resource];
  assert.equal(ev.synergy(consumer,saturated,6).option,0);
  assert.ok(ev.synergy(consumer,[consumer,rival,resource],6).option>0);
  const signals = E.botState('signals');
  for (const [packetId,pick] of [[6,1],[7,2],[8,3],[6,9],[7,10]]) {
    ev.observe(signals,{packetId,cards:[{id:'early',uid:packetId}]},1,pick);
  }
  assert.equal(ev.context(signals,1).confidence,.5);
  for (const lane of ['GW','WG','BGU','UGB']) {
    assert.equal(ev.rating(ev.byId.early,lane),2);
    assert.equal(ev.quality(ev.byId.early,lane).utility,2);
  }
  assert.equal(ev.rating(ev.byId.early,'WU'),4);
  const bot = E.botState('force','GW');
  const pack = {packetId:1,cards:[{uid:1,id:'early'}]};
  ev.take(bot,pack,1,1,E.rng('global'));
  assert.equal(bot.log[0].initialQuality.utility,4);
  assert.equal(bot.log[0].quality.utility,2);
}
{
  const f = fixture();
  const p = f.botPolicy.profiles;
  const add = (id,source,card,profile)=>{
    const base = f.cards.find(c=>c.id===source);
    f.cards.push({...base,id,name:id,full:id,...card});
    p[id] = {...structuredClone(p[source]),...profile};
  };
  const land = (id,abilities,fetch)=>add(id,'red-base',{basic:false,score:2},
    {mana:{abilities,cycling:[],subtypes:[],tapped:false,fetch}});
  land('direct-fetch',[{activation:'{T}',colors:['C'],restricted:false}],
    {kind:'basic',restricted:false,tapped:true,readyTurn:3,cost:['1','T']});
  for(const pip of ['W','C','2']){
    land('paid-'+pip,[{activation:'{T}',colors:['C'],restricted:false}],
      {kind:'basic',restricted:false,readyTurn:3,cost:pip==='W'?['W','W','T']:[pip,'T']});
  }
  land('no-direct',[],{kind:'basic',restricted:false,tapped:true,readyTurn:3,cost:['1','T']});
  add('white-pip','early',{mv:1,cost:'{W}'},{symbols:['W']});
  land('disabled',[],{kind:'basic',restricted:true,cost:['T'],readyTurn:1});
  land('typed',[{activation:'{T}',colors:['U'],restricted:false}]);
  p.typed.mana.subtypes=['Island'];
  add('searcher','early',{},{
    mana:{abilities:[],subtypes:[],cycling:[{kind:'subtype',type:'Island',cost:'{1}'}]}
  });
  land('filter',[{activation:'{1}, {T}',colors:['W'],restricted:false}]);
  land('mountain',[{activation:'{T}',colors:['R'],restricted:false}]);
  land('fetch',[],{kind:'basic',restricted:false});
  add('filter-spell','early',{},{
    mana:{abilities:[{activation:'{1}, {T}',colors:['U']}],cycling:[],subtypes:[]}
  });
  add('ww','early',{cost:'{W}{W}'},{symbols:['W','W']});
  add('seven','early',{mv:7,cost:'{7}',colors:[]},{symbols:['7']});
  add('free','early',{mv:0,cost:'{0}',colors:[]},{symbols:['0']});
  f.botPolicy.minDeckSize=8;
  const ev=E.createEvaluator(f,4);
  const {filter,fetch,ww}=ev.byId;
  for(const t of [1,2,3]){
    const model=ev.sourceModel([],[ev.byId['direct-fetch']],{W:1},t);
    assert.equal(model.base.C,1);
    assert.equal(model.sources.C,1);
    assert.equal(model.sources.W,t===3?1.8:1);
  }
  assert.equal(ev.sourceModel([],[filter],{},1).sources.W,0);
  const search=(pip,basics)=>ev.sourceModel([],[ev.byId['paid-'+pip]],basics,3).sources.R;
  assert.equal(search('W',{W:1,R:1}),1);
  assert.equal(search('W',{W:2,R:1}),2);
  assert.equal(search('C',{R:1}),1);
  assert.equal(search('C',{R:1,C:1}),2);
  assert.equal(search('2',{R:1}),1);
  assert.equal(search('2',{R:2}),3);
  for(const [id,t] of [['disabled',3],['direct-fetch',2],['paid-W',3]]){
    const units=ev.sourceModel([],[ev.byId[id]],{W:1},t).units;
    assert.ok(!units.some(u=>u._fetch));
  }
  const mixed=ev.sourceModel([ev.byId.searcher],[fetch,ev.byId.typed],{W:4},4);
  assert.ok(mixed.units.some(u=>u._fetch));
  assert.deepEqual(mixed.units.find(u=>u._spell)._physical,['U']);
  const one=ev.sourceModel([],[fetch,fetch],{W:1},2);
  assert.equal(ev.castability(ww,['W'],one,2,2),0);
  assert.equal(ev.castability(ww,['W'],ev.sourceModel([],[fetch,fetch],{W:2},2),2,2),1);
  assert.equal(ev.sourceModel([ev.byId['filter-spell']],[],{W:17},6).sources.U,0);
  const paid={activation:'{B}, {T}',colors:['U']}, free={activation:'{T}',colors:['U']};
  for(const order of [[paid,free],[free,paid]]){
    p['filter-spell'].mana.abilities=order;
    const alt=E.createEvaluator(f,4);
    assert.equal(alt.sourceModel([alt.byId['filter-spell']],[],{W:5},6).sources.U,.35);
  }
  Object.assign(f.cards.find(c=>c.id==='filter-spell'),{mv:2,cost:'{2/W}'});
  p['filter-spell'].symbols=['2/W'];
  const hybrid=E.createEvaluator(f,4);
  const production=(basics,t)=>hybrid.sourceModel([hybrid.byId['filter-spell']],[],basics,t).sources.U;
  assert.equal(production({W:5},2),.35);
  assert.equal(production({R:5},2),0);
  assert.equal(production({R:5},3),.35);
  const normal=fixture();
  normal.cards=f.cards;
  normal.botPolicy.profiles=p;
  const full=E.createEvaluator(normal,4);
  for(const id of ['direct-fetch','no-direct']){
    const test=E.createEvaluator({...f,botPolicy:{...f.botPolicy,minDeckSize:40}},4);
    const chances=(basics,t)=>test.castability(test.byId['white-pip'],['W'],
      test.sourceModel([],[test.byId[id]],basics,t),t,1);
    assert.ok(Math.abs(chances({W:1},3)-9/40)<1e-10);
    assert.ok(Math.abs(chances({W:1,R:1},4)-(10/40+10/40*9/39*30/38))<1e-10);
  }
  const searched=full.sourceModel([],[fetch,fetch,ev.byId.mountain],{W:1},2);
  const expected=8/40*(1-(32*31*30)/(39*38*37));
  assert.ok(Math.abs(full.castability(full.byId.early,['W'],searched,2,2)-expected)<1e-10);
  const deck=ev.build([{id:'seven',uid:1},{id:'free',uid:2}],'W','signals',{remaining:3});
  assert.deepEqual(deck.spells.map(c=>c.id),['free']);
  assert.equal(deck.manaEstimates[0].requiredSources,0);
  assert.equal(deck.manaEstimates[0].probability,1);
  f.collation={schemaVersion:1,groups:{front:['early'],extra:['blue']},partners:[['early','late']],
    recipe:[{op:'pair',id:'ab',branches:[{group:'front',weight:1}]},
            {op:'replace',id:'c',target:'ab',chance:1,branches:[{group:'extra',weight:1}]}]};
  const pair=E.createEvaluator(f,4);
  assert.deepEqual(['early','late','blue'].map(id=>pair.frequency(pair.byId[id])),[0,.5,.5]);
}
console.log('PASS: defaults, replay, invalid strategies, color order, mana limits and pair replacement.');
