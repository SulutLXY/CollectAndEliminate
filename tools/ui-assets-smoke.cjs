const fs=require('node:fs'),path=require('node:path'),http=require('node:http'),assert=require('node:assert/strict');
const {chromium}=require(process.env.UI_PLAYWRIGHT_PATH||'playwright');
const root=path.resolve(__dirname,'..');
const build=path.resolve(__dirname,'../build/web-mobile'),out=path.resolve(__dirname,'../docs/generated/ui-assets-browser');fs.mkdirSync(out,{recursive:true});
const server=http.createServer((req,res)=>{if(req.url==='/favicon.ico'){res.writeHead(204);return res.end();}const p=path.resolve(build,'.'+(req.url==='/'?'/index.html':decodeURIComponent(req.url.split('?')[0])));if(!p.startsWith(build+path.sep)){res.writeHead(403);return res.end();}fs.readFile(p,(e,data)=>{if(e){res.writeHead(404);return res.end();}res.setHeader('Content-Type',({'.html':'text/html','.js':'text/javascript','.json':'application/json','.jpg':'image/jpeg','.png':'image/png','.css':'text/css','.ttf':'font/ttf'})[path.extname(p)]||'application/octet-stream');res.end(data);});});
(async()=>{
 await new Promise(r=>server.listen(0,'127.0.0.1',r));const browser=await chromium.launch({channel:'msedge',headless:true,args:['--disable-gpu-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
 const page=await browser.newPage({viewport:{width:375,height:834},deviceScaleFactor:1}),errors=[],text=[];
 page.on('pageerror',e=>errors.push(e.stack));page.on('console',m=>{if(m.type()==='error')errors.push(m.text());});page.on('response',r=>{if(r.status()>=400)errors.push(r.status()+' '+r.url());});
 const ready=route=>page.waitForFunction(route=>{const s=globalThis.__RELIC_DEBUG__?.state();return s?.route===route&&!s.loading;},route,{timeout:30000});
 const state=()=>page.evaluate(()=>globalThis.__RELIC_DEBUG__.state());
 async function tap(p){const b=await page.locator('canvas').boundingBox();await page.mouse.click(b.x+p.x/750*b.width,b.y+p.y/1668*b.height);await page.waitForTimeout(180);}
 async function typography(name){await page.waitForTimeout(250);const labels=await page.evaluate(()=>globalThis.__RELIC_DEBUG__.text());assert(labels.length>0);assert(labels.every(l=>l.size>0&&(l.system&&!l.font||!l.system&&l.font==='noto-serif-sc')),JSON.stringify(labels));text.push({page:name,labels});await page.screenshot({path:path.join(out,name+'.png')});}
 try{
  await page.goto(`http://127.0.0.1:${server.address().port}/`);await ready('home');await typography('home');
  assert(text[0].labels.some(l=>l.text==='开始游戏'));const animations=await page.evaluate(()=>globalThis.__RELIC_DEBUG__.animations());const catalog=fs.readFileSync(path.resolve(__dirname,'../assets/scripts/config/UiAnimationCatalog.ts'),'utf8');const expected=[...catalog.matchAll(/:\s*'([^']+)'/g)].map(m=>m[1]);assert.deepEqual(animations.map(a=>a.name).sort(),expected.sort());assert(animations.every(a=>a.duration>0));
  for(const route of ['levels','collection']){await page.evaluate(id=>globalThis.__RELIC_DEBUG__.page(id),route);await ready(route);await typography(route);}
  let collection=(await state()).collection;assert.equal(collection.cards.length,12);assert(collection.cards.every(c=>c.visible&&c.iconVisible&&c.locked&&!c.checked),'every relic, including feeder and key, has locked artwork');
  for(const [index,count] of [[1,8],[2,4],[0,12]]){await tap(collection.tabs[index]);assert.equal((await state()).visibleRelics,count,'relic category count');}
  await page.evaluate(()=>globalThis.__RELIC_DEBUG__.page('home'));await ready('home');
  for(const id of ['signin','subscribe','message']){
   await page.evaluate(id=>globalThis.__RELIC_DEBUG__.dialog(id),id);await page.waitForFunction(id=>globalThis.__RELIC_DEBUG__.state().dialog===id,id);await typography(id);
   if(id==='signin'){
    assert(text.at(-1).labels.some(l=>l.name==='TodayCaption'&&l.text==='今日'&&l.font==='noto-serif-sc'&&!l.system&&l.bold),'today tag uses a separate bold Noto Label');
    let s=await state();assert(s.signin.todayVisible&&s.signin.canClaim);const before=s.save.coins;
    await tap(s.signin.days[0].point);s=await state();assert.equal(s.save.daily.claimed,1);assert.equal(s.save.coins,before+100);assert(!s.signin.todayVisible&&!s.signin.canClaim);
    await tap(s.signin.claim);assert.equal((await state()).save.coins,before+100,'daily reward cannot repeat');await typography('signin-claimed');
   }
   await page.evaluate(()=>globalThis.__RELIC_DEBUG__.page('home'));await ready('home');
  }
  // Exercise ownership via a real persisted save, then inspect all mounted cards.
  const ownedIds=collection.cards.map(c=>c.id);
  await page.evaluate(ids=>{const save=globalThis.__RELIC_DEBUG__.state().save;localStorage.setItem('relic-moving.save.v1',JSON.stringify({...save,relics:ids}));},ownedIds);
  await page.reload({waitUntil:'networkidle'});await ready('home');await page.evaluate(()=>globalThis.__RELIC_DEBUG__.page('collection'));await ready('collection');
  collection=(await state()).collection;assert(collection.cards.every(c=>c.visible&&c.iconVisible&&c.owned&&c.checked&&!c.locked));assert.equal(collection.progress.percent,100);
  const artwork=await page.evaluate(async()=>{const cc=await globalThis.System.import('cc'),v=cc.director.getScene().getComponentInChildren(cc.js.getClassByName('CollectionPageView'));return v.cards.map(c=>({id:c.snapshot().id,grayscale:c.icon.grayscale,masked:!!c.artworkClip.getComponent(cc.Mask)?.enabled}));});
  assert(artwork.every(c=>!c.grayscale));assert(!artwork.find(c=>c.id==='bell').masked,'repainted bell has no baked lock requiring a crop mask');await typography('collection-owned');
  const formats=JSON.parse(fs.readFileSync(path.join(root,'configs/assets/image-formats.json'),'utf8'));
  const jpegTargets=Object.values(formats.backgrounds).map(asset=>{const meta=JSON.parse(fs.readFileSync(path.join(root,asset+'.meta'),'utf8')),sf=Object.values(meta.subMetas).find(s=>s.importer==='sprite-frame');return {uuid:meta.uuid,bundle:asset.includes('/Main_UI/')?'MainUI':asset.split('/')[3],size:[sf.userData.rawWidth,sf.userData.rawHeight]};});
  const decoded=await page.evaluate(async targets=>{const cc=await globalThis.System.import('cc'),result=[];for(const t of targets){if(!cc.assetManager.getBundle(t.bundle))await new Promise((ok,bad)=>cc.assetManager.loadBundle(t.bundle,(e,a)=>e?bad(e):ok(a)));const frame=await new Promise((ok,bad)=>cc.assetManager.loadAny(t.uuid+'@f9941',(e,a)=>e?bad(e):ok(a)));result.push([frame.originalSize.width,frame.originalSize.height]);}return result;},jpegTargets);
  assert(jpegTargets.length>0);assert.deepEqual(decoded,jpegTargets.map(t=>t.size),'configured JPEG backgrounds decode at their original dimensions');
  assert.equal(errors.length,0,errors.join('\n'));fs.writeFileSync(path.join(out,'report.json'),JSON.stringify({passed:true,embeddedFonts:true,checks:['six pages and dialogs','12 relic illustrations with independent ownership states','8 daily and 4 odd category filtering','editable today caption','sign-in claim once and marker hides','all owned relics show color and checks','bell has no embedded-lock mask'],text,animations,errors},null,2));console.log('PASS six UI pages, 12 relic icons and ownership states, native today caption, sign-in once, all CCON clips and no missing resources.');
 }catch(error){console.error(JSON.stringify({errors,state:await page.evaluate(()=>globalThis.__RELIC_DEBUG__?.state())},null,2));throw error;}finally{await browser.close();server.close();}
})().catch(e=>{console.error(e);process.exitCode=1;server.close();});
