const fs=require('node:fs'),path=require('node:path'),http=require('node:http'),assert=require('node:assert/strict');
const {chromium}=require(process.env.UI_PLAYWRIGHT_PATH||'playwright');
const root=path.resolve(__dirname,'..'),build=path.join(root,'build/web-mobile'),out=path.join(root,process.env.UI_PREVIEW_URL?'docs/generated/npc-receipt-preview-browser':'docs/generated/npc-receipt-browser');fs.mkdirSync(out,{recursive:true});
const ts=require(process.env.TYPESCRIPT_PATH||'D:/CocosCreator/v3.8.8/resources/app.asar.unpacked/node_modules/typescript');
require.extensions['.ts']=(m,f)=>m._compile(ts.transpileModule(fs.readFileSync(f,'utf8'),{compilerOptions:{target:ts.ScriptTarget.ES2018,module:ts.ModuleKind.CommonJS}}).outputText,f);
const {CollectionModel}=require('../assets/scripts/core/CollectionModel.ts');
const expectedItems=require('../configs/levels/chapters/chapter-01.json').items.length;
const expectedMarkers=require('../configs/levels/chapters/chapter-01.json').items.filter(item=>item.kind==='marker').length;
const server=http.createServer((req,res)=>{if(req.url==='/favicon.ico'){res.writeHead(204);return res.end();}const p=path.resolve(build,'.'+(req.url==='/'?'/index.html':decodeURIComponent(req.url.split('?')[0])));if(!p.startsWith(build+path.sep)){res.writeHead(403);return res.end();}fs.readFile(p,(e,d)=>{if(e){res.writeHead(404);return res.end();}res.setHeader('Content-Type',({'.html':'text/html','.js':'text/javascript','.json':'application/json','.png':'image/png','.css':'text/css'})[path.extname(p)]||'application/octet-stream');res.end(d);});});
(async()=>{
 await new Promise(r=>server.listen(0,'127.0.0.1',r));const browser=await chromium.launch({channel:'msedge',headless:true,args:['--disable-gpu-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
 const page=await browser.newPage({viewport:{width:375,height:834},deviceScaleFactor:1}),errors=[];page.on('pageerror',e=>errors.push(e.message));page.on('console',m=>{if(m.type()==='error')errors.push(m.text());});
 const state=()=>page.evaluate(()=>globalThis.__RELIC_DEBUG__?.state());
 async function ready(route,dialog=null){await page.waitForFunction(({route,dialog})=>{const s=globalThis.__RELIC_DEBUG__?.state();return s?.route===route&&s.dialog===dialog&&!s.loading;},{route,dialog},{timeout:30000});}
 async function xy(x,y){const b=await page.locator('canvas').boundingBox();return {x:b.x+x/750*b.width,y:b.y+y/1668*b.height};}
 async function click(x,y){const p=await xy(x,y);await page.mouse.click(p.x,p.y);}
 async function menuAction(key){if(key==='hint'||key==='undo'){await page.evaluate(key=>globalThis.__RELIC_DEBUG__.gameplayAction(key),key);return;}const s=await state(),p=s.gameplay.ui.settings;await click(p.x,p.y);await page.waitForFunction(()=>globalThis.__RELIC_DEBUG__.state().gameplay.settingsOpen);const target=(await state()).settings[key==='back'?'home':key==='continue'?'resume':key];assert(target,'menu action '+key);await click(target.x,target.y);await page.waitForFunction(()=>!globalThis.__RELIC_DEBUG__.state().gameplay.settingsOpen);}
 async function drag(x,y,dx,dy){const a=await xy(x,y),b=await xy(x+dx,y+dy);await page.mouse.move(a.x,a.y);await page.mouse.down();await page.mouse.move(b.x,b.y,{steps:15});await page.mouse.up();}
 async function shot(name){await page.screenshot({path:path.join(out,name+'.png')});}
 async function drain(){for(let i=0;(await state()).gameplay?.dialogue;i++){assert(i<50);await page.waitForTimeout(210);await click(630,1590);}}

 try{
  await page.goto(process.env.UI_PREVIEW_URL||'http://127.0.0.1:'+server.address().port+'/',{waitUntil:'networkidle'});await ready('home');
  await click(620,1600);await ready('levels');await click(135,410);await ready('gameplay');await drain();
  let g=(await state()).gameplay;const model=new CollectionModel(g.board,g.orderDefinitions),deliveries=[];let visiblePulse=false,buffered=false;
  const counts=()=>page.evaluate(()=>globalThis.__RELIC_DEBUG__.state().gameplay.ui.orders.map(o=>o.receipt.plays));
  async function idle(){await page.waitForFunction(()=>globalThis.__RELIC_DEBUG__.state().gameplay.ui.orders.every(o=>!o.receipt.playing&&!o.receipt.pending&&!o.receipt.queued),null,{timeout:15000});}
  async function take(target){
   await idle();const before=await counts();await menuAction('hint'); // Hint positions the target for ordinary order picks.
   // Explicitly reveal our chosen item when it differs from the model hint.
   const safe=p=>[[0,0],[2,0],[-2,0],[0,2],[0,-2]].every(([dx,dy])=>model.pick({x:p.x+dx,y:p.y+dy})?.id===target.id);
   let point=safe(target)?target:null;
   for(const poly of target.polygons){if(point)break;const xs=poly.map(p=>p.x),ys=poly.map(p=>p.y);for(let y=Math.min(...ys)+2;y<Math.max(...ys)&&!point;y+=2)for(let x=Math.min(...xs)+2;x<Math.max(...xs);x+=2)if(safe({x,y})){point={x,y};break;}}
   assert(point,'opaque click point '+target.id);
   for(let i=0;i<12;i++){
    g=(await state()).gameplay;const m=g.boardToUi,a=g.ui.scene,x=m.offsetX+point.x,y=m.offsetY+point.y,cy=a.y+a.height/2;
    if(x>=35&&x<=715&&y>=a.y+25&&y<=a.y+a.height-25)break;
    await drag(375,cy,Math.max(-230,Math.min(230,375-x)),Math.max(-230,Math.min(230,cy-y)));await page.waitForTimeout(60);
   }
   g=(await state()).gameplay;await click(g.boardToUi.offsetX+point.x,g.boardToUi.offsetY+point.y);
   const result=model.collect(target.id);assert(result.ok);deliveries.push(...result.deliveries);buffered ||= result.deliveries.some(d=>d.fromTray);
   await page.waitForFunction(n=>{const g=globalThis.__RELIC_DEBUG__.state().gameplay;return g.steps===n&&!g.busy;},model.steps);
   if(result.deliveries.length&&!visiblePulse){
    await page.waitForFunction(()=>globalThis.__RELIC_DEBUG__.state().gameplay.ui.orders.some(o=>Math.abs(o.receipt.scale.x-0.4)>0.002),null,{timeout:2000});visiblePulse=true;await shot('01-receiving');
   }
   await idle();const after=await counts();assert.deepEqual(after,before.map((n,i)=>n+result.deliveries.filter(d=>d.slot===i).length),'one pulse for each actual recipient '+target.id);
   const cards=(await state()).gameplay.ui.orders;assert(cards.every(o=>Math.abs(o.receipt.scale.x-0.4)<1e-6&&Math.abs(o.receipt.scale.y-0.4)<1e-6&&o.receipt.scale.z===1),'NPC authored scale restored');assert.equal(cards[2].receipt.plays,0,'locked NPC never pulses');
   await drain();
  }
  const wrong=model.available().find(i=>!model.slots.some(o=>o?.kind===i.kind));assert(wrong);await take(wrong);assert.deepEqual(await counts(),[0,0,0],'tray entry does not pulse');
  while(model.status==='playing')await take(model.hint());
  assert.equal(model.status,'won');assert.equal(deliveries.length,expectedItems);assert(visiblePulse);assert(buffered,'buffered items are promoted with recipient feedback');assert.equal(errors.length,0,errors.join('\n'));
  await shot('02-complete');fs.writeFileSync(path.join(out,'report.json'),JSON.stringify({passed:true,pickups:model.steps,deliveries,visiblePulse,buffered,authoredScaleRestored:true,lockedNpcSilent:true,errors},null,2));console.log('PASS NPC receipt: '+deliveries.length+' individual deliveries, direct + buffered, visible authored clip, exact scale restore, locked/tray silent.');
 }catch(e){try{await shot('FAILED');}catch{}console.error(JSON.stringify({state:await state().catch(()=>null),errors},null,2));throw e;}finally{await browser.close();server.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
