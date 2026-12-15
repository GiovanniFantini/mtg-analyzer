'use strict';
const assert = require('node:assert/strict');
const E = require('./draft-engine.js');
const {fixture} = require('./tests/draft-policy-fixture.cjs');
const format = fixture();
format.archetypes = {WU:{}};
format.cards.find(c=>c.id==='red').cost = '{R}{R}';
format.botPolicy.profiles.red.symbols = ['R','R'];
const evaluator = E.createEvaluator(format,4);
const bot = E.botState('denial');
bot.pool = Array.from({length:35}, (_,uid)=>({
  id:['answer','early','payoff','enabler','late'][uid%5], uid
}));
bot.memory = {demand:{R:50},sides:{},packets:{},observations:{}};
const pack = ['red','early','payoff'].map((id,i)=>({id,uid:i+100}));
const rank = cards=>evaluator.rank(bot,cards,3,8,E.rng('denial-check'),false).scores;
const allowed = rank(pack.slice(0,2))[0];
assert.equal(allowed.card.id,'red');
assert.equal(allowed.components.negazione,.15);
assert.ok(allowed.reasons.some(reason=>reason.includes('Negazione')));
for (const cards of [pack, [...pack].reverse()]) {
  const scores = rank(cards);
  assert.deepEqual(scores.map(s=>s.card.id), ['payoff','early','red']);
  const red = scores[2];
  assert.equal(red.components.negazione,0);
  assert.equal(red.score,0);
  assert.equal(red.contextScore,0);
  assert.ok(!red.reasons.some(reason=>reason.includes('Negazione')));
}
console.log('PASS: denial bonus, score, tie-break and explanations agree in both pack orders.');
