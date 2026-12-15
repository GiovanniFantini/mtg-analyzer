'use strict';
const assert = require('node:assert/strict');
const {chromium} = require(process.env.MTG_PLAYWRIGHT_MODULE || 'playwright');
const base = process.env.MTG_SITE_URL;
if (!base) throw Error('Impostare MTG_SITE_URL.');

(async () => {
  const browser = await chromium.launch({channel: process.env.MTG_BROWSER_CHANNEL || 'msedge'});
  try {
    const page = await browser.newPage();
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    await page.route('**/*', route => new URL(route.request().url()).origin === new URL(base).origin
      ? route.continue() : route.abort());
    for (const {manifest} of require('./expansions.json')) {
      const {id, presentation} = require('./' + manifest);
      if (!presentation.pages.analysis) continue;
      const url = new URL('sets/' + id + '/' + presentation.pages.analysis.url, base);
      await page.goto(url.href, {waitUntil:'domcontentloaded'});
      const presets = await page.evaluate(() => EXPANSION_CONFIG.ui.analysisPresets);
      const buttons = page.locator('[data-preset]');
      assert.equal(await buttons.count(), Object.keys(presets).length, id);
      let checked = 0;
      for (const button of await buttons.all()) {
        const key = await button.getAttribute('data-preset');
        const preset = presets[key];
        const expected = await page.evaluate(filters => {
          reset();
          for (const [field, value] of Object.entries(filters)) {
            const control = document.getElementById(field);
            control.value = value;
            if (control.value !== value) return [];
          }
          return DATA.cards.filter(match).map(c=>c.id).sort();
        }, preset);
        await page.locator('#reset').click();
        assert.equal(await button.isVisible(),expected.length>0,id+'/'+key);
        if (!expected.length) continue;
        await button.click();
        for (const [field, value] of Object.entries(preset)) {
          assert.equal(await page.locator('#' + field).inputValue(), value, id + '/' + key);
        }
        assert.ok(await page.locator('#results [data-card]').count(), id + '/' + key);
        assert.deepEqual(await page.evaluate(()=>selected.map(c=>c.id).sort()),expected,id+'/'+key);
        checked++;
      }
      assert.deepEqual(errors, [], id);
      console.log(id, checked);
    }
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
