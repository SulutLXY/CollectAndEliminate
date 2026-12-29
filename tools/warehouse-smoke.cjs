const fs=require('node:fs'),path=require('node:path'),http=require('node:http'),assert=require('node:assert/strict');
if(require('../configs/levels/warehouse-collection.json').layoutRevision==='saved-prefab'){require('./warehouse-current-smoke.cjs');return;}
const {chromium}=require(process.env.UI_PLAYWRIGHT_PATH||'playwright');
const root=path.resolve(__dirname,'..'),build=path.join(root,'build/web-mobile'),out=path.join(root,'docs/generated/warehouse-browser');fs.mkdirSync(out,{recursive:true});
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
  await page.goto(`http://127.0.0.1:${server.address().port}/`,{waitUntil:'networkidle'});await ready('home');
  await click(620,1600);await ready('levels');await click(135,410);await ready('gameplay');
  assert.equal((await state()).assembly.scenePrefab,'prefabs/chapters/Level001');await shot('01-intro');await drain();
  let game=(await state()).gameplay;assert.equal(game.viewport.scale,1);assert.equal(game.boardToUi.scaleX,1);assert.equal(game.boardToUi.scaleY,1);assert.equal(game.board.length,expectedItems);await shot('02-native-center');
  assert.deepEqual(game.ui.orders.map(o=>o.locked),[false,false,true]);assert(game.ui.orders[0].target.x<game.ui.orders[1].target.x&&game.ui.orders[1].target.x<game.ui.orders[2].target.x,'orders bind left to right independently');
  assert.notEqual(game.ui.orders[0].text,game.ui.orders[1].text,'repeated child names have independent order text');assert([...game.ui.tray,...game.ui.orders.map(o=>o.target)].every(p=>p.y<game.ui.scene.y||p.y>game.ui.scene.y+game.ui.scene.height),'authored tray and order targets stay outside the playable scene');
  const gear=game.ui.settings;await click(gear.x,gear.y);await page.waitForFunction(()=>globalThis.__RELIC_DEBUG__.state().gameplay.settingsOpen);const paused=(await state()).gameplay.elapsedMs;await page.waitForTimeout(400);assert.equal((await state()).gameplay.elapsedMs,paused,'settings pauses time');const resume=(await state()).settings.resume;await click(resume.x,resume.y);
  await drag(375,700,220,50);game=(await state()).gameplay;assert(game.viewport.position.x>150,'native viewport pans');assert.equal(game.steps,0,'drag never picks an item');await shot('03-native-pan');
  const trayModel=new CollectionModel(game.board,game.orderDefinitions),area=game.ui.scene,map=game.boardToUi;
  const wrong=trayModel.available().find(i=>!trayModel.slots.some(s=>s?.kind===i.kind)&&trayModel.pick(i)?.id===i.id&&map.offsetX+i.x>20&&map.offsetX+i.x<730&&map.offsetY+i.y>area.y+20&&map.offsetY+i.y<area.y+area.height-20);
  assert(wrong,'visible non-order item for tray test');await click(map.offsetX+wrong.x,map.offsetY+wrong.y);await page.waitForFunction(()=>{const g=globalThis.__RELIC_DEBUG__.state().gameplay;return g.steps===1&&!g.busy;});
  game=(await state()).gameplay;assert.deepEqual(game.tray,[wrong.id]);assert.deepEqual(game.ui.trayIcons[0],game.ui.tray[0],'item centered in visible tray slot');assert(game.ui.trayFits.every(Boolean),'thumbnail dimensions stay inside visible slots');
  await shot('03-tray-item');await click(game.ui.tray[0].x,game.ui.tray[0].y);assert.equal((await state()).gameplay.steps,1,'tray does not click through');await menuAction('undo');assert.equal((await state()).gameplay.steps,0);assert.equal((await state()).gameplay.tray.length,0);
  const markerModel=new CollectionModel(game.board,game.orderDefinitions),markerChecks=[];
  for(const marker of markerModel.items.filter(item=>item.kind==='marker')){
   let collected=0;
   async function collectMarkerOrBlocker(target){
   for(const id of [...target.blockers])await collectMarkerOrBlocker(markerModel.get(id));
   const safe=p=>[[0,0],[3,0],[-3,0],[0,3],[0,-3]].every(([dx,dy])=>markerModel.pick({x:p.x+dx,y:p.y+dy})?.id===target.id);
   let point=safe(target)?{x:target.x,y:target.y}:null;
   for(const poly of target.polygons){if(point)break;const xs=poly.map(p=>p.x),ys=poly.map(p=>p.y);for(let y=Math.min(...ys)+3;y<Math.max(...ys)&&!point;y++)for(let x=Math.min(...xs)+3;x<Math.max(...xs);x++)if(safe({x,y})){point={x,y};break;}}
   assert(point,'marker has an exposed opaque hit area '+target.id);
   for(let n=0;n<8;n++){
    game=(await state()).gameplay;const map=game.boardToUi,x=map.offsetX+point.x,y=map.offsetY+point.y;
    const area=game.ui.scene,cy=area.y+area.height/2;
    if(x>=45&&x<=705&&y>=area.y+30&&y<=area.y+area.height-30)break;
    await drag(375,cy,Math.max(-220,Math.min(220,375-x)),Math.max(-220,Math.min(220,cy-y)));
    await page.waitForTimeout(80);
   }
   game=(await state()).gameplay;const map=game.boardToUi,x=map.offsetX+point.x,y=map.offsetY+point.y;
   assert(x>=0&&x<=750&&y>=game.ui.scene.y&&y<=game.ui.scene.y+game.ui.scene.height,'marker revealed '+target.id);
   const expected=markerModel.steps+1;await click(x,y);try{await page.waitForFunction(n=>{const g=globalThis.__RELIC_DEBUG__.state().gameplay;return g.steps===n&&!g.busy;},expected,{timeout:5000});}catch(e){const g=(await state()).gameplay;throw new Error(JSON.stringify({id:target.id,kind:target.kind,x,y,expected,steps:g.steps,busy:g.busy,dialogue:g.dialogue}),{cause:e});}
   assert(markerModel.collect(target.id).ok);collected++;await drain();
   }
   await collectMarkerOrBlocker(marker);await shot('marker-'+markerChecks.length);
   while(collected--){await menuAction('undo');assert(markerModel.undo());await page.waitForFunction(n=>{const g=globalThis.__RELIC_DEBUG__.state().gameplay;return g.steps===n&&!g.busy;},markerModel.steps);await page.waitForTimeout(60);}
   markerChecks.push(marker.id);
  }
  assert.equal(markerChecks.length,expectedMarkers);game=(await state()).gameplay;
  const model=new CollectionModel(game.board,game.orderDefinitions);let undone=false,peakTray=0,miscScreenshot=false;
  while(model.status==='playing'){
   const target=model.hint();assert(target);await menuAction('hint');await page.waitForTimeout(60);game=(await state()).gameplay;
   if(target.kind==='misc'&&!miscScreenshot){miscScreenshot=true;await shot('06-misc-collection');}
   const safe=p=>[[0,0],[2,0],[-2,0],[0,2],[0,-2]].every(([dx,dy])=>model.pick({x:p.x+dx,y:p.y+dy})?.id===target.id);
   let point=safe(target)?{x:target.x,y:target.y}:null;
   for(const poly of target.polygons){if(point)break;const xs=poly.map(p=>p.x),ys=poly.map(p=>p.y);for(let y=Math.min(...ys)+2;y<Math.max(...ys)&&!point;y+=2)for(let x=Math.min(...xs)+2;x<Math.max(...xs);x+=2)if(safe({x,y})){point={x,y};break;}}
   assert(point,'clickable '+target.id);const map=game.boardToUi,x=map.offsetX+point.x,y=map.offsetY+point.y;assert(x>=0&&x<=750&&y>=game.ui.scene.y&&y<=game.ui.scene.y+game.ui.scene.height,'hint reveals target inside native viewport');
   const expected=model.steps+1;await click(x,y);await page.waitForFunction(n=>{const g=globalThis.__RELIC_DEBUG__.state().gameplay;return g.steps===n&&!g.busy;},expected,{timeout:8000});assert(model.collect(target.id).ok);peakTray=Math.max(peakTray,model.tray.length);
   if(!undone){undone=true;await menuAction('undo');assert(model.undo());await page.waitForFunction(()=>globalThis.__RELIC_DEBUG__.state().gameplay.steps===0);await shot('04-undo');}
   if((await state()).gameplay.dialogue)await drain();
  }
  assert.equal(model.status,'won');assert.equal(model.remaining,0);assert.equal(model.steps,expectedItems);await ready('gameplay','success');await shot('05-cleared');assert.equal((await state()).save.unlockedLevel,2);assert.equal(errors.length,0,errors.join('\n'));
  fs.writeFileSync(path.join(out,'report.json'),JSON.stringify({passed:true,nativeSceneScale:1,sourceSize:[1254,1254],collectibleInstances:expectedItems,markerPickAndUndoChecks:markerChecks,pickups:model.steps,remaining:model.remaining,peakTray,miscCollectibles:model.items.filter(i=>i.kind==='misc').length,dragSuppressesPick:true,hintRevealsOffscreenTarget:true,undo:true,firstClearUnlock:2,errors},null,2));console.log('PASS native warehouse: '+model.steps+' items fully cleared, misc collection, '+markerChecks.length+' marker checks, pan, undo and unlock; peak tray '+peakTray+'/7.');
 }catch(e){await shot('FAILED');console.error(JSON.stringify({state:await state(),errors},null,2));throw e;}finally{await browser.close();server.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
