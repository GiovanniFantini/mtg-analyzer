'use strict';
// Exercise the real compiled products, not a rescaled single-pick fixture.
const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const engine = require('./draft-engine.js');

const read = filename => fs.readFileSync(filename, 'utf8');
const seed = process.argv[2] || 'sol-trk-20261214';

async function check(format, strategies) {
  const configs = strategies.map(strategy => ({
    strategy, target: strategy === 'force' ? Object.keys(format.archetypes)[0] : null
  }));
  const session = engine.createSession(format, seed, configs, 4, {match:'BO1'});
  const turns = [], pending = [];
  const total = format.rounds * format.packSize;
  const turnsPerRound = Math.ceil(format.packSize / 2);
  const savedAfter = format.rounds > 1 ? format.packSize + 1 : 1;
  let record;
  while (!session.complete) {
    const uid = session.current()[0].uid;
    const previous = session.bots[0].log.length;
    const start = performance.now();
    session.step(uid);
    const elapsed = performance.now() - start;
    (previous === session.bots[0].log.length ? pending : turns).push(elapsed);
    if (session.human.length === savedAfter) record = session.export();
  }
  assert.equal(turns.length, format.rounds * turnsPerRound);
  const cards = [...session.human, ...session.bots.flatMap(bot => bot.pool)];
  assert.equal(cards.length, total * format.seats);
  assert.equal(new Set(cards.map(card => card.uid)).size, cards.length);
  for (const bot of session.bots) {
    assert.equal(bot.pool.length, total);
    assert.equal(bot.log.length, total);
    assert.equal(Object.keys(bot.memory.observations).length, turns.length);
    for (let i=0; i<total; ++i) {
      const turn = bot.log[i];
      assert.equal(turn.round, Math.floor(i / format.packSize) + 1);
      assert.equal(turn.pick, Math.floor((i % format.packSize) / 2) + 1);
      if ((i % format.packSize) % 2 === 1) {
        const first = bot.log[i - 1];
        assert.equal(turn.packetId, first.packetId);
        assert.equal(turn.poolBefore.at(-1).uid, first.uid);
        assert.ok(first.joint && turn.joint);
      }
    }
  }
  const times = turns.slice().sort((a,b) => a - b);
  const digest = crypto.createHash('sha256').update(JSON.stringify({log:session.log,bots:session.bots})).digest('hex');
  // Reload in the middle of a group and finish via the asynchronous API.
  const resumed = engine.replay(format, JSON.parse(JSON.stringify(record)));
  const evaluator = engine.createEvaluator(format, 4);
  const choose = async job => {
    const choices = evaluator.takeGroup(job.bot, job.packet, job.round, job.pick, job.count,
      engine.rng(job.randomSeed), job.options);
    return {bot:job.bot, choices:choices.map(entry => entry.uid)};
  };
  for (const entry of session.human.slice(savedAfter)) await resumed.stepAsync(entry.uid, choose);
  assert.deepEqual(resumed.export(), session.export());
  assert.deepEqual(resumed.bots, session.bots);
  assert.deepEqual(resumed.log, session.log);
  console.log(JSON.stringify({event:format.id, revision:format.revision, algorithm:format.botPolicy.algorithmRevision,
    policy:format.botPolicy.revision, seed, strategies, cards:cards.length, turns:turns.length,
    syncP95ms:times[Math.ceil(times.length * .95)-1], syncMaxMs:times.at(-1),
    pendingMaxMs:Math.max(0, ...pending), digest}));
}

(async () => {
  let tested = 0;
  for (const {manifest} of require('./expansions.json')) {
    const {id} = JSON.parse(read(path.join(__dirname, manifest)));
    const root = path.join(__dirname, 'dist', 'sets', id);
    const runtime = JSON.parse(read(path.join(root, 'data', 'runtime.json')));
    if (!runtime.availability.draftTable.available) continue;
    for (const [key, event] of Object.entries(runtime.events)) {
      if (event.kind !== 'draft' || event.picksPerTurn !== 2 || !runtime.eventAvailability[key].available) continue;
      const page = read(path.join(root, runtime.routes['draft-engine']));
      const data = JSON.parse(page.match(/<script id="draft-data" type="application\/json">([\s\S]*?)<\/script>/)[1]);
      const format = data.formats[key];
      if (!format.botPolicy?.available) continue;
      await check(format, runtime.eventCoverage[key].bots.seatStrategies);
      tested++;
    }
  }
  assert.ok(tested, 'Nessun evento Pick-Two con bot contestuali disponibile');
})().catch(error => { console.error(error); process.exitCode = 1; });
