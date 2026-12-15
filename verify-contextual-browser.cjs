'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const {chromium} = require(process.env.MTG_PLAYWRIGHT_MODULE || 'playwright');
const base = process.env.MTG_SITE_URL;
if (!base) throw Error('Impostare MTG_SITE_URL.');

async function draft(browser, {url, event, rules, runtime, id}, complete) {
  const context = await browser.newContext({viewport:{width:1440,height:1050}});
  const errors = [];
  try {
    context.setDefaultTimeout(180000);
    await context.route('**/*', r => new URL(r.request().url()).origin === url.origin ? r.continue() : r.abort());
    const page = await context.newPage();
    page.on('pageerror', e => errors.push(e.message));
    const key = runtime.storage.draftTable + (event === 'draft' ? '' : '-' + event);
    const read = () => page.evaluate(k => JSON.parse(localStorage.getItem(k)), key);
    const pack = page.locator('#pack [data-pick]');
    const uids = () => pack.evaluateAll(buttons => buttons.map(b => Number(b.dataset.pick)));
    const idle = async () => {
      await page.waitForFunction(() => !document.querySelector('#start').disabled);
      assert.deepEqual(errors, []);
      assert.ok(await page.locator('#table').isVisible(), await page.locator('#save-status').textContent());
    };
    await page.goto(url.href);
    assert.equal(await page.locator('#format').inputValue(), event);
    assert.ok(await page.locator('#policy-version option[value="4"]').isEnabled(),
      id+'/'+event+' v4 non disponibile. '+await page.locator('#policy-info').textContent());
    assert.equal(await page.locator('#policy-version').inputValue(),'4',id+'/'+event);
    await page.locator('#policy-match').selectOption('BO1');
    const seed = 'contextual-browser-' + rules.id;
    await page.locator('#seed').fill(seed);
    await page.locator('#start').click();
    await idle();
    const initial = await read();
    assert.equal(initial.engineVersion, 4);
    assert.equal(initial.format, rules.id);
    assert.equal(initial.seed, seed);
    assert.equal(initial.options.match, 'BO1');
    assert.deepEqual(initial.configs.map(c=>c.strategy), runtime.eventCoverage[event].bots.seatStrategies);

    const packSize = await pack.count();
    const total = rules.packsPerPlayer * packSize;
    assert.ok(total > 1);
    assert.equal(await page.locator('#draft-meter').evaluate(el=>el.max), total);
    const picks = [];
    const limit = complete ? total : Math.min(rules.picksPerTurn, packSize);
    for (let i=0; i<limit; i++) {
      const before = await uids();
      assert.equal(before.length, packSize - i % packSize);
      picks.push(before[0]);
      await pack.first().click();
      await idle();
      const saved = await read();
      assert.deepEqual(saved, {...initial, picks});
      assert.equal(await page.locator('#pool-count').innerText(), '(' + picks.length + ')');
      if (i===0) {
        const remaining = await uids();
        const progress = await page.locator('#progress').innerText();
        if (rules.picksPerTurn>1 && packSize>1) assert.deepEqual(remaining,before.slice(1));
        await page.reload();
        await page.locator('#resume').click();
        await idle();
        assert.deepEqual(await read(), saved);
        assert.deepEqual(await uids(), remaining);
        assert.equal(await page.locator('#progress').innerText(), progress);
        assert.equal(await page.locator('#pool-count').innerText(), '(1)');
      }
    }
    const evidence = {id,event,seed,version:initial.engineVersion,revision:initial.revision,
      policyRevision:initial.policyRevision,algorithmRevision:initial.algorithmRevision,
      cards:picks.length,seats:rules.seats,resumedAfter:1,complete:limit===total};
    if (limit < total) {
      assert.equal(await pack.count(), packSize-limit || packSize);
      assert.ok(await page.locator('#review').isHidden());
      assert.deepEqual(errors, []);
      console.log(JSON.stringify(evidence));
      return;
    }
    assert.equal(await page.locator('#progress').innerText(), 'Draft completato');
    const turns = rules.packsPerPlayer * Math.ceil(packSize/rules.picksPerTurn);
    await page.locator('#history-turn').waitFor();
    assert.equal(await page.locator('#history-turn option').count(), turns);
    assert.ok((await page.locator('.history-chosen > h4').innerText()).includes('('+Math.min(packSize,rules.picksPerTurn)+')'));
    await page.locator('#review-seat').selectOption('0');
    await page.locator('#bot-review[aria-busy="false"] .review-pick').first().waitFor({state:'attached'});
    assert.equal(await page.locator('#bot-review .review-pick').count(), total);
    const download = page.waitForEvent('download');
    await page.locator('#export').click();
    const {review, ...record} = JSON.parse(fs.readFileSync(await (await download).path(), 'utf8'));
    assert.deepEqual(record, {...initial,picks});
    assert.equal(review.length, rules.seats - 1);
    for (const [seat, bot] of review.entries()) {
      assert.equal(bot.strategy, initial.configs[seat].strategy);
      assert.equal(bot.pool.length, total);
      assert.deepEqual(bot.log.map(x=>x.uid), bot.pool.map(x=>x.uid));
      for (const [i, choice] of bot.log.entries()) {
        assert.equal(choice.round, 1 + Math.floor(i/packSize));
        assert.equal(choice.pick, 1 + Math.floor((i%packSize)/rules.picksPerTurn));
        if (rules.picksPerTurn === 2 && (i%packSize < packSize-1 || packSize%2 === 0)) {
          assert.equal(choice.joint, true, 'Pick-Two deve valutare insieme le due carte del turno');
        }
      }
    }
    assert.equal(new Set([...picks, ...review.flatMap(bot=>bot.pool.map(c=>c.uid))]).size, rules.seats * total);
    assert.deepEqual(errors, []);
    console.log(JSON.stringify({...evidence,turns}));
  } finally {await context.close();}
}

(async () => {
  const browser = await chromium.launch({channel:process.env.MTG_BROWSER_CHANNEL || 'msedge'});
  try {
    const cases = [];
    const request = await browser.newContext();
    for (const {manifest} of require('./expansions.json')) {
      const {id} = require('./'+manifest);
      const prefix = new URL('sets/'+id+'/',base);
      const runtime = await (await request.request.get(new URL('data/runtime.json',prefix).href)).json();
      if (!runtime.availability.draftTable.available) continue;
      for (const [event, rules] of Object.entries(runtime.events)) {
        if (rules.kind!=='draft' || !runtime.eventAvailability[event].available) continue;
        const url = new URL(runtime.routes['draft-engine'],prefix);
        url.searchParams.set('event',event);
        cases.push({url,event,rules,runtime,id});
      }
    }
    await request.close();
    assert.ok(cases.length,'Nessun Draft simulabile');
    // Complete the first Pick-Two in registry order. MTG_CONTEXTUAL_FULL=1 completes every draft.
    cases.sort((a,b)=>b.rules.picksPerTurn-a.rules.picksPerTurn);
    for (const test of cases) {
      console.log('Verifica v4',test.id,test.event,new Date().toISOString());
      await draft(browser,test,test===cases[0] || process.env.MTG_CONTEXTUAL_FULL==='1');
    }
    console.log('PASS',cases.length,'eventi v4');
  } finally {await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
