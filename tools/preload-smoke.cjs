const fs=require('node:fs'),path=require('node:path'),http=require('node:http'),assert=require('node:assert/strict');
const {chromium}=require(process.env.UI_PLAYWRIGHT_PATH||'playwright');
const root=path.resolve(__dirname,'..'),build=path.join(root,'build/web-mobile'),out=path.join(root,'docs/generated/preload-browser');fs.mkdirSync(out,{recursive:true});
const server=http.createServer((req,res)=>{if(req.url==='/favicon.ico'){res.writeHead(204);return res.end();}const p=path.resolve(build,'.'+(req.url==='/'?'/index.html':decodeURIComponent(req.url.split('?')[0])));if(!p.startsWith(build+path.sep)){res.writeHead(403);return res.end();}fs.readFile(p,(e,data)=>{if(e){res.writeHead(404);return res.end();}res.setHeader('Content-Type',({'.html':'text/html','.js':'text/javascript','.json':'application/json','.png':'image/png','.css':'text/css'})[path.extname(p)]||'application/octet-stream');res.end(data);});});
(async()=>{
 await new Promise(r=>server.listen(0,'127.0.0.1',r));const browser=await chromium.launch({channel:'msedge',headless:true,args:['--disable-gpu-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader']}),errors=[];
 const page=await browser.newPage({viewport:{width:375,height:834},deviceScaleFactor:1});
 function watch(p){p.on('pageerror',e=>errors.push(e.message));p.on('console',m=>{if(m.type()==='error')errors.push(m.text());});}watch(page);
 const state=()=>page.evaluate(()=>globalThis.__RELIC_DEBUG__?.state());
 const ready=(p,route)=>p.waitForFunction(route=>{const s=globalThis.__RELIC_DEBUG__?.state();return s?.route===route&&!s.loading;},route,{timeout:30000});
 const url=`http://127.0.0.1:${server.address().port}/`;
 async function click(p,point){const b=await p.locator('canvas').boundingBox();await p.mouse.click(b.x+point.x/750*b.width,b.y+point.y/1668*b.height);}
 try{
  await page.goto(url);await ready(page,'home');
  await page.waitForFunction(()=>{const s=globalThis.__RELIC_DEBUG__?.state();return s?.preload.ui&&s.preload.levels.includes(1);},null,{timeout:30000});
  const warm=await state(),baseline=warm.loadingShown;
  assert.deepEqual(warm.cachedPages,['home'],'background loading must not create UI pages or start gameplay');assert.equal(warm.gameplay,null);
  assert(warm.preload.readyPrefabs.some(p=>p.includes('Level001')),'current level scene is loaded before entry');
  for(let i=0;i<3;i++)for(const id of ['levels','collection','home']){await page.evaluate(id=>globalThis.__RELIC_DEBUG__.page(id),id);await ready(page,id);assert.equal((await state()).loadingVisible,false);}
  let s=await state();assert.deepEqual(s.cachedPages,['home','levels','collection']);assert.equal(s.loadingShown,baseline,'warm navigation must not flash the loading mask');
  await page.evaluate(()=>globalThis.__RELIC_DEBUG__.dialog('message'));await page.waitForFunction(()=>globalThis.__RELIC_DEBUG__.state().dialog==='message');
  assert.equal((await state()).loadingShown,baseline,'preloaded dialog must not flash the loading mask');await page.waitForTimeout(200);await click(page,{x:630,y:597});
  await page.evaluate(()=>globalThis.__RELIC_DEBUG__.page('levels'));await ready(page,'levels');s=await state();await click(page,s.levels.cards[0].point);await ready(page,'gameplay');
  assert.equal((await state()).gameplay.chapterId,1);assert.equal((await state()).loadingShown,baseline,'prepared first level must not flash the loading mask');
  await page.evaluate(()=>globalThis.__RELIC_DEBUG__.page('home'));await ready(page,'home');await page.waitForTimeout(400);assert.equal((await state()).loadingVisible,false,'completed loading timer must be cancelled');
  await page.screenshot({path:path.join(out,'01-warm-home.png')});
  const slow=await browser.newPage({viewport:{width:375,height:834},deviceScaleFactor:1});watch(slow);
  // Hold collection responses to check the visible fallback without relying on machine speed.
  let release;const held=new Promise(resolve=>{release=resolve;});let intercepted=0;
  const bg=JSON.parse(fs.readFileSync(path.join(root,'assets/bundles/Main_UI/ui-collection/configs/collection-layout.json'))).layers.find(r=>r.name==='收藏室背景_移除全部UI');const bgId=bg.spriteFrame.split('@')[0];
  await slow.route('**/assets/MainUI/native/**/*'+bgId+'*',async route=>{intercepted++;await held;await route.continue();});
  await slow.goto(url);await ready(slow,'home');
  await slow.evaluate(()=>{void globalThis.__RELIC_DEBUG__.page('collection');});
  await slow.waitForFunction(()=>globalThis.__RELIC_DEBUG__.state().loadingVisible,null,{timeout:10000});
  const pending=await slow.evaluate(()=>globalThis.__RELIC_DEBUG__.state());assert.equal(pending.route,'home');assert(pending.loading);assert(intercepted>0);
  await slow.screenshot({path:path.join(out,'02-slow-resource-fallback.png')});release();await ready(slow,'collection');
  const recovered=await slow.evaluate(()=>globalThis.__RELIC_DEBUG__.state());assert.equal(recovered.loadingVisible,false);assert.equal(recovered.collection.cards.filter(c=>c.visible).length,12);
  await slow.close();assert.equal(errors.length,0,errors.join('\n'));
  fs.writeFileSync(path.join(out,'report.json'),JSON.stringify({passed:true,preloaded: warm.preload,cachedPages:s.cachedPages,warmMaskFlashes:(await state()).loadingShown-baseline,slowFallback:true,errors},null,2));
  console.log('PASS background page/level preloading, three cached page cycles, warm dialog and first-level entry without loading flashes, slow-resource fallback, timer cleanup.');
 }catch(e){await page.screenshot({path:path.join(out,'FAILED.png')});console.error(JSON.stringify({state:await state(),errors},null,2));throw e;}
 finally{await browser.close();server.close();}
})().catch(e=>{console.error(e);process.exitCode=1;server.close();});
