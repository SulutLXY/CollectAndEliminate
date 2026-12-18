const fs=require('node:fs'),path=require('node:path'),http=require('node:http'),assert=require('node:assert/strict');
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
 async function drag(x,y,dx,dy){const a=await xy(x,y),b=await xy(x+dx,y+dy);await page.mouse.move(a.x,a.y);await page.mouse.down();await page.mouse.move(b.x,b.y,{steps:15});await page.mouse.up();}
 async function shot(name){await page.screenshot({path:path.join(out,name+'.png')});}
 async function drain(){for(let i=0;(await state()).gameplay?.dialogue;i++){assert(i<50);await page.waitForTimeout(210);await click(630,1590);}}
 try{
  await page.goto(`http://127.0.0.1:${server.address().port}/`,{waitUntil:'networkidle'});await ready('home');await click(375,1375);await ready('gameplay');
  assert.equal((await state()).assembly.scenePrefab,'prefabs/chapters/Level001');await shot('01-intro');await drain();
  let game=(await state()).gameplay;assert.equal(game.viewport.scale,1);assert.equal(game.boardToUi.scaleX,1);assert.equal(game.boardToUi.scaleY,1);assert.equal(game.board.length,expectedItems);await shot('02-native-center');
  await drag(375,1150,220,50);game=(await state()).gameplay;assert(game.viewport.position.x>150,'native viewport pans');assert.equal(game.steps,0,'drag never picks an item');await shot('03-native-pan');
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
    if(x>=45&&x<=705&&y>=690&&y<=1570)break;
    await drag(375,1150,Math.max(-220,Math.min(220,375-x)),Math.max(-220,Math.min(220,1120-y)));
    await page.waitForTimeout(80);
   }
   game=(await state()).gameplay;const map=game.boardToUi,x=map.offsetX+point.x,y=map.offsetY+point.y;
   assert(x>=0&&x<=750&&y>=620&&y<=1668,'marker revealed '+target.id);
   const expected=markerModel.steps+1;await click(x,y);try{await page.waitForFunction(n=>{const g=globalThis.__RELIC_DEBUG__.state().gameplay;return g.steps===n&&!g.busy;},expected,{timeout:5000});}catch(e){const g=(await state()).gameplay;throw new Error(JSON.stringify({id:target.id,kind:target.kind,x,y,expected,steps:g.steps,busy:g.busy,dialogue:g.dialogue}),{cause:e});}
   assert(markerModel.collect(target.id).ok);collected++;await drain();
   }
   await collectMarkerOrBlocker(marker);await shot('marker-'+markerChecks.length);
   while(collected--){await click(70,320);assert(markerModel.undo());await page.waitForFunction(n=>{const g=globalThis.__RELIC_DEBUG__.state().gameplay;return g.steps===n&&!g.busy;},markerModel.steps);await page.waitForTimeout(60);}
   markerChecks.push(marker.id);
  }
  assert.equal(markerChecks.length,expectedMarkers);game=(await state()).gameplay;
  const model=new CollectionModel(game.board,game.orderDefinitions);let undone=false,peakTray=0,miscScreenshot=false;
  while(model.status==='playing'){
   const target=model.hint();assert(target);await click(190,320);await page.waitForTimeout(60);game=(await state()).gameplay;
   if(target.kind==='misc'&&!miscScreenshot){miscScreenshot=true;await shot('06-misc-collection');}
   const safe=p=>[[0,0],[2,0],[-2,0],[0,2],[0,-2]].every(([dx,dy])=>model.pick({x:p.x+dx,y:p.y+dy})?.id===target.id);
   let point=safe(target)?{x:target.x,y:target.y}:null;
   for(const poly of target.polygons){if(point)break;const xs=poly.map(p=>p.x),ys=poly.map(p=>p.y);for(let y=Math.min(...ys)+2;y<Math.max(...ys)&&!point;y+=2)for(let x=Math.min(...xs)+2;x<Math.max(...xs);x+=2)if(safe({x,y})){point={x,y};break;}}
   assert(point,'clickable '+target.id);const map=game.boardToUi,x=map.offsetX+point.x,y=map.offsetY+point.y;assert(x>=0&&x<=750&&y>=620&&y<=1668,'hint reveals target inside native viewport');
   const expected=model.steps+1;await click(x,y);await page.waitForFunction(n=>{const g=globalThis.__RELIC_DEBUG__.state().gameplay;return g.steps===n&&!g.busy;},expected,{timeout:8000});assert(model.collect(target.id).ok);peakTray=Math.max(peakTray,model.tray.length);
   if(!undone){undone=true;await click(70,320);assert(model.undo());await page.waitForFunction(()=>globalThis.__RELIC_DEBUG__.state().gameplay.steps===0);await shot('04-undo');}
   if((await state()).gameplay.dialogue)await drain();
  }
  assert.equal(model.status,'won');assert.equal(model.remaining,0);assert.equal(model.steps,expectedItems);await ready('gameplay','message');await shot('05-cleared');assert.equal((await state()).save.unlockedLevel,2);assert.equal(errors.length,0,errors.join('\n'));
  fs.writeFileSync(path.join(out,'report.json'),JSON.stringify({passed:true,nativeSceneScale:1,sourceSize:[1254,1254],collectibleInstances:expectedItems,markerPickAndUndoChecks:markerChecks,pickups:model.steps,remaining:model.remaining,peakTray,miscCollectibles:model.items.filter(i=>i.kind==='misc').length,dragSuppressesPick:true,hintRevealsOffscreenTarget:true,undo:true,firstClearUnlock:2,errors},null,2));console.log('PASS native warehouse: '+model.steps+' items fully cleared, misc collection, '+markerChecks.length+' marker checks, pan, undo and unlock; peak tray '+peakTray+'/7.');
 }catch(e){await shot('FAILED');throw e;}finally{await browser.close();server.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
