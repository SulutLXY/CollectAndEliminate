const fs=require('node:fs'),path=require('node:path'),http=require('node:http'),assert=require('node:assert/strict');
const {chromium}=require(process.env.UI_PLAYWRIGHT_PATH||'playwright');
const pickMode=process.env.LIVESTREAM_PICK_MODE||'hint',pickSeed=Number(process.env.LIVESTREAM_PICK_SEED||1);assert(['hint','random','left','right','top'].includes(pickMode));
const root=path.resolve(__dirname,'..'),build=path.join(root,'build/web-mobile'),out=path.join(root,'docs/generated',pickMode==='hint'?'livestream-browser':'livestream-browser-'+pickMode);fs.mkdirSync(out,{recursive:true});
const ts=require(process.env.TYPESCRIPT_PATH||'D:/CocosCreator/v3.8.8/resources/app.asar.unpacked/node_modules/typescript');
require.extensions['.ts']=(m,f)=>m._compile(ts.transpileModule(fs.readFileSync(f,'utf8'),{compilerOptions:{target:ts.ScriptTarget.ES2018,module:ts.ModuleKind.CommonJS}}).outputText,f);
const {CollectionModel}=require('../assets/scripts/core/CollectionModel.ts');
const expectedBoard=require('./lib/collection-prefab-layout.cjs').definitions(JSON.parse(fs.readFileSync(path.join(root,'assets/bundles/LevelPart/level-livestream/prefabs/chapters/Level003.prefab'),'utf8')),require('../configs/levels/chapters/chapter-03.json').items);
const expectedItems=require('../configs/levels/chapters/chapter-03.json').items.length;
const sourceSize=require('../docs/generated/livestream-import.json').designSize;
const artSource=require('../docs/generated/livestream-import.json');
const presentation=require('../configs/levels/registry.json').levels.find(l=>l.id==='chapter-03').scenePresentation;
const lastPlayableLevel=Math.max(...require('../configs/levels/registry.json').levels.filter(l=>l.mode==='collection').map(l=>l.progressId));
const {initialSave}=require('../assets/scripts/domain/GameStore.ts');
const server=http.createServer((req,res)=>{if(req.url==='/favicon.ico'){res.writeHead(204);return res.end();}const p=path.resolve(build,'.'+(req.url==='/'?'/index.html':decodeURIComponent(req.url.split('?')[0])));if(!p.startsWith(build+path.sep)){res.writeHead(403);return res.end();}fs.readFile(p,(e,d)=>{if(e){res.writeHead(404);return res.end();}res.setHeader('Content-Type',({'.html':'text/html','.js':'text/javascript','.json':'application/json','.png':'image/png','.css':'text/css'})[path.extname(p)]||'application/octet-stream');res.end(d);});});
(async()=>{
 await new Promise(r=>server.listen(0,'127.0.0.1',r));const browser=await chromium.launch({channel:'msedge',headless:true,args:['--disable-gpu-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
 const page=await browser.newPage({viewport:{width:375,height:834},deviceScaleFactor:1}),errors=[];page.on('pageerror',e=>errors.push(e.message));page.on('console',m=>{if(m.type()==='error')errors.push(m.text());});
 const state=()=>page.evaluate(()=>globalThis.__RELIC_DEBUG__?.state());
 async function ready(route,dialog=null){await page.waitForFunction(({route,dialog})=>{const s=globalThis.__RELIC_DEBUG__?.state();return s?.route===route&&s.dialog===dialog&&!s.loading;},{route,dialog},{timeout:30000});}
 async function xy(x,y){const b=await page.locator('canvas').boundingBox();return {x:b.x+x/750*b.width,y:b.y+y/1668*b.height};}
 async function click(x,y){const p=await xy(x,y);await page.mouse.click(p.x,p.y);}
 async function menuAction(key){if(key==='hint'||key==='undo'){await page.evaluate(key=>globalThis.__RELIC_DEBUG__.gameplayAction(key),key);return;}const p=(await state()).gameplay.ui.settings;await click(p.x,p.y);await page.waitForFunction(()=>globalThis.__RELIC_DEBUG__.state().gameplay.settingsOpen);const target=(await state()).settings[key==='back'?'home':key==='continue'?'resume':key];await click(target.x,target.y);await page.waitForFunction(()=>!globalThis.__RELIC_DEBUG__.state().gameplay.settingsOpen);}
 async function drag(x,y,dx,dy){const a=await xy(x,y),b=await xy(x+dx,y+dy);await page.mouse.move(a.x,a.y);await page.mouse.down();await page.mouse.move(b.x,b.y,{steps:15});await page.mouse.up();}
 async function shot(name){await page.screenshot({path:path.join(out,name+'.png')});}
 async function drain(){for(let i=0;(await state()).gameplay?.dialogue;i++){assert(i<50);await page.waitForTimeout(210);await click(630,1590);}}
 try{
  const fixture=initialSave();fixture.unlockedLevel=3;fixture.records={'1':{stars:3,bestTimeMs:1000},'2':{stars:3,bestTimeMs:1000}};await page.addInitScript(save=>localStorage.setItem('relic-moving.save.v1',JSON.stringify(save)),fixture);
  await page.goto(`http://127.0.0.1:${server.address().port}/`,{waitUntil:'networkidle'});await ready('home');await click(375,1375);await ready('gameplay');
  assert.equal((await state()).assembly.scenePrefab,'prefabs/chapters/Level003');await shot('01-intro');await drain();
  let game=(await state()).gameplay;const initialScale=game.viewport.scale;assert(initialScale>0);assert(Math.abs(game.boardToUi.scaleX-initialScale)<1e-6);assert(Math.abs(game.boardToUi.scaleY-initialScale)<1e-6);if(presentation==='native-pan')assert.equal(initialScale,1);assert.equal(game.board.length,expectedItems);await shot('02-native-center');
  for(const actual of game.board){const expected=expectedBoard.find(i=>i.id===actual.id);assert(expected);assert.equal(actual.kind,expected.kind);assert.equal(actual.order,expected.order);assert(Math.abs(actual.x-expected.x)<.01&&Math.abs(actual.y-expected.y)<.01,'authored center '+actual.id);assert.equal(actual.hitPolygons.length,expected.hitPolygons.length);actual.hitPolygons.forEach((poly,i)=>poly.forEach((p,j)=>assert(Math.abs(p.x-expected.hitPolygons[i][j].x)<.01&&Math.abs(p.y-expected.hitPolygons[i][j].y)<.01,'authored contour '+actual.id)));}
  await drag(375,700,220,50);game=(await state()).gameplay;assert(game.viewport.position.x>150,'native viewport pans');assert.equal(game.steps,0,'drag never picks an item');await shot('03-native-pan');
  game=(await state()).gameplay;
  const model=new CollectionModel(game.board,game.orderDefinitions);let undone=false,peakTray=0,miscScreenshot=false;
  const planned=pickMode==='hint'?null:require('./lib/collection-order-difficulty.cjs').evaluator(game.board).run(game.orderDefinitions,pickMode,pickSeed,true).steps;
  while(model.status==='playing'){
   const target=planned?model.get(planned[model.steps].id):model.hint();assert(target);
   if(pickMode==='hint')await menuAction('hint');else await page.evaluate(async id=>{const cc=await globalThis.System.import('cc'),session=cc.director.getScene().getComponentInChildren(cc.js.getClassByName('GameplaySession'));session.sceneView.showHint(id);},target.id);
   await page.waitForTimeout(60);game=(await state()).gameplay;
   if(target.kind==='misc'&&!miscScreenshot){miscScreenshot=true;await shot('06-misc-collection');}
   const map=game.boardToUi;const pixel=p=>({x:(Math.round((map.offsetX+p.x*map.scaleX)/2)*2-map.offsetX)/map.scaleX,y:(Math.round((map.offsetY+p.y*map.scaleY)/2)*2-map.offsetY)/map.scaleY});
   const safe=p=>[[0,0],[.4,0],[-.4,0],[0,.4],[0,-.4]].every(([dx,dy])=>model.pick({x:p.x+dx,y:p.y+dy})?.id===target.id);
   let point=safe(pixel(target))?pixel(target):null;
   for(const poly of target.polygons){if(point)break;const xs=poly.map(p=>p.x),ys=poly.map(p=>p.y);for(let y=Math.min(...ys)+.5;y<Math.max(...ys)&&!point;y+=.5)for(let x=Math.min(...xs)+.5;x<Math.max(...xs);x+=.5)if(safe(pixel({x,y}))){point=pixel({x,y});break;}}
   assert(point,'clickable '+target.id);const x=map.offsetX+point.x*map.scaleX,y=map.offsetY+point.y*map.scaleY;assert(x>=0&&x<=750&&y>=game.ui.scene.y&&y<=game.ui.scene.y+game.ui.scene.height,'hint reveals target inside native viewport');
   const expected=model.steps+1;await click(x,y);try{await page.waitForFunction(n=>{const g=globalThis.__RELIC_DEBUG__.state().gameplay;return g.steps===n&&!g.busy;},expected,{timeout:8000});}catch(e){throw new Error(JSON.stringify({id:target.id,point,ui:{x,y},expected,actual:(({steps,busy,dialogue,viewport})=>({steps,busy,dialogue,viewport}))((await state()).gameplay)}),{cause:e});}assert(model.collect(target.id).ok);peakTray=Math.max(peakTray,model.tray.length);
   if(!undone){undone=true;await menuAction('undo');assert(model.undo());await page.waitForFunction(()=>globalThis.__RELIC_DEBUG__.state().gameplay.steps===0);await shot('04-undo');}
   if((await state()).gameplay.dialogue)await drain();
  }
  assert.equal(model.status,'won');assert.equal(model.remaining,0);assert.equal(model.steps,expectedItems);await ready('gameplay','success');await shot('05-cleared');assert.equal((await state()).save.unlockedLevel,Math.min(4,lastPlayableLevel));assert.equal(errors.length,0,errors.join('\n'));
  fs.writeFileSync(path.join(out,'report.json'),JSON.stringify({passed:true,pickMode,pickSeed,sourceMode:artSource.sourceMode,sceneScale:initialScale,scenePresentation:presentation,sourceSize,collectibleInstances:expectedItems,categories:Object.keys(require('../assets/bundles/LevelPart/level-livestream/configs/scene-items.json').stock).length,orders:game.orderDefinitions.length,pickups:model.steps,remaining:model.remaining,peakTray,authoredPositionsAndContoursMatch:true,dragSuppressesPick:true,hintRevealsOffscreenTarget:true,undo:true,firstClearUnlock:Math.min(4,lastPlayableLevel),lastPlayableLevel,errors},null,2));console.log('PASS livestream ('+pickMode+'): '+model.steps+' items fully cleared, pan and undo; peak tray '+peakTray+'/7.');
 }catch(e){try{await shot('FAILED');}catch{}let failedState;try{failedState=await state();}catch{}fs.writeFileSync(path.join(out,'report.json'),JSON.stringify({passed:false,error:e.message,errors,state:failedState},null,2));throw e;}finally{await browser.close();server.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
