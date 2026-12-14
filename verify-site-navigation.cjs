'use strict';
const assert = require('node:assert/strict');
const {chromium} = require(process.env.MTG_PLAYWRIGHT_MODULE || 'playwright');
const base = new URL(process.env.MTG_SITE_URL || 'http://127.0.0.1:8765/').href;
const out = process.env.MTG_QA_DIR;
const path = require('node:path');
const sets = require('./expansions.json').map(row => require('./'+row.manifest));
const target = sets.find(set => set.presentation.pages.gallery && set.presentation.pages.draft && set.storage?.poolPrefix)
  || sets.find(set => set.presentation.pages.gallery && set.presentation.pages.draft);
const route = (set,key) => new URL('sets/'+set.id+'/'+set.presentation.pages[key].url, base).href;

(async () => {
  const browser = await chromium.launch({channel:process.env.MTG_BROWSER_CHANNEL || 'msedge'});
  try {
    for (const width of [320, 390, 1366]) {
      const page = await browser.newPage({
        viewport:{width, height:width > 1000 ? 710 : 800},
        hasTouch:true, reducedMotion:width === 390 ? 'no-preference' : 'reduce'
      });
      page.setDefaultTimeout(60000);
      const errors = [];
      page.on('pageerror', e => errors.push(e.message));
      await page.route('**/*', route => route.request().url().startsWith(base) ? route.continue() : route.abort());
      const check = async name => {
        assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), name);
        if (out) await page.screenshot({path:path.join(out, 'nav-'+width+name+'.jpg')});
      };
      await page.goto(base);
      await check('home');
      const search = page.locator('#set-search');
      const top = (await search.boundingBox()).y;
      assert.ok(top < 500);
      const all = sets.length;
      const links = await page.locator('.set .links').evaluateAll(rows =>
        rows.map(row => [...row.querySelectorAll('a')].map(a => a.href)));
      assert.deepEqual(links, sets.map(set =>
        ['set','gallery','draft','pool','discovery'].filter(key => set.presentation.pages[key]).map(key => route(set,key))));
      for (const accented of sets.filter(set => /[’àèéìòù]/i.test(set.name))) {
        await search.fill(accented.name.normalize('NFD').replace(/\p{M}/gu,'').replaceAll('’',"'"));
        assert.deepEqual(await page.locator('.set:visible h3').allTextContents(),[accented.name]);
      }
      for (const set of sets) {
        await search.fill(set.code.toLowerCase());
        assert.deepEqual(await page.locator('.set:visible h3').allTextContents(),
          sets.filter(item => item.code === set.code).map(item => item.name));
      }
      await search.fill('zzzzzz');
      assert.ok(await page.locator('#empty').isVisible());
      assert.equal(await page.locator('.set:visible').count(),0);
      await page.locator('#clear-sets').tap();
      assert.equal(await page.locator('.set:visible').count(), all);
      assert.ok(await search.evaluate(el => el === document.activeElement));
      await search.fill(target.code.toLowerCase());
      await page.getByRole('link',{name:'Catalogo · '+target.name,exact:true}).tap();
      await page.waitForURL(route(target,'gallery'));
      await page.locator('#cards .card').first().waitFor();
      assert.ok(await page.locator('#coverage-summary').isVisible());
      assert.equal(await page.locator('#focus-sentiment').isVisible(),
        await page.evaluate(() => EXPANSION_CONFIG.availability.sentiment.available &&
          Number(document.querySelector('#coverage-count').textContent)>0));
      await check('catalogo');
      const menu = page.locator('.site-menu-toggle');
      if (width <= 1000) {
        await menu.tap();
        await page.waitForFunction(() => {
          const current = document.activeElement;
          if (!current.matches('.site-sidebar [aria-current=page]')) return false;
          const box = current.getBoundingClientRect();
          const sidebar = current.closest('.site-sidebar').getBoundingClientRect();
          return box.left >= 0 && box.top >= sidebar.top && box.bottom <= innerHeight;
        });
      }
      const change = page.locator('.site-switch summary');
      assert.equal(await change.isVisible(), all > 1);
      assert.deepEqual(await page.locator('.site-switch a').evaluateAll(nodes => nodes.map(a => a.href)),
        sets.filter(set => set !== target).map(set => route(set,'set')));
      assert.ok(await page.locator('.site-sidebar [data-page=draft]').isVisible());
      const checkCycle = async () => {
        if (width > 1000) return;
        await menu.focus();
        await page.keyboard.press('Shift+Tab');
        assert.ok(await page.locator('.site-sidebar nav a').last().evaluate(el => el === document.activeElement));
        await page.keyboard.press('Tab');
        assert.ok(await menu.evaluate(el => el === document.activeElement));
      };
      await checkCycle();
      if (all > 1) {
        for (const open of [true,false]) {
          await change.focus();
          await page.keyboard.press('Enter');
          assert.equal(await page.locator('.site-switch a:visible').count(), open ? all-1 : 0);
          if (open) {
            await check('menu');
            assert.ok(await page.locator('.site-sidebar').evaluate(node => node.scrollWidth <= node.clientWidth+1));
          }
          await page.keyboard.press('Tab');
          const next = open ? '.site-switch a' : '.site-sidebar nav a';
          assert.ok(await page.locator(next).first().evaluate(el => el === document.activeElement));
          await checkCycle();
        }
      }
      if (width <= 1000) {
        if (all > 1) {
          await change.tap();
          assert.ok(await page.locator('.site-switch').evaluate(el => el.open));
        }
        await page.keyboard.press('Escape');
        assert.ok(await menu.evaluate(el => el === document.activeElement));
      }
      if (all > 1) {
        if (width <= 1000) await menu.tap();
        assert.equal(await page.locator('.site-switch').evaluate(el => el.open),false);
        await change.tap();
        await page.locator('.site-switch a').first().tap();
        await page.waitForURL(route(sets.find(set => set !== target),'set'));
        await page.goBack();
      }
      const query = page.locator('#search');
      const linked = new URL(page.url());
      const modes = page.locator('#manual-pool-mode option');
      const mode = await modes.count() ? await modes.last().getAttribute('value') : null;
      if (mode) {
        linked.searchParams.set('mode',mode);
        await page.goto(linked.href);
      }
      const add = page.locator('#cards [data-delta="1"]').first();
      const cardId = await add.getAttribute('data-id');
      await add.tap();
      const quantity = page.locator('#cards .poolcontrol span').first();
      assert.equal(await quantity.innerText(),'1 nel pool');
      if (await modes.count() > 1) {
        const other = new URL(linked);
        const otherMode = await modes.first().getAttribute('value');
        assert.notEqual(otherMode,mode);
        other.searchParams.set('mode',otherMode);
        await page.goto(other.href);
        assert.equal(await page.inputValue('#manual-pool-mode'),otherMode);
        assert.equal(await add.getAttribute('data-id'),cardId);
        assert.equal(await quantity.innerText(),'0 nel pool');
      }
      linked.searchParams.set('card',cardId);
      linked.searchParams.set('order','name');
      linked.searchParams.set('q','zzzzzz');
      await page.goto(linked.href);
      assert.equal(await query.inputValue(),'zzzzzz');
      assert.match(await page.innerText('#count'),/^0 \//);
      assert.equal(await page.locator('#cards .card').count(),0);
      assert.equal(await page.inputValue('#order'),'name');
      if (mode) assert.equal(await page.inputValue('#manual-pool-mode'),mode);
      await page.locator('.site-catalog-filters summary').click();
      const filter = page.locator('.site-catalog-filters select:visible:not([data-filter-source]):enabled')
        .filter({has:page.locator('option:enabled:not([value=""])')}).first();
      const value = await filter.locator('option:enabled:not([value=""])').first().getAttribute('value');
      await filter.selectOption(value);
      assert.equal(await filter.inputValue(),value);
      await page.locator('[data-color=W]').click();
      await check('filters');
      await query.press('Enter');
      assert.equal(await page.evaluate(() => document.activeElement.id), 'cards');
      assert.equal(await page.locator('#cards').getAttribute('aria-describedby'),'count');
      assert.match(await page.innerText('#count'),/^0 \//);
      await check('empty');
      await page.locator('#clear-empty').tap();
      assert.equal(await query.inputValue(), '');
      assert.ok(await query.evaluate(el => el === document.activeElement));
      assert.equal(await page.locator('[data-color=all]').getAttribute('aria-pressed'),'true');
      assert.equal(await filter.inputValue(),'');
      assert.equal(await page.inputValue('#order'),'set');
      const params = new URL(page.url()).searchParams;
      for (const key of ['q','card','order']) assert.ok(!params.has(key));
      assert.equal(params.get('mode'),mode);
      await page.reload();
      assert.equal(await query.inputValue(), '');
      if (mode) assert.equal(await page.inputValue('#manual-pool-mode'),mode);
      assert.equal(await add.getAttribute('data-id'),cardId);
      assert.equal(await quantity.innerText(),'1 nel pool');
      await page.locator('#show-results').tap();
      await page.waitForFunction(() => {
        const top = document.querySelector('#cards .card')?.getBoundingClientRect().top;
        return top >= document.querySelector('.site-bar').getBoundingClientRect().bottom && top < innerHeight;
      });
      assert.equal(await page.evaluate(() => document.activeElement.id), 'cards');
      assert.match(await page.innerText('#count'),/^[1-9]\d* \//);
      await page.goto(route(target,'set'));
      await page.fill('#site-card-query','zzzzzz');
      await page.press('#site-card-query','Enter');
      await page.waitForURL(url => url.searchParams.get('q')==='zzzzzz' && url.hash==='#gallery');
      await page.locator('#clear-empty').click();
      await page.goBack();
      assert.equal(page.url(),route(target,'set'));
      await page.goForward();
      assert.equal(await query.inputValue(),'');
      assert.ok(await page.locator('#cards .card').first().isVisible());
      await page.goto(route(target,'gallery')+'#sentiment');
      await page.waitForFunction(() => location.hash==='#sentiment');
      await page.locator('#reset').click();
      assert.equal(new URL(page.url()).hash,'#gallery');
      assert.equal(await page.inputValue('#catalog-sentiment'),'');
      const skipURL = new URL(route(target,'gallery'));
      skipURL.searchParams.set('q','zzzzzz');
      skipURL.searchParams.set('order','name');
      skipURL.hash='gallery';
      await page.goto(skipURL.href);
      await page.locator('.site-skip').press('Enter');
      await page.waitForURL(url => url.hash==='#site-content');
      await page.locator('#clear-empty').click();
      await page.goBack();
      assert.equal(page.url(),skipURL.href);
      assert.equal(await query.inputValue(),'zzzzzz');
      assert.equal(await page.inputValue('#order'),'name');
      assert.match(await page.innerText('#count'),/^0 \//);
      await page.goForward();
      assert.equal(await query.inputValue(),'');
      assert.equal(await page.inputValue('#order'),'set');
      assert.ok(await page.locator('#cards .card').first().isVisible());
      const shared = sets.find(set => set.presentation.pages.pool?.url.endsWith('#pool') &&
        route(set,'pool').split('#')[0] === route(set,'gallery').split('#')[0]);
      if (shared) {
        await page.goto(route(shared,'gallery'));
        assert.equal(await page.locator('#focus-sentiment').isVisible(),
          await page.evaluate(() => EXPANSION_CONFIG.availability.sentiment.available &&
            Number(document.querySelector('#coverage-count').textContent)>0));
        const pool = new URL(route(shared,'pool'));
        pool.searchParams.set('card',await add.getAttribute('data-id'));
        pool.searchParams.set('order','name');
        await page.goto(pool.href);
        await page.locator('#poolfilter').press('Enter');
        assert.ok(await page.locator('#gallery h1').evaluate(el => el === document.activeElement));
        assert.ok(await page.locator('#onlypool').isChecked());
        assert.equal(new URL(page.url()).search,'');
        await page.goBack();
        assert.equal(page.url(),pool.href);
        await page.locator('#pool').waitFor();
        await page.goForward();
        await page.locator('#gallery').waitFor();
        assert.ok(await page.locator('#onlypool').isChecked());
      }
      assert.deepEqual(errors, []);
      console.log({width, top, all});
      await page.close();
    }
    const staticPage = await browser.newPage({javaScriptEnabled:false, viewport:{width:320,height:650}});
    await staticPage.route('**/*', route => route.request().url().startsWith(base) ? route.continue() : route.abort());
    await staticPage.goto(base);
    assert.ok(await staticPage.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1));
    assert.ok(await staticPage.locator('#set-search').isHidden());
    assert.equal(await staticPage.locator('.set:visible').count(),sets.length);
    await staticPage.goto(route(target,'gallery'));
    assert.ok(await staticPage.locator('#gallery h1').isVisible());
    const note = staticPage.locator('#gallery details.catalog-note').first();
    await note.locator('summary').click();
    assert.ok(await note.locator('p').first().isVisible());
    assert.ok(await staticPage.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1));
    assert.ok(await staticPage.locator('#show-results').isHidden());
    assert.ok(await staticPage.locator('#focus-sentiment').isHidden());
    assert.ok(await staticPage.locator('#coverage-summary').isHidden());
  } finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });
