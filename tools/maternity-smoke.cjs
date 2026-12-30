const fs=require('node:fs'),path=require('node:path'),http=require('node:http'),assert=require('node:assert/strict');
const {chromium}=require(process.env.UI_PLAYWRIGHT_PATH||'playwright');
const root=path.resolve(__dirname,'..'),build=path.join(root,'build/web-mobile'),out=path.join(root,'docs/generated/maternity-browser');fs.mkdirSync(out,{recursive:true});
const ts=require(process.env.TYPESCRIPT_PATH||'D:/CocosCreator/v3.8.8/resources/app.asar.unpacked/node_modules/typescript');
require.extensions['.ts']=(m,f)=>m._compile(ts.transpileModule(fs.readFileSync(f,'utf8'),{compilerOptions:{target:ts.ScriptTarget.ES2018,module:ts.ModuleKind.CommonJS}}).outputText,f);
const {CollectionModel}=require('../assets/scripts/core/CollectionModel.ts');
const expectedItems=require('../configs/levels/chapters/chapter-06.json').items.length;
const sourceSize=require('../docs/generated/maternity-import.json').designSize;
const artSource=require('../docs/generated/maternity-import.json');
const presentation=require('../configs/levels/registry.json').levels.find(l=>l.id==='chapter-06').scenePresentation;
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
  const fixture=initialSave();fixture.unlockedLevel=6;fixture.records={"1": {"stars": 3, "bestTimeMs": 1000}, "2": {"stars": 3, "bestTimeMs": 1000}, "3": {"stars": 3, "bestTimeMs": 1000}, "4": {"stars": 3, "bestTimeMs": 1000}, "5": {"stars": 3, "bestTimeMs": 1000}};await page.addInitScript(save=>localStorage.setItem('relic-moving.save.v1',JSON.stringify(save)),fixture);
  await page.goto(`http://127.0.0.1:${server.address().port}/`,{waitUntil:'networkidle'});await ready('home');await click(375,1375);await ready('gameplay');
  assert.equal((await state()).assembly.scenePrefab,'prefabs/chapters/Level006');await shot('01-intro');await drain();
  let game=(await state()).gameplay;const initialScale=game.viewport.scale;assert(initialScale>0);assert(Math.abs(game.boardToUi.scaleX-initialScale)<1e-6);assert(Math.abs(game.boardToUi.scaleY-initialScale)<1e-6);if(presentation==='native-pan')assert.equal(initialScale,1);assert.equal(game.board.length,expectedItems);await shot('02-native-center');
  await drag(375,700,220,50);game=(await state()).gameplay;assert(game.viewport.position.x>150,'native viewport pans');assert.equal(game.steps,0,'drag never picks an item');await shot('03-native-pan');
  const zoomPoint=await xy(375,900);await page.mouse.move(zoomPoint.x,zoomPoint.y);await page.mouse.wheel(0,-1200);await page.waitForFunction(()=>globalThis.__RELIC_DEBUG__.state().gameplay.viewport.zoom>1.9);await shot('03b-zoom-small-props');
  game=(await state()).gameplay;
  const model=new CollectionModel(game.board,game.orderDefinitions);let undone=false,peakTray=0,miscScreenshot=false;
  while(model.status==='playing'){
   const target=model.hint();assert(target);await menuAction('hint');await page.waitForTimeout(60);game=(await state()).gameplay;
   if(target.kind==='misc'&&!miscScreenshot){miscScreenshot=true;await shot('06-misc-collection');}
   const map=game.boardToUi;const pixel=p=>({x:(Math.round((map.offsetX+p.x*map.scaleX)/2)*2-map.offsetX)/map.scaleX,y:(Math.round((map.offsetY+p.y*map.scaleY)/2)*2-map.offsetY)/map.scaleY});
   const scene=game.ui.scene,left=(2-map.offsetX)/map.scaleX,right=(748-map.offsetX)/map.scaleX,top=(scene.y+2-map.offsetY)/map.scaleY,bottom=(scene.y+scene.height-2-map.offsetY)/map.scaleY;
   const safe=p=>p.x>=left&&p.x<=right&&p.y>=top&&p.y<=bottom&&[[0,0],[.4,0],[-.4,0],[0,.4],[0,-.4]].every(([dx,dy])=>model.pick({x:p.x+dx,y:p.y+dy})?.id===target.id);
   let point=safe(pixel(target))?pixel(target):null;
   for(const poly of target.polygons){if(point)break;const xs=poly.map(p=>p.x),ys=poly.map(p=>p.y);for(let y=Math.max(Math.min(...ys)+.5,top);y<Math.min(Math.max(...ys),bottom)&&!point;y+=.5)for(let x=Math.max(Math.min(...xs)+.5,left);x<Math.min(Math.max(...xs),right);x+=.5)if(safe(pixel({x,y}))){point=pixel({x,y});break;}}
   assert(point,JSON.stringify({reason:'No visible clickable point after hint',id:target.id,steps:model.steps,targetCenter:{x:target.x,y:target.y},visible:{left,right,top,bottom},viewport:game.viewport}));const x=map.offsetX+point.x*map.scaleX,y=map.offsetY+point.y*map.scaleY;assert(x>=0&&x<=750&&y>=game.ui.scene.y&&y<=game.ui.scene.y+game.ui.scene.height,'hint reveals target inside native viewport');
   const expected=model.steps+1;await click(x,y);try{await page.waitForFunction(n=>{const g=globalThis.__RELIC_DEBUG__.state().gameplay;return g.steps===n&&!g.busy;},expected,{timeout:8000});}catch(e){throw new Error(JSON.stringify({id:target.id,point,ui:{x,y},expected,actual:(({steps,busy,dialogue,viewport})=>({steps,busy,dialogue,viewport}))((await state()).gameplay)}),{cause:e});}assert(model.collect(target.id).ok);peakTray=Math.max(peakTray,model.tray.length);
   if(!undone){undone=true;await menuAction('undo');assert(model.undo());await page.waitForFunction(()=>globalThis.__RELIC_DEBUG__.state().gameplay.steps===0);await shot('04-undo');}
   if((await state()).gameplay.dialogue)await drain();
  }
  assert.equal(model.status,'won');assert.equal(model.remaining,0);assert.equal(model.steps,expectedItems);await ready('gameplay','success');await shot('05-cleared');assert.equal((await state()).save.unlockedLevel,Math.min(7,lastPlayableLevel));assert.equal(errors.length,0,errors.join('\n'));
  fs.writeFileSync(path.join(out,'report.json'),JSON.stringify({passed:true,sourceMode:artSource.sourceMode,sourceSHA256:artSource.sourceSHA256,sceneScale:initialScale,scenePresentation:presentation,sourceSize,collectibleInstances:expectedItems,pickups:model.steps,remaining:model.remaining,peakTray,smallPropZoom:2,dragSuppressesPick:true,hintRevealsOffscreenTarget:true,undo:true,lastPlayableLevel,errors},null,2));console.log('PASS maternity: '+model.steps+' items fully cleared, pan, 2x zoom and undo; active levels through '+lastPlayableLevel+'; peak tray '+peakTray+'/7.');
 }catch(e){await shot('FAILED').catch(err=>console.warn('Failure screenshot unavailable: '+err.message));throw e;}finally{await browser.close();server.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
