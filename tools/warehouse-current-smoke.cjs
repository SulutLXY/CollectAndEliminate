// Actual clicks against the saved portrait warehouse, with scale-aware hit coordinates.
const fs=require('node:fs'),path=require('node:path'),http=require('node:http'),assert=require('node:assert/strict');
const {chromium}=require(process.env.UI_PLAYWRIGHT_PATH||'playwright');
const {definitions}=require('./lib/collection-prefab-layout.cjs');
const {CollectionModel}=require('../assets/scripts/core/CollectionModel.ts');
const root=path.resolve(__dirname,'..'),build=path.join(root,'build/web-mobile'),out=path.join(root,'docs/generated/warehouse-browser');fs.mkdirSync(out,{recursive:true});
const cfg=require('../configs/levels/chapters/chapter-01.json'),expected=definitions(JSON.parse(fs.readFileSync(path.join(root,'assets/bundles/LevelPart/level-warehouse/prefabs/chapters/Level001.prefab'),'utf8')),cfg.items);
const server=http.createServer((req,res)=>{if(req.url==='/favicon.ico'){res.writeHead(204);return res.end();}const file=path.resolve(build,'.'+(req.url==='/'?'/index.html':decodeURIComponent(req.url.split('?')[0])));if(!file.startsWith(build+path.sep)){res.writeHead(403);return res.end();}fs.readFile(file,(err,data)=>{if(err){res.writeHead(404);return res.end();}res.setHeader('Content-Type',({'.html':'text/html','.js':'text/javascript','.json':'application/json','.png':'image/png','.jpg':'image/jpeg','.css':'text/css'})[path.extname(file)]||'application/octet-stream');res.end(data);});});
(async()=>{
 await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));const browser=await chromium.launch({channel:'msedge',headless:true,args:['--disable-gpu-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
 const page=await browser.newPage({viewport:{width:375,height:834},deviceScaleFactor:1}),errors=[];
 page.on('pageerror',e=>errors.push(e.message));page.on('console',m=>{if(m.type()==='error')errors.push(m.text());});
 const state=()=>page.evaluate(()=>globalThis.__RELIC_DEBUG__?.state());
 const ready=(route,dialog=null)=>page.waitForFunction(({route,dialog})=>{const s=globalThis.__RELIC_DEBUG__?.state();return s?.route===route&&s.dialog===dialog&&!s.loading;},{route,dialog},{timeout:30000});
 async function xy(x,y){const b=await page.locator('canvas').boundingBox();return {x:b.x+x/750*b.width,y:b.y+y/1668*b.height};}
 async function click(x,y){const p=await xy(x,y);await page.mouse.click(p.x,p.y);}
 async function shot(name){await page.screenshot({path:path.join(out,name+'.png')});}
 async function drain(){for(let i=0;(await state()).gameplay?.dialogue;i++){assert(i<60);await page.waitForTimeout(210);await click(630,1590);}}
 async function action(key){await page.evaluate(k=>globalThis.__RELIC_DEBUG__.gameplayAction(k),key);}
 try{
  await page.goto(`http://127.0.0.1:${server.address().port}/`,{waitUntil:'networkidle'});await ready('home');await click(620,1600);await ready('levels');await click(135,410);await ready('gameplay');
  assert.equal((await state()).assembly.scenePrefab,'prefabs/chapters/Level001');await drain();let game=(await state()).gameplay;assert.equal(game.board.length,cfg.items.length);
  const scale=game.boardToUi.scaleX;assert(scale>0);assert(Math.abs(scale-game.boardToUi.scaleY)<1e-6);
  for(const actual of game.board){const item=expected.find(i=>i.id===actual.id);assert(item);assert.equal(item.kind,actual.kind);assert.equal(item.order,actual.order);assert(Math.abs(item.x-actual.x)<.01&&Math.abs(item.y-actual.y)<.01);assert.equal(actual.hitPolygons.length,item.hitPolygons.length);actual.hitPolygons.forEach((poly,i)=>poly.forEach((p,j)=>assert(Math.abs(p.x-item.hitPolygons[i][j].x)<.01&&Math.abs(p.y-item.hitPolygons[i][j].y)<.01)));}
  await shot('02-current-center');const start=await xy(375,900),end=await xy(575,980);await page.mouse.move(start.x,start.y);await page.mouse.down();await page.mouse.move(end.x,end.y,{steps:12});await page.mouse.up();game=(await state()).gameplay;
  assert(game.viewport.position.x>0,'overflow permits horizontal movement');assert(Math.abs(game.viewport.position.y)<.01,'fitted vertical axis locks');assert.equal(game.steps,0,'drag does not collect');await shot('03-current-pan');
  const gear=game.ui.settings;await click(gear.x,gear.y);await page.waitForFunction(()=>globalThis.__RELIC_DEBUG__.state().gameplay.settingsOpen);const paused=(await state()).gameplay.elapsedMs;await page.waitForTimeout(250);assert.equal((await state()).gameplay.elapsedMs,paused);const resume=(await state()).settings.resume;await click(resume.x,resume.y);
  const zoom=await page.evaluate(async()=>{const cc=await globalThis.System.import('cc'),session=cc.director.getScene().getComponentInChildren(cc.js.getClassByName('GameplaySession')),v=session.sceneView.root.parent.getComponent(cc.js.getClassByName('ChapterViewport'));v.setZoom(2);const result=v.snapshot();v.setZoom(1);return result;});assert.equal(zoom.zoom,2);assert(Math.abs(zoom.scale-2*scale)<.0001);
  game=(await state()).gameplay;const model=new CollectionModel(game.board,game.orderDefinitions);let undone=false,peakTray=0;
  while(model.status==='playing'){
   const target=model.hint();assert(target);await action('hint');await page.waitForTimeout(60);game=(await state()).gameplay;const map=game.boardToUi;
   const pixel=p=>({x:(Math.round((map.offsetX+p.x*map.scaleX)/2)*2-map.offsetX)/map.scaleX,y:(Math.round((map.offsetY+p.y*map.scaleY)/2)*2-map.offsetY)/map.scaleY});
   const safe=p=>[[0,0],[.4,0],[-.4,0],[0,.4],[0,-.4]].every(([dx,dy])=>model.pick({x:p.x+dx,y:p.y+dy})?.id===target.id);
   let point=safe(pixel(target))?pixel(target):null;
   for(const poly of target.polygons){if(point)break;const xs=poly.map(p=>p.x),ys=poly.map(p=>p.y);for(let y=Math.min(...ys)+.5;y<Math.max(...ys)&&!point;y+=.5)for(let x=Math.min(...xs)+.5;x<Math.max(...xs);x+=.5)if(safe(pixel({x,y}))){point=pixel({x,y});break;}}
   assert(point,'opaque click area '+target.id);const x=map.offsetX+point.x*map.scaleX,y=map.offsetY+point.y*map.scaleY;assert(x>=0&&x<=750&&y>=game.ui.scene.y&&y<=game.ui.scene.y+game.ui.scene.height,'hint reveals '+target.id);
   await click(x,y);await page.waitForFunction(n=>{const g=globalThis.__RELIC_DEBUG__.state().gameplay;return g.steps===n&&!g.busy;},model.steps+1,{timeout:8000});assert(model.collect(target.id).ok);peakTray=Math.max(peakTray,model.tray.length);
   if(!undone){undone=true;await action('undo');assert(model.undo());await page.waitForFunction(()=>globalThis.__RELIC_DEBUG__.state().gameplay.steps===0);}
   await drain();
  }
  assert.equal(model.status,'won');assert.equal(model.remaining,0);await ready('gameplay','success');await shot('05-cleared');assert.equal((await state()).save.unlockedLevel,2);assert.equal(errors.length,0,errors.join('\n'));
  fs.writeFileSync(path.join(out,'report.json'),JSON.stringify({passed:true,designSize:require('../configs/levels/warehouse-collection.json').sceneSize,collectibles:model.steps,orders:cfg.orders.length,stock:require('../assets/bundles/LevelPart/level-warehouse/configs/scene-items.json').stock,scale,peakTray,positionsAndContoursMatchPrefab:true,zoom2:true,panAxisLocks:true,dragDoesNotCollect:true,settingsPause:true,undo:true,firstClearUnlock:2,errors},null,2)+'\n');
  console.log(`PASS saved warehouse: ${model.steps} items cleared, ${cfg.orders.length} orders, peak tray ${peakTray}/7; level-list entry, authored transforms/contours, 2x zoom, pan, pause, undo and unlock.`);
 }catch(e){await shot('FAILED');fs.writeFileSync(path.join(out,'report.json'),JSON.stringify({passed:false,error:e.message,errors,state:await state()},null,2)+'\n');throw e;}finally{await browser.close();server.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
