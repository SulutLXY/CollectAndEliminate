// Integration check against the actual Cocos web build, not a mocked renderer.
// UI_PLAYWRIGHT_PATH must point to an existing Playwright installation.
const fs=require('node:fs'),path=require('node:path'),http=require('node:http'),assert=require('node:assert/strict');
const {chromium}=require(process.env.UI_PLAYWRIGHT_PATH||'playwright');
const root=path.resolve(__dirname,'..'),build=path.join(root,'build/web-mobile'),out=path.join(root,'.tmp/ui-smoke');
fs.mkdirSync(out,{recursive:true});
const ts=require(process.env.TYPESCRIPT_PATH||'D:/CocosCreator/v3.8.8/resources/app.asar.unpacked/node_modules/typescript');
require.extensions['.ts']=(module,filename)=>module._compile(ts.transpileModule(fs.readFileSync(filename,'utf8'),{compilerOptions:{target:ts.ScriptTarget.ES2018,module:ts.ModuleKind.CommonJS}}).outputText,filename);
const {CollectionModel}=require('../assets/scripts/core/CollectionModel.ts');
const training=require('../configs/levels/chapters/chapter-01.json').story;
const mime={'.html':'text/html','.js':'text/javascript','.json':'application/json','.png':'image/png','.css':'text/css','.wasm':'application/wasm','.bin':'application/octet-stream'};
const server=http.createServer((req,res)=>{
 if(req.url==='/favicon.ico'){res.writeHead(204);res.end();return;}
 const pathname=decodeURIComponent(new URL(req.url,'http://localhost').pathname);
 const p=path.resolve(build,'.'+(pathname==='/'?'/index.html':pathname));
 if(!p.startsWith(build+path.sep)){res.writeHead(403);res.end();return;}
 fs.readFile(p,(err,data)=>{if(err){res.writeHead(404);res.end();return;}res.setHeader('Content-Type',mime[path.extname(p)]||'application/octet-stream');res.end(data);});
});
(async()=>{
 await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
 const browser=await chromium.launch({channel:'msedge',headless:true,args:['--disable-gpu-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
 const context=await browser.newContext({viewport:{width:375,height:834},deviceScaleFactor:1});
 const page=await context.newPage(),errors=[],requests=[],messages=[];
 page.on('pageerror',e=>errors.push(e.message));page.on('console',m=>{if(m.type()==='error')errors.push(m.text());if(m.text().includes('[UI]'))messages.push(m.text());});
 page.on('request',r=>requests.push(r.url()));
 const state=()=>page.evaluate(()=>globalThis.__RELIC_DEBUG__?.state());
 async function ready(route,dialog=null){await page.waitForFunction(({route,dialog})=>{const s=globalThis.__RELIC_DEBUG__?.state();return s&&s.route===route&&s.dialog===dialog&&!s.loading;},{route,dialog},{timeout:25000});}
 async function click(x,y){const r=await page.locator('canvas').boundingBox();await page.mouse.click(r.x+x/750*r.width,r.y+y/1668*r.height);}
 async function shot(name){await page.waitForTimeout(100);await page.screenshot({path:path.join(out,name+'.png')});}
 try{
  await page.goto(`http://127.0.0.1:${server.address().port}/`,{waitUntil:'networkidle'});await ready('home');
  assert.equal((await state()).save.coins,0);assert(!requests.some(r=>r.includes('/assets/ui-collection/')),'collection must be lazy');await shot('01-home');
  await click(80,670);await ready('home','signin');await shot('02-signin-before');
  await click(375,1228);await page.waitForFunction(()=>globalThis.__RELIC_DEBUG__.state().save.daily.claimed===1);assert.equal((await state()).save.coins,100);
  await click(375,1228);await page.waitForTimeout(100);assert.equal((await state()).save.coins,100);await shot('03-signin-claimed');
  await click(615,480);await ready('home');
  await click(670,438);await ready('home','subscribe');await click(375,1150);await page.waitForTimeout(100);assert.equal((await state()).save.coins,100);assert.equal((await state()).save.subscribed,false);await shot('04-subscribe');
  await click(625,500);await ready('home');
  await click(370,1600);await ready('collection');assert.equal((await state()).visibleRelics,12);await shot('05-collection-locked');
  await click(360,394);await page.waitForFunction(()=>globalThis.__RELIC_DEBUG__.state().visibleRelics===8);await shot('06-collection-daily');
  await click(580,394);await page.waitForFunction(()=>globalThis.__RELIC_DEBUG__.state().visibleRelics===4);
  await click(140,1605);await ready('home');
  await click(620,1600);await ready('levels');await shot('07-levels');
  await click(135,410);await ready('gameplay');await shot('08-dialogue-intro');
  assert.equal((await state()).gameplay.dialogue.speaker,training.intro[0].speaker);
  const before=(await state()).gameplay;
  await page.waitForTimeout(1100);const during=(await state()).gameplay;
  assert.equal(during.elapsedMs,before.elapsedMs,'dialogue pauses playable clock');
  await click(170,1100); // Tapping the scene advances dialogue without collecting through it.
  assert.equal((await state()).gameplay.steps,0);assert.equal((await state()).gameplay.dialogue.position,2);
  let sawThreeLines=false;
  async function drainDialogue(){
   let guard=0;
   while((await state()).gameplay?.dialogue){
    assert(guard++<100);const rows=(await state()).gameplay.dialogue.text.split('\n').length;assert(rows<=3);
    if(rows===3&&!sawThreeLines){sawThreeLines=true;await shot('08-dialogue-three-lines');}
    await page.waitForTimeout(210);await click(630,1590);
   }
  }
  await drainDialogue();assert(sawThreeLines,'long dialogue uses all three rows');await shot('08-gameplay');
  const board=(await state()).gameplay;const model=new CollectionModel(board.board,board.orderDefinitions);
  // Hint and undo are exercised through the same canvas controls as the player.
  await click(190,320);await shot('08-gameplay-hint');
  let checkedUndo=false,checkedOrderDialogue=false;
  while(model.status==='playing'){
   const target=model.hint();assert(target,'solvable demo');
   const safe=p=>[[0,0],[3,0],[-3,0],[0,3],[0,-3]].every(([dx,dy])=>model.pick({x:p.x+dx,y:p.y+dy})?.id===target.id);
   let point=safe(target)?{x:target.x,y:target.y}:null;
   for(const poly of target.polygons){
    if(point)break;
    const xs=poly.map(p=>p.x),ys=poly.map(p=>p.y);
    for(let y=Math.min(...ys)+4;y<=Math.max(...ys)&&!point;y+=4)for(let x=Math.min(...xs)+4;x<=Math.max(...xs);x+=4){if(safe({x,y})){point={x,y};break;}}
    if(point)break;
   }
   assert(point,'pickable target '+target.id);const expected=model.steps+1;
   if((await state()).gameplay.viewport){await click(190,320);await page.waitForTimeout(60);}
   const map=(await state()).gameplay.boardToUi;await click(map.offsetX+point.x*map.scaleX,map.offsetY+point.y*map.scaleY);
   await page.waitForFunction(n=>{const g=globalThis.__RELIC_DEBUG__.state().gameplay;return g?.steps===n&&!g.busy;},expected,{timeout:8000});
   assert.equal(model.collect(target.id).ok,true);
   if(!checkedUndo){
    checkedUndo=true;await click(70,320);
    await page.waitForFunction(n=>globalThis.__RELIC_DEBUG__.state().gameplay?.steps===n,expected-1);
    assert(model.undo());continue;
   }
   if((await state()).gameplay.dialogue){
    checkedOrderDialogue=true;await shot(model.status==='won'?'08-dialogue-ending':'08-dialogue-order');await drainDialogue();
   }
  }
  assert.equal(model.status,'won');assert(checkedOrderDialogue);await ready('gameplay','message');const won=await state();assert.equal(won.save.unlockedLevel,2);assert.equal(won.save.coins,200);await shot('09-result-training');
  await click(630,597);await ready('gameplay');await click(55,85);await ready('home');await click(370,1600);await ready('collection');await shot('10-collection-after-training');
  await page.reload({waitUntil:'networkidle'});await ready('home');assert.equal((await state()).save.coins,200);assert((await state()).save.records['1']);await shot('11-home-persisted');
  assert(!requests.some(r=>r.includes('/assets/level-dorm/')),'dorm assets must remain lazy until entering the scene');
  await click(620,1600);await ready('levels');await click(375,950);await ready('preview');
  assert.equal((await state()).assembly.levelId,'worker-dorm');assert.equal((await state()).assembly.uiProfile,'preview');
  assert.equal((await state()).preview.variant,'complete');assert.equal((await state()).preview.layers,151);await shot('12-dorm-shared');
  const dorm=require('../docs/generated/dorm-asset-manifest.json'),{contains}=require('../assets/scripts/core/Geometry.ts');
  const keyboard=dorm.variants.complete.find(l=>l.name.includes('键盘'));
  const pick=p=>dorm.variants.complete.slice().reverse().find(l=>l.selectable&&l.polygons?.some(poly=>contains(poly,p)));
  const [kx,ky,kw,kh]=keyboard.box;let inside=null;
  const safe=p=>[-6,0,6].every(dx=>[-6,0,6].every(dy=>pick({x:p.x+dx,y:p.y+dy})===keyboard));
  if(safe({x:kx+kw/2,y:ky+kh/2}))inside={x:kx+kw/2,y:ky+kh/2};
  for(let y=ky+8;y<ky+kh&&!inside;y+=4)for(let x=kx+8;x<kx+kw;x+=4)if(safe({x,y})){inside={x,y};break;}
  assert(inside);await click(inside.x*dorm.scale,300+inside.y*dorm.scale);await page.waitForFunction(name=>globalThis.__RELIC_DEBUG__.state().preview?.selected===name,keyboard.name,{timeout:5000});await shot('13-dorm-selected');
  await click(375,250);await page.waitForFunction(()=>globalThis.__RELIC_DEBUG__.state().preview.variant==='complete');assert.equal((await state()).preview.layers,151);await shot('14-dorm-complete');
  await click(605,250);await page.waitForFunction(()=>globalThis.__RELIC_DEBUG__.state().preview.empty);await shot('15-dorm-empty');
  await click(605,250);await page.waitForFunction(()=>!globalThis.__RELIC_DEBUG__.state().preview.empty);
  await click(inside.x*dorm.scale,300+inside.y*dorm.scale);await page.waitForFunction(name=>globalThis.__RELIC_DEBUG__.state().preview?.selected===name,keyboard.name);
  await click(140,250);await page.waitForFunction(()=>globalThis.__RELIC_DEBUG__.state().preview.variant==='original');assert.equal((await state()).preview.layers,1);await shot('12-dorm-original');
  await click(375,1508);await ready('levels');assert.equal((await state()).save.coins,200);assert.equal((await state()).save.records['8'],undefined);
  assert.equal(errors.length,0,JSON.stringify(errors));
  const report={passed:true,checks:['home lazy bundle','daily once and persisted','unsupported subscription does not reward','collection category filtering','levels to chapter one','dialogue input block and paused clock','hint and undo via canvas','all six training picks','ending dialogue','first-clear reward and chapter unlock','dismissed result can exit','reload restores progress','dorm lazy subpackage','151 shared-master scene instances and one original reference','PNG silhouette selection','empty room toggle and restore','dorm returns without modifying story rewards'],state:await state(),messages,errors,requests};
  fs.writeFileSync(path.join(out,'report.json'),JSON.stringify(report,null,2));console.log('PASS Cocos browser UI flow; screenshots and report: '+out);
 }catch(e){await shot('FAILED');console.error(JSON.stringify({state:await state(),errors,messages},null,2));throw e;}
 finally{await browser.close();server.close();}
})().catch(e=>{console.error(e);process.exitCode=1;server.close();});
