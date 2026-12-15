'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const E = require('./draft-engine.js');

for (const {manifest} of require('./expansions.json')) {
  const {id,code} = require('./'+manifest);
  const dir = './dist/sets/'+id+'/';
  const runtime = require(dir+'data/runtime.json');
  if (fs.existsSync('research/limited-20261214/'+code+'.json')) {
    assert.ok(runtime.availability.draftTable.available,code+' Draft');
    assert.ok(runtime.availability.sealedSimulator.available,code+' Sealed');
  }
  if (!runtime.availability.draftTable.available) continue;
  const html = fs.readFileSync(dir+runtime.routes['draft-engine'],'utf8');
  const data = JSON.parse(html.match(/<script id="draft-data" type="application\/json">([\s\S]*?)<\/script>/)[1]);
  const ready = Object.keys(runtime.events).filter(key =>
    runtime.events[key].kind==='draft' && runtime.eventAvailability[key].available);
  assert.deepEqual(Object.keys(data.formats || {draft:data}).sort(),ready.sort(),code);
  for (const [mode,format] of Object.entries(data.formats || {draft:data})) {
    const configs = runtime.eventCoverage[mode].bots.seatStrategies.map(strategy=>({strategy,target:null}));
    const session = E.createSession(format,'review-'+code,configs,3);
    const count = format.rounds*format.packSize;
    for (let i=0; i<count; i++) session.step(session.current()[0].uid);
    assert.ok(session.complete,code);
    assert.equal(session.bots.length,format.seats-1);
    for (const bot of session.bots) assert.equal(bot.pool.length,count,code);
    const restored = E.replay(format,session.export());
    assert.deepEqual(restored.log,session.log,code);
    assert.deepEqual(restored.bots,session.bots,code);
    console.log(code,mode,format.seats,count);
  }
}
