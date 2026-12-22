const fs=require('node:fs'),path=require('node:path'),http=require('node:http'),assert=require('node:assert/strict');
const {chromium}=require(process.env.UI_PLAYWRIGHT_PATH||'playwright');
const build=path.resolve(__dirname,'../build/web-mobile'),out=path.resolve(__dirname,'../docs/generated/ui-assets-browser');fs.mkdirSync(out,{recursive:true});
const server=http.createServer((req,res)=>{if(req.url==='/favicon.ico'){res.writeHead(204);return res.end();}const p=path.resolve(build,'.'+(req.url==='/'?'/index.html':decodeURIComponent(req.url.split('?')[0])));if(!p.startsWith(build+path.sep)){res.writeHead(403);return res.end();}fs.readFile(p,(e,data)=>{if(e){res.writeHead(404);return res.end();}res.setHeader('Content-Type',({'.html':'text/html','.js':'text/javascript','.json':'application/json','.png':'image/png','.css':'text/css','.ttf':'font/ttf'})[path.extname(p)]||'application/octet-stream');res.end(data);});});
(async()=>{
 await new Promise(r=>server.listen(0,'127.0.0.1',r));const browser=await chromium.launch({channel:'msedge',headless:true,args:['--disable-gpu-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
 const page=await browser.newPage({viewport:{width:375,height:834},deviceScaleFactor:1}),errors=[],text=[];
 page.on('pageerror',e=>errors.push(e.stack));page.on('console',m=>{if(m.type()==='error')errors.push(m.text());});page.on('response',r=>{if(r.status()>=400)errors.push(r.status()+' '+r.url());});
 const ready=route=>page.waitForFunction(route=>{const s=globalThis.__RELIC_DEBUG__?.state();return s?.route===route&&!s.loading;},route,{timeout:30000});
 async function typography(name){await page.waitForTimeout(250);const labels=await page.evaluate(()=>globalThis.__RELIC_DEBUG__.text());assert(labels.length>0);assert(labels.every(l=>!!l.font&&!l.system&&l.size>0),JSON.stringify(labels));text.push({page:name,labels});await page.screenshot({path:path.join(out,name+'.png')});}
 try{
  await page.goto(`http://127.0.0.1:${server.address().port}/`);await ready('home');await typography('home');
  assert(text[0].labels.some(l=>l.text==='开始游戏'));const animations=await page.evaluate(()=>globalThis.__RELIC_DEBUG__.animations());const catalog=fs.readFileSync(path.resolve(__dirname,'../assets/scripts/config/UiAnimationCatalog.ts'),'utf8');const expected=[...catalog.matchAll(/:\s*'([^']+)'/g)].map(m=>m[1]);assert.deepEqual(animations.map(a=>a.name).sort(),expected.sort());assert(animations.every(a=>a.duration>0));
  for(const route of ['levels','collection']){await page.evaluate(id=>globalThis.__RELIC_DEBUG__.page(id),route);await ready(route);await typography(route);}
  await page.evaluate(()=>globalThis.__RELIC_DEBUG__.page('home'));await ready('home');
  for(const id of ['signin','subscribe','message']){await page.evaluate(id=>globalThis.__RELIC_DEBUG__.dialog(id),id);await page.waitForFunction(id=>globalThis.__RELIC_DEBUG__.state().dialog===id,id);await typography(id);await page.evaluate(()=>globalThis.__RELIC_DEBUG__.page('home'));await ready('home');}
  assert.equal(errors.length,0,errors.join('\n'));fs.writeFileSync(path.join(out,'report.json'),JSON.stringify({passed:true,embeddedFonts:true,text,animations,errors},null,2));console.log('PASS six pages/dialogs use embedded editable fonts; all registered CCON animation clips load; no missing resources.');
 }catch(error){console.error(JSON.stringify({errors,state:await page.evaluate(()=>globalThis.__RELIC_DEBUG__?.state())},null,2));throw error;}finally{await browser.close();server.close();}
})().catch(e=>{console.error(e);process.exitCode=1;server.close();});
