const fs=require('node:fs'),path=require('node:path'),http=require('node:http'),assert=require('node:assert/strict');
const {chromium}=require(process.env.UI_PLAYWRIGHT_PATH||'playwright');
const root=path.resolve(__dirname,'..'),build=path.join(root,'build/web-mobile'),out=path.join(root,'docs/generated/scene-presentation-browser');fs.mkdirSync(out,{recursive:true});
const server=http.createServer((req,res)=>{if(req.url==='/favicon.ico'){res.writeHead(204);return res.end();}const p=path.resolve(build,'.'+(req.url==='/'?'/index.html':decodeURIComponent(req.url.split('?')[0])));if(!p.startsWith(build+path.sep)){res.writeHead(403);return res.end();}fs.readFile(p,(e,d)=>{if(e){res.writeHead(404);return res.end();}res.setHeader('Content-Type',({'.js':'text/javascript','.html':'text/html','.json':'application/json','.png':'image/png','.jpg':'image/jpeg','.css':'text/css'})[path.extname(p)]||'application/octet-stream');res.end(d);});});
(async()=>{await new Promise(ok=>server.listen(0,'127.0.0.1',ok));const browser=await chromium.launch({channel:'msedge',headless:true,args:['--disable-gpu-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader']}),page=await browser.newPage({viewport:{width:375,height:834},hasTouch:true}),errors=[],results=[];
page.on('pageerror',e=>errors.push(e.message));page.on('console',m=>{if(m.type()==='error')errors.push(m.text());});page.on('response',r=>{if(r.status()>=400)errors.push(r.status()+' '+r.url());});
try{await page.addInitScript(()=>localStorage.setItem('relic-moving.save.v1',JSON.stringify({version:1,campaign:'script-seven-v1',coins:0,hints:0,giftBoxes:0,experience:0,unlockedLevel:3,records:{},relics:[],daily:{claimed:0,lastDate:''},subscribed:false,settings:{music:true,sound:true},receipts:[]})));await page.goto('http://127.0.0.1:'+server.address().port+'/');await page.waitForFunction(()=>globalThis.__RELIC_DEBUG__?.state().route==='home'&&!globalThis.__RELIC_DEBUG__.state().loading);
for(const id of [1,2,3]){
 await page.evaluate(async id=>{const cc=await globalThis.System.import('cc'),app=cc.director.getScene().getComponentInChildren(cc.js.getClassByName('AppRoot'));await app.play(id);},id);
 await page.waitForFunction(id=>{const s=globalThis.__RELIC_DEBUG__.state();return !s.loading&&s.gameplay?.chapterId===id;},id);
 await page.waitForTimeout(250);
 const r=await page.evaluate(async()=>{const cc=await globalThis.System.import('cc'),session=cc.director.getScene().getComponentInChildren(cc.js.getClassByName('GameplaySession')),scene=session.sceneView.root,t=scene.getComponent(cc.UITransform),g=globalThis.__RELIC_DEBUG__.state().gameplay,hud=session.node.getComponentInChildren(cc.js.getClassByName('GameplayHud'));
  const rt=session.node.getComponent(cc.UITransform),points=hud.orders.map(o=>{const b=o.npc.getComponent(cc.UITransform).getBoundingBoxToWorld();return rt.height/2-rt.convertToNodeSpaceAR(new cc.Vec3(b.x,b.y+b.height)).y;});
  return {id:g.chapterId,ui:g.ui,scale:g.boardToUi,sceneSize:[t.width,t.height],viewport:g.viewport,npcTop:Math.min(...points),sceneItemBindings:session.sceneView.root.parent.getComponentsInChildren(cc.js.getClassByName('ChapterBinding')).filter(b=>b.role==='item').length,backgroundCount:(()=>{const b=session.node.getComponentsInChildren(cc.js.getClassByName('ChapterBinding')).find(b=>b.assetKey.startsWith('backgrounds/')),id=b.node.getComponent(cc.Sprite).spriteFrame.uuid;return session.node.getComponentsInChildren(cc.Sprite).filter(s=>s.spriteFrame?.uuid===id).length;})()};});
 const a=r.ui.scene,m=r.scale,eps=.1;
 assert(r.viewport&&r.viewport.zoom===1&&r.viewport.maxZoom===2);assert(Math.abs(m.scaleX-m.scaleY)<1e-6);
 assert(Math.abs(r.ui.background.top-r.npcTop)<eps);assert.equal(r.backgroundCount,1);
 for(let guard=0;await page.evaluate(()=>!!globalThis.__RELIC_DEBUG__.state().gameplay?.dialogue);guard++){
  assert(guard<60);await page.waitForTimeout(210);const b=await page.locator('canvas').boundingBox();await page.mouse.click(b.x+630/750*b.width,b.y+1590/1668*b.height);
 }
 const baseBefore=await page.evaluate(()=>globalThis.__RELIC_DEBUG__.state().gameplay);await page.mouse.move(190,590);await page.mouse.down();await page.mouse.move(190,680,{steps:10});await page.mouse.up();await page.waitForTimeout(80);const baseAfter=await page.evaluate(()=>globalThis.__RELIC_DEBUG__.state().gameplay);assert.equal(baseAfter.viewport.position.y,0,'height-fitted chapter cannot drag vertically');assert.equal(baseAfter.steps,baseBefore.steps,'locked-axis drag does not collect');
 await page.screenshot({path:path.join(out,'level-'+id+'.png')});
 const limits=await page.evaluate(async()=>{
  const cc=await globalThis.System.import('cc'),session=cc.director.getScene().getComponentInChildren(cc.js.getClassByName('GameplaySession')),scene=session.sceneView.root,v=scene.parent.getComponent(cc.js.getClassByName('ChapterViewport')),view=scene.parent.getComponent(cc.UITransform),content=scene.getComponent(cc.UITransform);
  const checks=[];
  const covered=()=>{const p=scene.position,s=scene.scale;return p.x-content.width*s.x/2<=-view.width/2+.02&&p.x+content.width*s.x/2>=view.width/2-.02&&p.y-content.height*s.y/2<=-view.height/2+.02&&p.y+content.height*s.y/2>=view.height/2-.02;};
  for(const zoom of [1,2]){v.setZoom(zoom);for(const [x,y] of [[1e6,1e6],[-1e6,-1e6]]){v.moveTo(x,y);const p=scene.position;checks.push({zoom,covered:covered(),lockedX:Math.abs(content.width*scene.scale.x-view.width)<.01?Math.abs(p.x)<.001:true,lockedY:Math.abs(content.height*scene.scale.y-view.height)<.01?Math.abs(p.y)<.001:true});}}
  v.setZoom(1);v.moveTo(0,0);return checks;
 });
 assert(limits.every(c=>c.covered&&c.lockedX&&c.lockedY),'all axis limits cover the viewport; fitted axes cannot move');
 const aligned=await page.evaluate(async()=>{
  const cc=await globalThis.System.import('cc'),session=cc.director.getScene().getComponentInChildren(cc.js.getClassByName('GameplaySession')),scene=session.sceneView.root,v=scene.parent.getComponent(cc.js.getClassByName('ChapterViewport')),bindings=scene.getComponentsInChildren(cc.js.getClassByName('ChapterBinding')),bg=bindings.find(b=>b.role==='background').node,item=bindings.find(b=>b.role==='item').node;
  const sample=()=>{const b=bg.getWorldPosition(),p=item.getWorldPosition();return {delta:[p.x-b.x,p.y-b.y],bgSize:[bg.getComponent(cc.UITransform).width,bg.getComponent(cc.UITransform).height],itemLocal:[item.position.x,item.position.y,item.scale.x,item.scale.y]};};
  const before=sample();v.setZoom(2);const after=sample();v.setZoom(10);const max=v.snapshot().zoom;v.setZoom(-1);const min=v.snapshot().zoom;
  v.focus(item,2);const point=scene.parent.getComponent(cc.UITransform).convertToNodeSpaceAR(item.getWorldPosition());v.setZoom(1);v.moveTo(0,0);
  return {before,after,max,min,focus:point,base:v.baseScale};
 });
 assert.equal(aligned.max,2);assert.equal(aligned.min,1);assert(Math.abs(aligned.focus.x)<=r.viewport.viewportSize[0]/2+.1&&aligned.focus.y<=r.viewport.viewportSize[1]/2+.1&&aligned.focus.y>=-r.viewport.viewportSize[1]/2-.1,'find-item focus respects full viewport limits');assert.deepEqual(aligned.before.bgSize,aligned.after.bgSize);assert.deepEqual(aligned.before.itemLocal,aligned.after.itemLocal);
 aligned.before.delta.forEach((n,i)=>assert(Math.abs(aligned.after.delta[i]-n*2)<.02,'background/item displacement doubles together'));
 const cdp=await page.context().newCDPSession(page),steps=await page.evaluate(()=>globalThis.__RELIC_DEBUG__.state().gameplay.steps);
 await cdp.send('Input.dispatchTouchEvent',{type:'touchStart',touchPoints:[{x:135,y:580,id:1},{x:235,y:580,id:2}]});
 await cdp.send('Input.dispatchTouchEvent',{type:'touchMove',touchPoints:[{x:80,y:580,id:1},{x:295,y:580,id:2}]});
 await cdp.send('Input.dispatchTouchEvent',{type:'touchEnd',touchPoints:[]});await page.waitForTimeout(100);
 let g=await page.evaluate(()=>globalThis.__RELIC_DEBUG__.state().gameplay);assert.equal(g.viewport.zoom,2,'actual two-finger pinch reaches 2x');assert.equal(g.steps,steps,'pinch never collects');
 await page.mouse.move(190,590);await page.mouse.wheel(0,4000);await page.waitForTimeout(100);g=await page.evaluate(()=>globalThis.__RELIC_DEBUG__.state().gameplay);assert.equal(g.viewport.zoom,1,'wheel zooms back to 1x');
 await page.mouse.wheel(0,-4000);await page.waitForTimeout(100);g=await page.evaluate(()=>globalThis.__RELIC_DEBUG__.state().gameplay);assert.equal(g.viewport.zoom,2,'wheel zooms to 2x');
 const beforePan=g.viewport.position;await page.mouse.move(190,590);await page.mouse.down();await page.mouse.move(260,630,{steps:10});await page.mouse.up();await page.waitForTimeout(100);g=await page.evaluate(()=>globalThis.__RELIC_DEBUG__.state().gameplay);assert(g.viewport.position.x!==beforePan.x||g.viewport.position.y!==beforePan.y,'zoomed chapter pans');assert.equal(g.steps,steps,'drag never collects');
  await page.screenshot({path:path.join(out,'level-'+id+'-zoom2.png')});await cdp.detach();
 results.push({...r,limits,aligned,pinch:true,wheel:true});

}
assert.equal(errors.length,0,errors.join('\n'));fs.writeFileSync(path.join(out,'report.json'),JSON.stringify({passed:true,results,errors},null,2));console.log('PASS three coherent chapters: one original background, unchanged local placement, shared 2x zoom, pinch/wheel and no gesture collection.');
}finally{await browser.close();server.close();}})().catch(e=>{console.error(e);process.exitCode=1;});
