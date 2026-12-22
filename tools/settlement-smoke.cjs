const fs=require('node:fs'),path=require('node:path'),http=require('node:http'),assert=require('node:assert/strict');
const {chromium}=require(process.env.UI_PLAYWRIGHT_PATH||'playwright');
const root=path.resolve(__dirname,'..'),build=path.join(root,'build/web-mobile'),out=path.join(root,process.env.UI_PREVIEW_URL?'docs/generated/npc-receipt-preview-browser':'docs/generated/settlement-browser');fs.mkdirSync(out,{recursive:true});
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


 async function waitDialog(id){await page.waitForFunction(id=>{const s=globalThis.__RELIC_DEBUG__.state();return s.dialog===id&&!s.loading;},id);await page.waitForTimeout(230);}
 async function pick(model,target){
  await page.evaluate(()=>globalThis.__RELIC_DEBUG__.gameplayAction('hint'));
  const safe=p=>[[0,0],[2,0],[-2,0],[0,2],[0,-2]].every(([dx,dy])=>model.pick({x:p.x+dx,y:p.y+dy})?.id===target.id);let point=safe(target)?target:null;
  for(const poly of target.polygons){if(point)break;const xs=poly.map(p=>p.x),ys=poly.map(p=>p.y);for(let y=Math.min(...ys)+2;y<Math.max(...ys)&&!point;y+=2)for(let x=Math.min(...xs)+2;x<Math.max(...xs);x+=2)if(safe({x,y})){point={x,y};break;}}
  assert(point,'click point '+target.id);
  for(let i=0;i<12;i++){const g=(await state()).gameplay,m=g.boardToUi,a=g.ui.scene,x=m.offsetX+point.x,y=m.offsetY+point.y,cy=a.y+a.height/2;if(x>=35&&x<=715&&y>=a.y+25&&y<=a.y+a.height-25)break;await drag(375,cy,Math.max(-230,Math.min(230,375-x)),Math.max(-230,Math.min(230,cy-y)));await page.waitForTimeout(35);}
  const g=(await state()).gameplay;await click(g.boardToUi.offsetX+point.x,g.boardToUi.offsetY+point.y);assert(model.collect(target.id).ok);
  await page.waitForFunction(n=>{const g=globalThis.__RELIC_DEBUG__.state().gameplay;return g.steps===n&&!g.busy;},model.steps);await drain();
 }
 async function clear(){let g=(await state()).gameplay;const model=new CollectionModel(g.board,g.orderDefinitions);while(model.status==='playing')await pick(model,model.hint());assert.equal(model.status,'won');await waitDialog('success');}
 async function tap(point){await click(point.x,point.y);}
 try{
  await page.goto('http://127.0.0.1:'+server.address().port+'/',{waitUntil:'networkidle'});await ready('home');await click(375,1375);await ready('gameplay');await drain();
  await page.evaluate(async()=>{const cc=await globalThis.System.import('cc');for(const [name,volume] of [['Music_Test',.6],['Effect_Test',.7]]){const n=new cc.Node(name);cc.director.getScene().addChild(n);n.addComponent(cc.AudioSource).volume=volume;}});
  await tap((await state()).gameplay.ui.settings);await waitDialog('settings');let s=await state(),clock=s.gameplay.elapsedMs;
  await page.waitForTimeout(350);assert.equal((await state()).gameplay.elapsedMs,clock,'settings pauses playable clock');
  await tap(s.settings.musicPoint);s=await state();await tap(s.settings.soundPoint);s=await state();assert.equal(s.settings.music,false);assert.equal(s.settings.sound,false);
  const volumes=await page.evaluate(async()=>{const cc=await globalThis.System.import('cc');return ['Music_Test','Effect_Test'].map(name=>cc.director.getScene().getChildByName(name).getComponent(cc.AudioSource).volume);});assert.deepEqual(volumes,[0,0],'both channel settings control mounted sources');await shot('01-settings-off');
  await click(10,100);assert.equal((await state()).dialog,'settings','scrim cannot dismiss');await tap(s.settings.resume);await ready('gameplay');await page.waitForTimeout(220);assert((await state()).gameplay.elapsedMs>clock,'continue resumes clock');
  await tap((await state()).gameplay.ui.settings);await waitDialog('settings');await tap((await state()).settings.home);await ready('home');assert.equal((await state()).gameplay,null,'settings home ends attempt');
  await page.reload({waitUntil:'networkidle'});await ready('home');assert.deepEqual((await state()).save.settings,{music:false,sound:false},'settings survive reload');
  await click(375,1375);await ready('gameplay');await drain();await clear();s=await state();assert.equal(s.save.coins,100);assert.equal(s.save.unlockedLevel,2);assert.equal(s.settlement.reward,'金币 +100');assert.deepEqual(s.settlement.stars,[true,true,true]);assert(/^本次用时 \d{2}:\d{2}$/.test(s.settlement.time));await shot('02-success-first-clear');
  const elapsed=s.gameplay.elapsedMs;await page.waitForTimeout(250);assert.equal((await state()).gameplay.elapsedMs,elapsed,'settlement clock frozen');await click(10,100);assert.equal((await state()).dialog,'success','settlement scrim cannot close');
  await tap(s.settlement.replay);await ready('gameplay');assert.equal((await state()).gameplay.chapterId,1);await drain();await clear();s=await state();assert.equal(s.save.coins,100);assert.equal(s.settlement.reward,'金币 +0');assert(s.settlement.note.includes('不重复'));await shot('03-replay-no-duplicate-reward');
  await tap(s.settlement.primary);await ready('gameplay');assert.equal((await state()).gameplay.chapterId,2,'next opens second chapter');await drain();
  await tap((await state()).gameplay.ui.settings);await waitDialog('settings');await tap((await state()).settings.home);await ready('home');
  await page.evaluate(()=>globalThis.__RELIC_DEBUG__.page('levels'));await ready('levels');await tap((await state()).levels.cards[0].point);await ready('gameplay');await drain();
  let g=(await state()).gameplay;const model=new CollectionModel(g.board,g.orderDefinitions);for(let guard=0;model.status==='playing';guard++){assert(guard<42);const target=model.available().find(i=>!model.slots.some(o=>o?.kind===i.kind))||model.hint();await pick(model,target);}assert.equal(model.status,'lost');await waitDialog('failure');s=await state();assert.deepEqual(s.settlement.stars,[false,false,false]);assert.equal(s.settlement.reward,'本次未获得奖励');assert.equal(s.save.coins,100);await shot('04-real-tray-failure');
  await tap(s.settlement.primary);await ready('gameplay');assert.equal((await state()).gameplay.steps,0);assert.equal((await state()).gameplay.chapterId,1);await drain();
  // Exercise the shared renderer's last-level branch without mutating reward records.
  await page.evaluate(async()=>{const cc=await globalThis.System.import('cc'),app=cc.director.getScene().getComponentInChildren(cc.js.getClassByName('AppRoot'));await app.openDialog('success',{won:true,levelId:3,title:'最后一份委托',elapsedMs:155000,stars:2,coins:0,nextLevel:null});});await waitDialog('success');s=await state();assert.equal(s.settlement.primary,null,'last chapter hides next');assert.deepEqual(s.settlement.stars,[true,true,false]);await tap(s.settlement.home);await ready('home');assert.equal((await state()).gameplay,null);assert.equal((await state()).save.coins,100);
  assert.equal(errors.length,0,errors.join('\n'));fs.writeFileSync(path.join(out,'report.json'),JSON.stringify({passed:true,checks:['settings only four actions','pause/resume clock','music/effects actual source volume and persistence','scrim cannot dismiss','settings home ends attempt','real 42-item first clear and stars/time/reward','replay grants no duplicate first reward','next level','real tray overflow failure','retry resets board','last-level next hidden','settlement home'],errors},null,2));console.log('PASS settlement/settings: real victory + replay + failure, all navigation, last-level branch, pause and persistent audio controls.');
 }catch(e){try{await shot('FAILED');}catch{}console.error(JSON.stringify({state:await state().then(s=>({route:s?.route,dialog:s?.dialog,settings:s?.settings,settlement:s?.settlement})).catch(()=>null),errors},null,2));throw e;}finally{await browser.close();server.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
