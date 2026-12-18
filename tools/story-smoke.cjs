// Actual Cocos canvas coverage for the complete seven-chapter story campaign.
const fs=require('node:fs'),path=require('node:path'),http=require('node:http'),assert=require('node:assert/strict');
const {chromium}=require(process.env.UI_PLAYWRIGHT_PATH||'playwright');
const root=path.resolve(__dirname,'..'),build=path.join(root,'build/web-mobile'),out=path.join(root,'.tmp/story-smoke');
fs.mkdirSync(out,{recursive:true});
const ts=require(process.env.TYPESCRIPT_PATH||'D:/CocosCreator/v3.8.8/resources/app.asar.unpacked/node_modules/typescript');
require.extensions['.ts']=(m,p)=>m._compile(ts.transpileModule(fs.readFileSync(p,'utf8'),{compilerOptions:{target:ts.ScriptTarget.ES2018,module:ts.ModuleKind.CommonJS}}).outputText,p);
const {CollectionModel}=require('../assets/scripts/core/CollectionModel.ts');
const campaign=require('../configs/story/story-chapters.json');
const mime={'.html':'text/html','.js':'text/javascript','.json':'application/json','.png':'image/png','.css':'text/css','.wasm':'application/wasm','.bin':'application/octet-stream'};
const server=http.createServer((req,res)=>{
 if(req.url==='/favicon.ico'){res.writeHead(204);res.end();return;}
 const pathname=decodeURIComponent(new URL(req.url,'http://localhost').pathname),p=path.resolve(build,'.'+(pathname==='/'?'/index.html':pathname));
 if(!p.startsWith(build+path.sep)){res.writeHead(403);res.end();return;}
 fs.readFile(p,(err,data)=>{if(err){res.writeHead(404);res.end();return;}res.setHeader('Content-Type',mime[path.extname(p)]||'application/octet-stream');res.end(data);});
});
(async()=>{
 await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
 const browser=await chromium.launch({channel:'msedge',headless:true,args:['--disable-gpu-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
 const context=await browser.newContext({viewport:{width:375,height:834},deviceScaleFactor:1}),page=await context.newPage();
 const errors=[],messages=[],seen={},requests=[];
 page.on('pageerror',e=>errors.push(e.message));page.on('console',m=>{if(m.type()==='error')errors.push(m.text());if(m.text().includes('[UI]'))messages.push(m.text());});page.on('request',r=>requests.push(r.url()));
 const state=()=>page.evaluate(()=>globalThis.__RELIC_DEBUG__?.state());
 async function ready(route,id=null,dialog=null){await page.waitForFunction(({route,id,dialog})=>{const s=globalThis.__RELIC_DEBUG__?.state();return s&&s.route===route&&s.dialog===dialog&&!s.loading&&(id===null||s.gameplay?.chapterId===id);},{route,id,dialog},{timeout:25000});}
 async function click(x,y){const r=await page.locator('canvas').boundingBox();await page.mouse.click(r.x+x/750*r.width,r.y+y/1668*r.height);}
 async function shot(name){await page.screenshot({path:path.join(out,name+'.png')});}
 async function drain(id){
  let guard=0;
  while((await state()).gameplay?.dialogue){
   assert(guard++<100);const line=(await state()).gameplay.dialogue;(seen[id]||(seen[id]=[])).push(line);
   await page.waitForTimeout(195);await click(630,1590);
  }
 }
 function pointFor(model,target){
  const safe=p=>[[0,0],[3,0],[-3,0],[0,3],[0,-3]].every(([dx,dy])=>model.pick({x:p.x+dx,y:p.y+dy})?.id===target.id);
  if(safe(target))return target;
  for(const poly of target.polygons){const xs=poly.map(p=>p.x),ys=poly.map(p=>p.y);
   for(let y=Math.min(...ys)+5;y<=Math.max(...ys);y+=6)for(let x=Math.min(...xs)+5;x<=Math.max(...xs);x+=6)if(safe({x,y}))return {x,y};
  }
  throw new Error('no clickable interior: '+target.id);
 }
 async function collect(model,target){
  if((await state()).gameplay.viewport){await click(190,320);await page.waitForTimeout(60);}
  const point=pointFor(model,target),expected=model.steps+1,map=(await state()).gameplay.boardToUi;await click(map.offsetX+point.x*map.scaleX,map.offsetY+point.y*map.scaleY);
  await page.waitForFunction(n=>{const g=globalThis.__RELIC_DEBUG__.state().gameplay;return g?.steps===n&&!g.busy;},expected,{timeout:8000});
  assert(model.collect(target.id).ok);
 }
 try{
  await page.goto(`http://127.0.0.1:${server.address().port}/`,{waitUntil:'networkidle'});await ready('home');
  assert(!requests.some(r=>r.includes('/assets/characters/')),'portraits remain lazy on the home page');
  await click(620,1600);await ready('levels');await click(135,410);
  for(const chapter of campaign.chapters){
   const id=chapter.id;await ready('gameplay',id);const assembly=(await state()).assembly;assert.equal(assembly.levelId,'chapter-'+String(id).padStart(2,'0'));assert.equal(assembly.uiProfile,'collection');await shot(`chapter-${id}-intro`);
   const before=(await state()).gameplay;await page.waitForTimeout(300);assert.equal((await state()).gameplay.elapsedMs,before.elapsedMs);
   assert.equal(before.steps,0);await drain(id);await shot(`chapter-${id}-map`);
   if((await state()).gameplay.hotspots.length){
    const game=(await state()).gameplay,h=game.hotspots[0],m=game.boardToUi;const hx=m.offsetX+(h.box[0]+h.box[2]/2)*m.scaleX,hy=m.offsetY+(h.box[1]+h.box[3]/2)*m.scaleY;
    await click(hx,hy);assert((await state()).gameplay.dialogue);await shot(`chapter-${id}-extra`);await drain(id);
    await click(hx,hy);assert.equal((await state()).gameplay.dialogue,null,'one-shot extra');
   }
   const game=(await state()).gameplay,model=new CollectionModel(game.board,game.orderDefinitions);let undo=false;
   while(model.status==='playing'){
    const target=model.hint();assert(target);
    if(target.id===chapter.essentialId)assert.equal(model.remaining,1,'essential object stays at the bottom until ordinary items are cleared');
    await collect(model,target);
    if(id===1&&!undo){undo=true;await click(70,320);await page.waitForFunction(()=>globalThis.__RELIC_DEBUG__.state().gameplay.steps===0);assert(model.undo());continue;}
    const s=(await state()).gameplay;
    if(s.dialogue){
     if(target.id===chapter.essentialId){assert(s.awakened);assert.equal((await state()).save.records[id],undefined,'no reward before awakening and farewell are read');await shot(`chapter-${id}-awakening`);}
     else assert.equal(model.status,'won','ordinary pickups do not trigger replacement tomb dialogue');
     await drain(id);
    }
   }
   assert.equal(model.status,'won');await ready('gameplay',id,'message');
   const won=await state();assert(won.save.records[id]);assert.equal(won.save.coins,id*100);assert.equal(won.save.unlockedLevel,Math.min(7,id+1));
   if(chapter.relicId)assert(won.save.relics.includes(chapter.relicId));await shot(`chapter-${id}-result`);
   console.log(`PASS chapter ${id}: ${chapter.title}, ${model.steps} actual canvas pickups, ${seen[id].length} dialogue pages`);
   await click(500,960);
  }
  await ready('home');assert.deepEqual((await state()).save.relics,['feeder','ticket','temple-key']);
  await click(370,1600);await ready('collection');await shot('collection-story-relics');
  await click(140,1605);await ready('home');await click(620,1600);await ready('levels');await shot('all-seven-cleared');
  await click(620,650);await ready('gameplay',6);await drain('failure-intro');
  for(let attempt=0;attempt<2;attempt++){
   const game=(await state()).gameplay,model=new CollectionModel(game.board,game.orderDefinitions);
   while(model.status==='playing'){
    const wrong=model.available().find(i=>!model.slots.some(s=>s&&s.kind===i.kind));assert(wrong);await collect(model,wrong);
   }
   assert.equal(model.status,'lost');const line=(await state()).gameplay.dialogue;
   assert.equal(line.speaker,attempt===0?'马面':'牛头');await shot('failure-'+attempt);await drain('failure-'+attempt);await ready('gameplay',6,'message');
   assert.equal((await state()).save.coins,700);
   if(attempt===0){await click(500,960);await ready('gameplay',6);await drain('retry-intro');}
  }
  await click(630,597);await ready('gameplay',6);await click(55,85);await ready('home');
  await page.reload({waitUntil:'networkidle'});await ready('home');const final=await state();assert.equal(final.save.unlockedLevel,7);assert.equal(Object.keys(final.save.records).length,7);assert.equal(final.save.coins,700);
  assert.equal(errors.length,0,JSON.stringify(errors));
  fs.writeFileSync(path.join(out,'report.json'),JSON.stringify({passed:true,chapters:7,pickups:campaign.chapters.reduce((sum,c)=>sum+c.items.length,0),checks:['all seven sequential chapters','full script pagination','dialogue pauses clock','lazy character expressions','once-only extras','undo','deepest essential objects','awakening before reward','two/three-stage transitions','three story relics','two rotating failure quips','retry without extra rewards','result dismissal can exit','reload persists all progress'],state:final,seen,messages,errors,requests},null,2));
  console.log('PASS seven-chapter Cocos story campaign; report and screenshots: '+out);
 }catch(e){await shot('FAILED');console.error(JSON.stringify({state:await state(),errors,messages},null,2));throw e;}
 finally{await browser.close();server.close();}
})().catch(e=>{console.error(e);process.exitCode=1;server.close();});
