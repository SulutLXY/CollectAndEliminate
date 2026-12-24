const fs=require('node:fs'),path=require('node:path'),http=require('node:http'),assert=require('node:assert/strict');
const {chromium}=require(process.env.UI_PLAYWRIGHT_PATH||'playwright');
const root=path.resolve(__dirname,'..'),build=path.join(root,'build/web-mobile'),out=path.join(root,'docs/generated/scene-presentation-browser');fs.mkdirSync(out,{recursive:true});
const server=http.createServer((req,res)=>{if(req.url==='/favicon.ico'){res.writeHead(204);return res.end();}const p=path.resolve(build,'.'+(req.url==='/'?'/index.html':decodeURIComponent(req.url.split('?')[0])));if(!p.startsWith(build+path.sep)){res.writeHead(403);return res.end();}fs.readFile(p,(e,d)=>{if(e){res.writeHead(404);return res.end();}res.setHeader('Content-Type',({'.js':'text/javascript','.html':'text/html','.json':'application/json','.png':'image/png','.jpg':'image/jpeg','.css':'text/css'})[path.extname(p)]||'application/octet-stream');res.end(d);});});
(async()=>{await new Promise(ok=>server.listen(0,'127.0.0.1',ok));const browser=await chromium.launch({channel:'msedge',headless:true,args:['--disable-gpu-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader']}),page=await browser.newPage({viewport:{width:375,height:834}}),errors=[],results=[];
page.on('pageerror',e=>errors.push(e.message));page.on('console',m=>{if(m.type()==='error')errors.push(m.text());});page.on('response',r=>{if(r.status()>=400)errors.push(r.status()+' '+r.url());});
try{await page.addInitScript(()=>localStorage.setItem('relic-moving.save.v1',JSON.stringify({version:1,campaign:'script-seven-v1',coins:0,hints:0,giftBoxes:0,experience:0,unlockedLevel:3,records:{},relics:[],daily:{claimed:0,lastDate:''},subscribed:false,settings:{music:true,sound:true},receipts:[]})));await page.goto('http://127.0.0.1:'+server.address().port+'/');await page.waitForFunction(()=>globalThis.__RELIC_DEBUG__?.state().route==='home'&&!globalThis.__RELIC_DEBUG__.state().loading);
for(const id of [1,2,3]){
 await page.evaluate(async id=>{const cc=await globalThis.System.import('cc'),app=cc.director.getScene().getComponentInChildren(cc.js.getClassByName('AppRoot'));await app.play(id);},id);
 await page.waitForFunction(id=>{const s=globalThis.__RELIC_DEBUG__.state();return !s.loading&&s.gameplay?.chapterId===id;},id);
 await page.waitForTimeout(250);
 const r=await page.evaluate(async()=>{const cc=await globalThis.System.import('cc'),session=cc.director.getScene().getComponentInChildren(cc.js.getClassByName('GameplaySession')),scene=session.sceneView.root,t=scene.getComponent(cc.UITransform),g=globalThis.__RELIC_DEBUG__.state().gameplay,hud=session.node.getComponentInChildren(cc.js.getClassByName('GameplayHud'));
  const rt=session.node.getComponent(cc.UITransform),points=hud.orders.map(o=>{const b=o.npc.getComponent(cc.UITransform).getBoundingBoxToWorld();return rt.height/2-rt.convertToNodeSpaceAR(new cc.Vec3(b.x,b.y+b.height)).y;});
  return {id:g.chapterId,ui:g.ui,scale:g.boardToUi,sceneSize:[t.width,t.height],viewport:g.viewport,npcTop:Math.min(...points),decorativeBindings:session.node.getChildByName('SceneBackdrop').getComponentsInChildren(cc.js.getClassByName('ChapterBinding')).filter(b=>b.role==='item').length,backgroundCount:(()=>{const b=session.node.getComponentsInChildren(cc.js.getClassByName('ChapterBinding')).find(b=>b.assetKey.startsWith('backgrounds/')),id=b.node.getComponent(cc.Sprite).spriteFrame.uuid;return session.node.getComponentsInChildren(cc.Sprite).filter(s=>s.spriteFrame?.uuid===id).length;})()};});
 const a=r.ui.scene,m=r.scale,[w,h]=r.sceneSize,eps=.1;
 assert.equal(r.viewport,null,'contain mode has no native pan');assert(Math.abs(m.scaleX-m.scaleY)<1e-6&&m.scaleX>0&&m.scaleX<1,'uniform contain scale');
 assert(m.offsetX>=a.x-eps&&m.offsetY>=a.y-eps&&m.offsetX+w*m.scaleX<=a.x+a.width+eps&&m.offsetY+h*m.scaleY<=a.y+a.height+eps,'entire chapter lies inside playable area');
 assert(Math.abs(r.ui.background.top-r.npcTop)<eps,'background starts at NPC top');assert(r.ui.background.bottom>=a.y+a.height-eps);assert.equal(r.decorativeBindings,0,'background area has no collectibles');assert.equal(r.backgroundCount,1,'exactly one original background per chapter');
 results.push(r);
 for(let guard=0;await page.evaluate(()=>!!globalThis.__RELIC_DEBUG__.state().gameplay?.dialogue);guard++){
  assert(guard<60);await page.waitForTimeout(210);const b=await page.locator('canvas').boundingBox();await page.mouse.click(b.x+630/750*b.width,b.y+1590/1668*b.height);
 }
 await page.screenshot({path:path.join(out,'level-'+id+'.png')});
}
assert.equal(errors.length,0,errors.join('\n'));fs.writeFileSync(path.join(out,'report.json'),JSON.stringify({passed:true,results,errors},null,2));console.log('PASS all three chapters: complete uniform fit, NPC-aligned single original background and no duplicate collectible bindings.');
}finally{await browser.close();server.close();}})().catch(e=>{console.error(e);process.exitCode=1;});
