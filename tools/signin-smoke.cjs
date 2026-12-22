const fs=require('node:fs'),path=require('node:path'),http=require('node:http'),assert=require('node:assert/strict');
const {chromium}=require(process.env.UI_PLAYWRIGHT_PATH||'playwright');
const build=path.resolve(__dirname,'../build/web-mobile'),out=path.resolve(__dirname,'../docs/generated/signin-browser');fs.mkdirSync(out,{recursive:true});
const server=http.createServer((req,res)=>{if(req.url==='/favicon.ico'){res.writeHead(204);return res.end();}const p=path.resolve(build,'.'+(req.url==='/'?'/index.html':decodeURIComponent(req.url.split('?')[0])));if(!p.startsWith(build+path.sep)){res.writeHead(403);return res.end();}fs.readFile(p,(e,data)=>{if(e){res.writeHead(404);return res.end();}res.setHeader('Content-Type',({'.html':'text/html','.js':'text/javascript','.json':'application/json','.png':'image/png','.css':'text/css','.ttf':'font/ttf'})[path.extname(p)]||'application/octet-stream');res.end(data);});});
(async()=>{
 await new Promise(r=>server.listen(0,'127.0.0.1',r));const browser=await chromium.launch({channel:'msedge',headless:true,args:['--disable-gpu-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader']}),page=await browser.newPage({viewport:{width:375,height:834},deviceScaleFactor:1}),errors=[];
 page.on('pageerror',e=>errors.push(e.stack));page.on('console',m=>{if(m.type()==='error')errors.push(m.text());});page.on('response',r=>{if(r.status()>=400)errors.push(r.status()+' '+r.url());});
 const state=()=>page.evaluate(()=>globalThis.__RELIC_DEBUG__?.state()),feedback=()=>page.evaluate(()=>globalThis.__RELIC_DEBUG__.feedback());
 const ready=route=>page.waitForFunction(route=>{const s=globalThis.__RELIC_DEBUG__?.state();return s?.route===route&&!s.loading;},route,{timeout:30000});
 async function xy(p){const b=await page.locator('canvas').boundingBox();return {x:b.x+p.x/750*b.width,y:b.y+p.y/1668*b.height};}
 async function click(p){const q=await xy(p);await page.mouse.click(q.x,q.y);}
 async function open(){await click((await feedback()).find(c=>c.name==='Action_signin').point);await page.waitForFunction(()=>globalThis.__RELIC_DEBUG__.state().signin);await page.waitForTimeout(230);}
 async function close(){await click((await state()).signin.close);await page.waitForFunction(()=>!globalThis.__RELIC_DEBUG__.state().dialog);await ready('home');}
 const start=Date.parse('2026-12-21T15:59:59Z'),key='relic-moving.save.v1';
 try{
  await page.addInitScript(now=>{if(!localStorage.getItem('__signin-test-now'))localStorage.setItem('__signin-test-now',String(now));Date.now=()=>Number(localStorage.getItem('__signin-test-now'));},start);
  await page.goto(`http://127.0.0.1:${server.address().port}/`);await ready('home');await page.waitForFunction(()=>globalThis.__RELIC_DEBUG__.feedback().filter(c=>c.enabled).every(c=>c.ready));
  const before=(await feedback()).find(c=>c.name==='Action_signin'),p=await xy(before.point);await page.mouse.move(p.x,p.y);await page.mouse.down();
  const motion=await page.evaluate(()=>new Promise(resolve=>{const start=performance.now();let min=1,plays=0;function frame(){const c=globalThis.__RELIC_DEBUG__.feedback().find(c=>c.name==='Action_signin');min=Math.min(min,c.scale);plays=c.plays;if(performance.now()-start<120)requestAnimationFrame(frame);else resolve({min,plays,point:c.point});}frame();}));
  assert(motion.min<.98,'press animation visibly scales content');assert.equal(motion.plays,before.plays+1);assert.deepEqual(motion.point,before.point,'animated content keeps its hit area stationary');await page.mouse.up();
  await page.waitForFunction(()=>globalThis.__RELIC_DEBUG__.state().signin);await page.waitForTimeout(230);
  let s=await state(),ui=s.signin;assert.deepEqual(ui.days.map(d=>d.dayText),[1,2,3,4,5,6,7].map(d=>'第'+d+'天'));assert.deepEqual(ui.days.map(d=>d.rewardText),['金币×100','金币×150','金币×200','金币×250','金币×300','金币×350','搬家礼箱×1']);assert(ui.days[6].icon.includes('礼箱'));assert.deepEqual(ui.days.map(d=>d.highlight),[true,false,false,false,false,false,false]);assert(ui.todayVisible);await page.screenshot({path:path.join(out,'01-fresh.png')});
  await click(ui.days[3].point);assert.equal((await state()).save.daily.claimed,0,'future card cannot claim');
  await click(ui.days[0].point);await page.waitForFunction(()=>globalThis.__RELIC_DEBUG__.state().save.daily.claimed===1);s=await state();assert.equal(s.save.coins,100);assert.equal(s.signin.canClaim,false);assert.equal(s.signin.caption,'今日已领取');assert.equal(s.signin.days[0].status,'claimed');assert.equal(s.signin.todayVisible,false);
  await click(s.signin.claim);await click(s.signin.days[0].point);assert.equal((await state()).save.coins,100,'same-day clicks do not duplicate rewards');await page.waitForTimeout(1100);assert.equal((await state()).signin.days[0].rewardScale,1,'reward feedback restores icon scale');await page.screenshot({path:path.join(out,'02-claimed.png')});
  // Advance across Shanghai midnight while the dialog remains open.
  for(let day=2;day<=7;day++){
   const now=day===2?Date.parse('2026-12-21T16:00:01Z'):Date.parse('2026-12-21T16:00:01Z')+(day-2)*86400000;
   await page.evaluate(now=>localStorage.setItem('__signin-test-now',String(now)),now);await page.waitForFunction(day=>{const s=globalThis.__RELIC_DEBUG__.state();return s.signin?.canClaim&&s.signin.days[day-1].status==='available';},day,{timeout:5000});
   ui=(await state()).signin;assert.equal(ui.days.filter(d=>d.highlight).length,1);assert(ui.todayVisible);
   await click(day%2===0?ui.claim:ui.days[day-1].point);await page.waitForFunction(day=>globalThis.__RELIC_DEBUG__.state().save.daily.claimed===day,day);
   const save=(await state()).save;assert.equal(save.coins,[0,100,250,450,700,1000,1350,1350][day]);assert.equal(save.giftBoxes,day===7?1:0);
  }
  s=await state();assert.equal(s.signin.caption,'本期已领完');assert(s.signin.days.every(d=>d.status==='claimed'));assert.equal(s.signin.canClaim,false);await page.waitForTimeout(1100);assert.equal((await state()).signin.days[6].rewardScale,1);await page.screenshot({path:path.join(out,'03-complete.png')});
  await close();await page.reload();await ready('home');await open();assert.equal((await state()).save.giftBoxes,1);assert.equal((await state()).signin.caption,'本期已领完');await click((await state()).signin.claim);assert.equal((await state()).save.giftBoxes,1);
  await close();for(let i=0;i<3;i++){const old=(await feedback()).find(c=>c.name==='Action_signin').plays;await open();await close();const n=(await feedback()).find(c=>c.name==='Action_signin');assert.equal(n.plays,old+1,'reopening binds each click once');assert.equal(n.scale,1,'closing resets pressed scale');}
  // A failed durable write must leave both the balance and button available for retry.
  await page.evaluate(key=>{const s=globalThis.__RELIC_DEBUG__.state().save;s.coins=0;s.giftBoxes=0;s.daily={claimed:0,lastDate:''};s.receipts=[];localStorage.setItem(key,JSON.stringify(s));},key);await page.reload();await ready('home');await open();
  await page.evaluate(key=>{const original=Storage.prototype.setItem;let fail=true;Storage.prototype.setItem=function(k,v){if(k===key&&fail){fail=false;throw new Error('test quota');}return original.call(this,k,v);};},key);
  await click((await state()).signin.claim);s=await state();assert.equal(s.save.coins,0);assert.equal(s.save.daily.claimed,0);assert(s.signin.canClaim);await click(s.signin.claim);await page.waitForFunction(()=>globalThis.__RELIC_DEBUG__.state().save.daily.claimed===1);assert.equal((await state()).save.coins,100);
  assert.equal(errors.length,0,errors.join('\n'));fs.writeFileSync(path.join(out,'report.json'),JSON.stringify({passed:true,sevenDayCoins:1350,giftBoxes:1,animation:motion,checks:['seven cloned cards assigned independently','future and claimed cards do not grant','card and main claim buttons','same-day duplicate prevention','live Shanghai midnight refresh','seventh-day gift box','reload persistence','repeated open without duplicate listeners','animation resets','storage failure and retry'],errors},null,2));console.log('PASS seven-day sign-in: all rewards, locks/highlight, midnight refresh, persistence, duplicate prevention, failure retry and visible click animation.');
 }catch(error){await page.screenshot({path:path.join(out,'FAILED.png')});console.error(JSON.stringify({state:await state(),errors},null,2));throw error;}finally{await browser.close();server.close();}
})().catch(e=>{console.error(e);process.exitCode=1;server.close();});
