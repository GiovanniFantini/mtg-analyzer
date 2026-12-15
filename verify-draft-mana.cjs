'use strict';
const assert = require('node:assert/strict');
const policy = require('./draft-policy.js');
const {fixture} = require('./tests/draft-policy-fixture.cjs');

const near = (a,b,label) => assert.ok(Math.abs(a-b)<1e-11, label+' '+a+' != '+b);
const colors = [...'WUBRG'];
function evaluator(size) {
  const f = fixture();
  f.botPolicy.minDeckSize = size;
  return policy.create(f);
}
function spell(ev, symbols) {
  const card = ev.byId.early;
  ev.profile(card).symbols = symbols;
  return card;
}
function choose(n,k) {
  if (k<0 || k>n) return 0;
  let value = 1;
  for (let i=1;i<=k;i++) value = value*(n-i+1)/i;
  return value;
}
// Independent closed forms, using combinations rather than a draw recurrence.
const ev = evaluator(40);
for (let k=0;k<=40;k++) for (let d=0;d<=20;d++) for (let pip=1;pip<=12;pip++) {
  let expected = 0;
  for (let hits=pip;hits<=d;hits++) expected+=choose(k,hits)*choose(40-k,d-hits);
  near(ev.probability(40,k,d,pip), expected/choose(40,d), 'hypergeometric');
}
const deck = ev.sourceModel([],[],{W:9,U:8});
const hybrid=spell(ev,['2/W']);
near(ev.castability(hybrid,colors,{units:[{W:1}]},1,2),7/40,'hybrid white T1');
near(ev.castability(hybrid,colors,{units:[{W:1}]},2,2),8/40,'hybrid white T2');
near(ev.castability(hybrid,colors,{units:[{U:2}]},1,1),0,'no second land on T1');
near(ev.castability(hybrid,colors,{units:[{W:1},{U:2}]},1,1),7/40,'colored on T1 regardless of excess lands');
near(ev.castability(hybrid,colors,{units:[{U:2}]},2,2),8*7/(40*39),'two generic');
near(ev.castability(hybrid,colors,{units:[{W:1},{U:2}]},2,2),
  8/40+(32/40)*(8*7)/(39*38),'union of payment options');
const variable=ev.byId.variable;
ev.profile(variable).symbols=['X','2/W'];
near(ev.castability(variable,colors,{units:[{W:1}]},4,4),0,'minimum for X');
near(ev.castability(spell(ev,['2/W','2/W']),colors,{units:[{W:1},{U:2}]},3,4),
  (9*8*7)/(40*39*38),'hybrid mixed payment');
near(ev.castability(spell(ev,['W']),colors,deck,1,1),1-choose(31,7)/choose(40,7),'single pip');
near(ev.castability(spell(ev,['W','U']),colors,deck,2,2),
  1-(choose(31,8)+choose(32,8)-choose(23,8))/choose(40,8),'two colors');

// Draw all hands of a small deck. Assign individual sources to pips by
// backtracking, without using masks, the evaluator or Hall constraints.
function exhaustive(cards,draws,pips,total) {
  function pays(sources,i) {
    if (i===pips.length) return true;
    return sources.some((source,j)=>pips[i].split('/').some(color=>source.includes(color)) &&
      pays(sources.filter((_,index)=>index!==j),i+1));
  }
  let valid=0, hands=0;
  const hand=[];
  function draw(from) {
    if(hand.length===draws) {
      hands++;
      const sources=hand.filter(Boolean);
      if(sources.length>=total && pays(sources,0)) valid++;
      return;
    }
    for(let i=from;i<=cards.length-(draws-hand.length);i++) {
      hand.push(cards[i]); draw(i+1); hand.pop();
    }
  }
  draw(0);
  return valid/hands;
}
const small=evaluator(13);
for (const lands of [['W','W','U','U','R','C'],['WU','UR','C','W','G','WUR'],['WU'],['W','W','W','R']]) {
  const cards=[...lands,...Array(13-lands.length).fill('')];
  const model={units:lands.map(s=>Object.fromEntries([...s].map(color=>[color,1])))};
  for (const pips of [[],['W'],['W','W'],['W','U'],['W/U','W/U'],['C','W/U'],['W','W/U','U/R'],['W/U','U/R','W/R']]) {
    for(let total=pips.length;total<=5;total++) {
      const t=Math.max(total,1),card=spell(small,pips);
      const expected=exhaustive(cards,t+6,pips,total);
      near(small.castability(card,colors,model,t,total),expected,JSON.stringify({lands,pips,total}));
    }
  }
}
const tapped=ev.byId['typed-dual'];
ev.profile(tapped).mana.tapped=true;
const unavailable=ev.sourceModel([],[tapped],{},1);
near(ev.castability(spell(ev,['1']),colors,unavailable,1,1),0,'tapped generic');
near(ev.castability(spell(ev,[]),colors,unavailable,1,0),1,'zero cost');
const cycle=ev.byId.cycler;
ev.profile(cycle).mana.cycling=[{kind:'basic',cost:'{W}'}];
near(ev.sourceModel([cycle],Array(16).fill(tapped),{R:1},2).uses.cycler[0].cycling,0,'tapped activation');
const mixed={units:[{W:1,U:1},{W:.5,U:.5}]};
near(ev.castability(spell(ev,['W','U']),colors,mixed,2,2),.5*choose(38,6)/choose(40,8),'fractional dual');
const self={...spell(ev,['1','W']),_entry:{uid:31}};
near(ev.castability(self,colors,{units:[{W:1},{U:1,_uid:31,_spell:true}]},2,2),0,'self payment');
console.log('PASS: independent hypergeometric tails and hand enumeration, generic, hybrid, dual, colorless, tapped, fractional and self sources.');
