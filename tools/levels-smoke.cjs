const fs=require('node:fs'),path=require('node:path'),http=require('node:http'),assert=require('node:assert/strict');
const {chromium}=require(process.env.UI_PLAYWRIGHT_PATH||'playwright');
const root=path.resolve(__dirname,'..'),build=path.join(root,'build/web-mobile'),out=path.join(root,process.env.UI_PREVIEW_URL?'docs/generated/levels-preview-browser':'docs/generated/levels-browser');fs.mkdirSync(out,{recursive:true});
const server=http.createServer((req,res)=>{if(req.url==='/favicon.ico'){res.writeHead(204);return res.end();}const p=path.resolve(build,'.'+(req.url==='/'?'/index.html':decodeURIComponent(req.url.split('?')[0])));if(!p.startsWith(build+path.sep)){res.writeHead(403);return res.end();}fs.readFile(p,(e,data)=>{if(e){res.writeHead(404);return res.end();}res.setHeader('Content-Type',({'.html':'text/html','.js':'text/javascript','.json':'application/json','.png':'image/png','.css':'text/css'})[path.extname(p)]||'application/octet-stream');res.end(data);});});
(async()=>{
 await new Promise(r=>server.listen(0,'127.0.0.1',r));const browser=await chromium.launch({channel:'msedge',headless:true,args:['--disable-gpu-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
 const page=await browser.newPage({viewport:{width:375,height:834},deviceScaleFactor:1}),errors=[];page.on('pageerror',e=>errors.push(e.message));page.on('console',m=>{if(m.type()==='error')errors.push(m.text());});
 page.on('response',r=>{if(r.status()>=400)errors.push(r.status()+' '+r.url());});
 const state=()=>page.evaluate(()=>globalThis.__RELIC_DEBUG__?.state());
 const ready=route=>page.waitForFunction(route=>{const s=globalThis.__RELIC_DEBUG__?.state();return s?.route===route&&!s.loading;},route,{timeout:25000});
 async function click(p){const b=await page.locator('canvas').boundingBox();await page.mouse.click(b.x+p.x/750*b.width,b.y+p.y/1668*b.height);}
 const fixture={version:1,campaign:'script-seven-v1',coins:100,hints:0,giftBoxes:0,experience:50,unlockedLevel:2,records:{1:{stars:3,bestTimeMs:26000}},relics:[],daily:{claimed:0,lastDate:''},subscribed:false,settings:{music:true,sound:true},receipts:['level:1']};
 try {
  await page.addInitScript(save=>{if(!localStorage.getItem('relic-moving.save.v1'))localStorage.setItem('relic-moving.save.v1',JSON.stringify(save));},fixture);
  await page.goto(process.env.UI_PREVIEW_URL||`http://127.0.0.1:${server.address().port}/`,{waitUntil:'networkidle'});await ready('home');
  // Reproduce an editor save that clears newly added NPC fields, without changing assets.
  await page.evaluate(async()=>{
   const {js}=await globalThis.System.import('cc'),Card=js.getClassByName('OrderCardView'),validate=Card.prototype.validate,seen=new WeakSet();
   globalThis.__NPC_RECOVERED__=[];
   Card.prototype.validate=function(){
    const first=!seen.has(this);if(first){seen.add(this);this.npc=null;}
    validate.call(this);
    if(first){if(this.npc.parent!==this.node)throw Error('NPC cross-bound to another order card');globalThis.__NPC_RECOVERED__.push({card:this.node.uuid,npc:this.npc.uuid});}
   };
  });
  await click({x:375,y:1375});await ready('gameplay');assert.equal((await state()).gameplay.chapterId,2,'home Start enters current second level');
  const recovered=await page.evaluate(()=>globalThis.__NPC_RECOVERED__);assert.equal(recovered.length,3);assert.equal(new Set(recovered.map(r=>r.npc)).size,3,'null fields recover to three independent local NPCs');
  await page.screenshot({path:path.join(out,'00-home-start-second-level.png')});
  await page.evaluate(()=>globalThis.__RELIC_DEBUG__.page('home'));await ready('home');await click({x:620,y:1600});await ready('levels');
  let list=(await state()).levels;assert.equal(list.cards.length,12);assert.deepEqual(list.cards.map(c=>c.id),Array.from({length:12},(_,i)=>i+1));assert.equal(list.cards[0].time,'00:26');assert.equal(list.cards[0].status,'★★★');assert(list.cards[1].current);assert.equal(list.cards[1].status,'待接单');assert(list.cards.slice(2).every(c=>c.locked&&!c.current));
  assert.deepEqual(list.pagination,{page:1,count:1,previousEnabled:false,nextEnabled:false});await page.screenshot({path:path.join(out,'01-current-and-locked.png')});
  await click(list.next);await click(list.previous);assert.equal((await state()).levels.pagination.page,1);
  await click(list.cards[2].point);assert.equal((await state()).route,'levels');await click(list.cards[3].point);assert.equal((await state()).route,'levels');
  await click(list.help);await page.waitForFunction(()=>globalThis.__RELIC_DEBUG__.state().dialog==='message');await page.waitForTimeout(200);await click({x:630,y:597});await page.waitForFunction(()=>!globalThis.__RELIC_DEBUG__.state().dialog);assert.equal((await state()).levels.cards.length,12,'refresh does not duplicate cards');
  await click(list.cards[1].point);await ready('gameplay');assert.equal((await state()).gameplay.chapterId,2);
  await page.evaluate(()=>globalThis.__RELIC_DEBUG__.page('levels'));await ready('levels');list=(await state()).levels;assert.equal(list.cards.length,12);await click(list.cards[0].point);await ready('gameplay');assert.equal((await state()).gameplay.chapterId,1);
  await page.evaluate(()=>globalThis.__RELIC_DEBUG__.page('levels'));await ready('levels');await click((await state()).levels.back);await ready('home');assert.equal((await state()).save.coins,100);
  const fresh={...fixture,coins:0,experience:0,unlockedLevel:1,records:{},receipts:[]};await page.evaluate(save=>localStorage.setItem('relic-moving.save.v1',JSON.stringify(save)),fresh);await page.reload({waitUntil:'networkidle'});await ready('home');await click({x:620,y:1600});await ready('levels');list=(await state()).levels;assert(list.cards[0].current);assert(list.cards.slice(1).every(c=>c.locked));assert.equal(list.cards[0].time,'--:--');await page.screenshot({path:path.join(out,'02-fresh-save.png')});
  assert.equal(errors.length,0,errors.join('\n'));fs.writeFileSync(path.join(out,'report.json'),JSON.stringify({passed:true,cardCount:12,reusableCardPrefab:true,reusablePaginationPrefab:true,recoveredNullNpcBindings:await page.evaluate(()=>globalThis.__NPC_RECOVERED__),checks:['home Start enters second level','null NPC bindings automatically recover within each card','completed stars and time','current marker follows save','locked and retired entries stay closed','single-page buttons disabled','help and repeated refresh','first and second level entry','back navigation','fresh-save states'],errors},null,2));console.log('PASS home second-level entry + cleared NPC binding recovery; modular level list, first/second level entry and navigation.');
 }catch(e){await page.screenshot({path:path.join(out,'FAILED.png')});console.error(JSON.stringify({route:(await state())?.route,errors:[...new Set(errors)]},null,2));throw e;}
 finally{await browser.close();server.close();}
})().catch(e=>{console.error(e);process.exitCode=1;server.close();});
