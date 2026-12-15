'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const E = require('./draft-engine.js');
const {fixture} = require('./tests/draft-policy-fixture.cjs');
for (const symbols of [['B'],['B','B']]) {
  const f = fixture();
  Object.assign(f.cards.find(c=>c.id==='enabler'),{score:4,colors:['B'],cost:symbols.map(()=>'{B}').join('')});
  f.botPolicy.profiles.enabler.symbols = symbols;
  const ev = E.createEvaluator(f,4);
  const c = ev.byId.payoff;
  assert.equal(ev.synergy(c,[c],8,'WU','B').option>0,symbols.length===1);
}
for (const picksPerTurn of [1,2]) {
  const f = fixture();
  f.picksPerTurn = picksPerTurn;
  const ev = E.createEvaluator(f,4);
  const c = ev.byId.payoff;
  assert.equal(ev.synergy(c,[c],8,'UR').option,0);
  assert.ok(ev.synergy(c,[c],8,'WU').option>0);
  const bot = E.botState('signals');
  bot.target = 'WU';
  bot.pool = Array.from({length:f.rounds*f.packSize-1},(_,uid)=>({uid,id:'red-base'}));
  const last = ev.rank(bot,[{id:'payoff',uid:100}],3,14,E.rng('last'),false).scores[0];
  assert.ok(last.playable);
  assert.equal(last.synergy.option,0);
  if (picksPerTurn===2) {
    bot.pool.pop();
    const cards = [{id:'payoff',uid:100},{id:'enabler',uid:101}];
    ev.observe(bot,{packetId:'last',cards},3,7);
    const expected = ev.rank(bot,cards,3,7,E.rng('last'),false,{futurePicks:0}).scores;
    ev.takeGroup(bot,{packetId:'last',cards},3,7,2,E.rng('last'));
    assert.equal(bot.log[0].score,expected.find(s=>s.entry.uid===bot.log[0].uid).score);
    assert.equal(bot.log.length,2);
  }
}
let events = 0, axes = 0, pairs = 0;
for (const {manifest} of require('./expansions.json')) {
  const {id,code} = require('./'+manifest);
  const dir = './dist/sets/'+id+'/';
  const runtime = require(dir+'data/runtime.json');
  if (!runtime.availability.draftTable.available) continue;
  const html = fs.readFileSync(dir+runtime.routes['draft-engine'],'utf8');
  const root = JSON.parse(html.match(/<script id="draft-data" type="application\/json">([\s\S]*?)<\/script>/)[1]);
  for (const [event,format] of Object.entries(root.formats || {draft:root})) {
    const policy = format.botPolicy;
    assert.equal(policy.defaultEngineVersion,4);
    assert.equal(policy.coverage.synergies,true,code+'/'+event);
    const ev = E.createEvaluator(format,4);
    const cards = Object.keys(policy.profiles).map(id=>ev.byId[id]).filter(c=>!c.land);
    assert.ok(policy.relations.length);
    events++;
    for (const {id:axis} of policy.relations) {
      const sources = cards.filter(c=>ev.profile(c).synergy.enablers[axis]);
      const rewards = cards.filter(c=>ev.profile(c).synergy.payoffs[axis]);
      const lanes = Object.entries(policy.coverage.plans).filter(([,v])=>v.relations.includes(axis)).map(([k])=>k);
      const seen = new Set();
      for (const c of rewards) for (const x of sources) {
        if (c.name===x.name) continue;
        const compatible = Object.keys(policy.coverage.plans).filter(lane=>ev.fits(c,lane)&&ev.fits(x,lane));
        if (!compatible.length) continue;
        assert.ok(compatible.every(lane=>lanes.includes(lane)),code+'/'+axis+'/'+c.name+'/'+x.name);
        const key = JSON.stringify([c.name,x.name]);
        if (seen.has(key)) continue;
        seen.add(key);
        const alone = ev.synergy(c,[c],0);
        const together = ev.synergy(c,[c,x],0);
        assert.equal(together.option,0);
        assert.ok(together.adjustment>alone.adjustment,code+'/'+axis+'/'+key);
        assert.deepEqual(together,ev.synergy(c,[x,c],0));
      }
      assert.ok(seen.size,code+'/'+axis);
      axes++;
      pairs+=seen.size;
      console.log(code,event,axis,seen.size);
    }
  }
}
assert.ok(events);
console.log({events,axes,pairs});
