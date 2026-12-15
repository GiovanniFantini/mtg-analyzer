'use strict';
const assert = require('node:assert/strict');
const {chromium} = require(process.env.MTG_PLAYWRIGHT_MODULE || 'playwright');
const base = process.env.MTG_SITE_URL;
if (!base) throw Error('Impostare MTG_SITE_URL.');

(async () => {
  const browser = await chromium.launch({channel:process.env.MTG_BROWSER_CHANNEL || 'msedge'});
  const errors = [];
  let checked = 0;
  try {
    const page = await browser.newPage();
    page.on('pageerror', e => errors.push(e.message));
    page.on('response', r => {
      if (r.request().isNavigationRequest() && !r.ok()) errors.push(r.status()+' '+r.url());
    });
    await page.route('**/*', route => new URL(route.request().url()).origin === new URL(base).origin
      ? route.continue() : route.abort());
    for (const {manifest} of require('./expansions.json')) {
      const {id, presentation:{pages}} = require('./'+manifest);
      const prefix = new URL('sets/'+id+'/', base);
      const source = new URL(pages.gallery.url, prefix);
      for (const key of ['draft','analysis','simulator','combos','discovery']) {
        if (!pages[key]) continue;
        source.hash = key;
        const target = new URL(pages[key].url,prefix);
        await page.goto(source.href,{waitUntil:'commit'});
        await page.waitForURL(target.href,{waitUntil:'domcontentloaded'});
        assert.deepEqual(errors, [], source.href);
        checked++;
      }
    }
    console.log(checked,'reindirizzamenti verificati');
  } finally {await browser.close();}
})().catch(error=>{console.error(error);process.exitCode=1;});
