'use strict';
const assert=require('node:assert/strict');
const {chromium}=require(process.env.MTG_PLAYWRIGHT_MODULE||'playwright');
const fs=require('node:fs'),path=require('node:path');
(async()=>{
 const browser=await chromium.launch({headless:true,channel:process.env.MTG_BROWSER_CHANNEL||undefined});
 try{
  const base=process.env.MTG_SITE_URL;
  const index=await (await fetch(new URL('market/index.json',base))).json();
  const day=await (await fetch(new URL('market/'+index.days.at(-1)+'.json',base))).json();
  const rows=Object.entries(day.prices).map(([id,v])=>({idProduct:Number(id),idCategory:1,...Object.fromEntries(day.fields.map((k,i)=>[k,v[i]]))}));
  for(const mobile of [false,true]){
   const context=await browser.newContext({viewport:mobile?{width:390,height:844}:{width:1400,height:950},hasTouch:mobile,isMobile:mobile});
   const page=await context.newPage();
   context.setDefaultTimeout(90000);
   const errors=[];
   page.on('pageerror',e=>errors.push(e.message));
   await page.route('https://**/*',route=>route.abort());
   let release;
   const gate=new Promise(resolve=>{release=resolve;});
   await page.route('**/market/index.json',async route=>{await gate;await route.continue();});
   await page.goto(new URL('prices.html',base).href,{waitUntil:'domcontentloaded'});
   assert.ok(await page.locator('#import-guide').isDisabled());
   release();
   await page.locator('#market-view').waitFor();
   assert.ok(await page.locator('#import-guide').isEnabled());
   assert.equal(await page.locator('.market-link').count(),index.sets.length);
   assert.equal(await page.getByRole('columnheader').count(),5);
   assert.equal(await page.getByRole('rowheader').count(),index.sets.length);
   const screen=async label=>{
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),label);
    assert.ok(await page.locator('#market-set').evaluate(s=>s.getBoundingClientRect().right<=innerWidth),label);
    if(process.env.MTG_QA_DIR)await page.screenshot({path:path.join(process.env.MTG_QA_DIR,'prices-'+label+'-'+(mobile?'phone':'desktop')+'.png')});
   };
   await screen('all');
   await page.locator('.market-link').first().press('Enter');
   assert.equal(await page.evaluate(()=>document.activeElement.id),'market-heading');
   await page.locator('#all-sets').press('Enter');
   assert.equal(await page.evaluate(()=>document.activeElement.id),'market-heading');
   await page.selectOption('#market-set','BLB');
   await page.fill('#market-query','Banishing Light');
   const button=page.locator('.market-link').first();
   if(mobile)await button.tap();
   else{
    await button.hover();await page.locator('#market-hover').waitFor();
    await page.locator('#market-hover img').hover();
    await page.waitForTimeout(300);
    assert.ok(await page.locator('#market-hover').isVisible());
    await button.press('Escape');await page.locator('#market-hover').waitFor({state:'hidden'});
    await button.focus();await button.press('Enter');
   }
   await page.getByRole('dialog',{name:/Banishing Light/}).waitFor();await page.click('#close-preview');
   await page.locator('#market-hover').waitFor({state:'hidden'});
   if(!mobile){
    assert.ok(await button.evaluate(b=>b===document.activeElement));
    await page.keyboard.press('Enter');
    await page.locator('#market-card[open]').waitFor();
    await page.keyboard.press('Escape');
    await page.locator('#market-card').waitFor({state:'hidden'});
    await page.locator('#market-hover').waitFor({state:'hidden'});
    assert.ok(await button.evaluate(b=>b===document.activeElement));
   }
   await page.fill('#market-query','');
   await page.selectOption('#window','1');await page.selectOption('#finish','3');
   await screen('cards');
   await page.click('#all-sets');
   await page.selectOption('#finish','0');await page.selectOption('#window','2');
   await page.click('#manual summary');
   const second=await page.context().newPage();
   await second.goto(new URL('prices.html',base).href);
   await second.locator('#market-view').waitFor();
   await second.click('#manual summary');
   // Synthetic prior day only in this isolated browser context.
   const send=async data=>page.setInputFiles('#import-guide',{name:'fixture.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(data))});
   await send({priceGuides:rows,createdAt:day.sources[0].createdAt});
   await page.waitForFunction(()=>document.querySelector('#import-status').textContent.includes('già presente'));
   await send({createdAt:'2000-01-01T10:00:00+0100',priceGuides:[]});
   await page.waitForFunction(()=>document.querySelector('#import-status').textContent.includes('incompleta'));
   await send({createdAt:'2000-01-01T10:00:00+0100',priceGuides:[...rows,rows[0]]});
   await page.waitForFunction(()=>document.querySelector('#import-status').textContent.includes('duplicato'));
   await send({createdAt:'2000-01-01T10:00:00+0100',priceGuides:rows.map(r=>({...r,'avg7-foil':null}))});
   await page.waitForFunction(()=>document.querySelector('#import-status').textContent.includes('avg7-foil'));
   assert.equal(await page.locator('#market-day option').count(),index.days.length);
   const ids=rows.filter(r=>r.avg30!==null).map(r=>r.idProduct);
   const loss=Math.floor(ids.length*.05);
   const fixture=start=>{
    const skipped=new Set(ids.slice(start,start+loss));
    return rows.map(r=>({...r,avg30:r.avg30===null||skipped.has(r.idProduct)?null:r.avg30/2}));
   };
   await send({createdAt:'2000-01-01T10:00:00+0100',priceGuides:fixture(0)});
   await page.waitForFunction(()=>document.querySelector('#import-status').textContent.includes('salvata'));
   await second.setInputFiles('#import-guide',{name:'fixture.json',mimeType:'application/json',
    buffer:Buffer.from(JSON.stringify({createdAt:'2000-01-02T10:00:00+0100',priceGuides:fixture(loss)}))});
   await second.waitForFunction(()=>document.querySelector('#import-status').textContent.includes('avg30'));
   await second.close();
   await page.reload();await page.locator('#market-view').waitFor();
   assert.equal(await page.locator('#market-day option').count(),index.days.length+1);
   await page.selectOption('#market-day',index.days[0]);
   await page.waitForFunction(()=>document.querySelector('#hint').textContent.includes('01/01/2000'));
   assert.match(await page.locator('.gain').first().textContent(),/100/);
   await page.selectOption('#market-set','BLB');
   await page.click('#history summary');
   await page.locator('#series button').last().press('Enter');
   await page.waitForFunction(()=>document.querySelector('#stamp').textContent.includes('01/01/2000'));
   assert.equal(await page.evaluate(()=>document.activeElement.id),'market-day');
   assert.deepEqual(errors,[]);
   console.log('PASS',mobile?'phone':'desktop',index.sets.length,'sets');
   await context.close();
  }
 }finally{await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
