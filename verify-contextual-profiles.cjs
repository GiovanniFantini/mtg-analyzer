'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const E = require('./draft-engine.js');
let events = 0, modes = 0, delays = 0;
for (const {manifest} of require('./expansions.json')) {
  const {id,code} = require('./'+manifest);
  const dir = './dist/sets/'+id+'/';
  const runtime = require(dir+'data/runtime.json');
  if (!runtime.availability.draftTable.available) continue;
  const html = fs.readFileSync(dir+runtime.routes['draft-engine'],'utf8');
  const root = JSON.parse(html.match(/<script id="draft-data" type="application\/json">([\s\S]*?)<\/script>/)[1]);
  for (const [event,format] of Object.entries(root.formats || {draft:root})) {
    const policy = format.botPolicy;
    assert.ok(policy.available,code+'/'+event);
    assert.equal(policy.defaultEngineVersion,4);
    assert.equal(policy.coverage.active,policy.coverage.minimum);
    const evaluator = E.createEvaluator(format,4);
    const configs = runtime.eventCoverage[event].bots.seatStrategies.map(strategy=>({
      strategy,target:strategy==='force'?Object.keys(format.archetypes)[0]:null
    }));
    const record = E.createSession(format,'context-'+code,configs).export();
    assert.equal(record.engineVersion,4);
    assert.throws(()=>E.createReplaySession(format,{...record,algorithmRevision:'unknown'}));
    for (const revision of policy.compatibleAlgorithms || []) {
      const previous = {...record,algorithmRevision:revision};
      E.createReplaySession(format,previous);
      assert.throws(()=>E.createReplaySession(format,{...previous,policyRevision:'other'}));
    }
    for (const card of format.cards) {
      const mode = policy.profiles[card.id]?.castMode;
      if (!mode) continue;
      modes++;
      assert.ok(!policy.compatibleAlgorithms.includes(policy.algorithmRevision));
      const evaluated = evaluator.byId[card.id];
      assert.notEqual(evaluated,card);
      assert.equal(evaluated.mv,mode.mv);
      assert.deepEqual(evaluated.colors,mode.colors);
      assert.ok(card.cost.includes('//') || mode.suspendTurns);
      assert.ok(!evaluated.cost.includes('//'));
      if (mode.suspendTurns) {
        delays++;
        const lane = Object.keys(format.archetypes).find(pair=>mode.colors.every(c=>pair.includes(c)));
        const deck = evaluator.build([{id:card.id,uid:0}],lane,'signals');
        const estimate = deck.manaEstimates.find(m=>m.id===card.id);
        assert.equal(estimate.turn,mode.mv);
        assert.equal(estimate.impactTurn,mode.mv+mode.suspendTurns);
      }
    }
    events++;
  }
}
assert.ok(events && modes && delays);
console.log({events,modes,delays});
