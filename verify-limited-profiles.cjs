'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const {chromium} = require(process.env.MTG_PLAYWRIGHT_MODULE || 'playwright');
const base = process.env.MTG_SITE_URL;
if (!base) throw Error('Impostare MTG_SITE_URL.');

(async () => {
  const browser = await chromium.launch({channel:process.env.MTG_BROWSER_CHANNEL || 'msedge'});
  const errors = [];
  let tables = 0, sealed = 0, pools = 0, unavailable = 0;
  try {
    const page = await browser.newPage();
    page.on('pageerror', e => errors.push(e.message));
    await page.route('**/*', route => new URL(route.request().url()).origin === new URL(base).origin
      ? route.continue() : route.abort());
    await page.goto(base, {waitUntil:'domcontentloaded'});
    for (const {manifest} of require('./expansions.json')) {
      const {id, storage, presentation} = require('./'+manifest);
      const prefix = new URL('sets/'+id+'/', base);
      const runtime = await (await page.request.get(new URL('data/runtime.json',prefix).href)).json();
      const cards = JSON.parse(fs.readFileSync('dist/sets/'+id+'/data/cards.json','utf8')).cards;
      const open = route => page.goto(new URL(route,prefix).href, {waitUntil:'domcontentloaded'});
      for (const [mode, rules] of Object.entries(runtime.events)) {
        const draft = rules.kind === 'draft';
        const coverage = runtime.eventCoverage[mode];
        const route = runtime.routes[draft?'draft-engine':'simulator'];
        if (draft && runtime.availability.draftTable.available && runtime.eventAvailability[mode].available) {
          await open(route+'?event='+encodeURIComponent(mode));
          assert.deepEqual(await page.locator('[data-strategy]').evaluateAll(nodes=>nodes.map(n=>n.value)),
            coverage.bots.seatStrategies, id+'/'+mode);
          await page.locator('#start').click();
          await page.waitForFunction(()=>!document.querySelector('#start').disabled);
          for (let pick=0; pick<rules.picksPerTurn; pick++) {
            await page.locator('#pack [data-pick]').first().click();
            await page.waitForFunction(()=>!document.querySelector('#start').disabled);
          }
          assert.equal(await page.locator('#pool-count').innerText(),'('+rules.picksPerTurn+')',id+'/'+mode);
          tables++;
        } else if (!draft && mode === runtime.defaultEvents.sealed && runtime.availability.sealedSimulator.available) {
          await open(route);
          assert.equal(await page.locator('#packs [data-pack]').count(),rules.packsPerPlayer,id);
          await page.locator('#all').click();
          const size = require('./'+manifest.replace(/expansion\.json$/, 'products.json')).products[rules.product].packSize;
          assert.equal(await page.locator('#poolCount').innerText(),rules.packsPerPlayer*size+' carte',id);
          sealed++;
        } else if (route && !runtime.availability[draft?'draftTable':'sealedSimulator'].available) {
          await open(route);
          assert.ok((await page.locator('main').innerText()).includes(rules.name), id+'/'+mode);
          unavailable++;
        }
        const pool = presentation.pages[draft?'workbench':'pool'];
        if (!rules.poolKeywords?.length) continue;
        const keyword = rules.poolKeywords[0];
        const card = cards.find(c=>c.keywords.includes(keyword));
        assert.ok(card,id+'/'+mode+' '+keyword);
        if (!pool?.manualPool) {
          if (!draft && pool && storage.sealedPool) {
            await page.evaluate(({key,cardId})=>localStorage.setItem(key,JSON.stringify({[cardId]:2})),
              {key:storage.sealedPool,cardId:card.id});
            await open(pool.url);
            assert.ok((await page.locator('#pool-mechanics').innerText()).includes(keyword+' 2'),id+'/'+mode);
            pools++;
          }
          continue;
        }
        await page.evaluate(({key,cardId})=>localStorage.setItem(key,JSON.stringify({
          pool:{[cardId]:2},deck:{[cardId]:1},basics:{},notes:''
        })), {key:storage.poolPrefix+mode+'-v1',cardId:card.id});
        await open(pool.url+'?mode='+encodeURIComponent(mode));
        const summary = page.locator('#trk-mechanics');
        assert.ok((await summary.innerText()).includes(keyword+' 1/2'), id+'/'+mode);
        await page.locator('#trk-deck [data-op="deck-plus"]').first().click();
        await page.waitForFunction(k=>document.querySelector('#trk-mechanics').textContent.includes(k+' 2/2'),keyword);
        pools++;
      }
      assert.deepEqual(errors, [], id);
    }
    console.log({tables,sealed,pools,unavailable});
  } finally {await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
