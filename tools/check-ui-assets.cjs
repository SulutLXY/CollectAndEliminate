const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const root=path.resolve(__dirname,'..');
function files(dir){return fs.readdirSync(dir,{withFileTypes:true}).flatMap(e=>e.isDirectory()?files(path.join(dir,e.name)):[path.join(dir,e.name)]);}
const paths=files(path.join(root,'assets')),uuids=new Map();
for(const p of paths.filter(p=>p.endsWith('.meta'))){const m=JSON.parse(fs.readFileSync(p,'utf8'));assert(!uuids.has(m.uuid),`duplicate UUID ${m.uuid}`);uuids.set(m.uuid,p.slice(0,-5));for(const s of Object.values(m.subMetas||{}))uuids.set(s.uuid,p.slice(0,-5));}
const bundleRoot=path.join(root,'assets','bundles');
const bundles=fs.readdirSync(bundleRoot,{withFileTypes:true}).filter(e=>e.isDirectory()).map(e=>e.name);
const requiredBundles=['ui-common','ui-home','ui-collection','ui-levels','ui-message','ui-signin','ui-subscribe','ui-gameplay','level-stories','level-tomb'];
assert(requiredBundles.every(b=>bundles.includes(b)),'missing required UI/gameplay bundle');
let count=0;
for(const bundle of bundles){
 const dir=path.join(bundleRoot,bundle),m=JSON.parse(fs.readFileSync(dir+'.meta','utf8'));
 assert.equal(m.userData.isBundle,true);assert.equal(m.userData.bundleConfigID,'local-subpackage');
 for(const p of files(dir)){
  assert(!/\.(psd|jpg|jpeg)$/i.test(p),`source/editor-only asset in bundle ${p}`);
  if(p.endsWith('.prefab')){
   count++;const data=JSON.parse(fs.readFileSync(p,'utf8'));
   assert.equal(data[0].__type__,'cc.Prefab');
   for(const obj of data){
    if(obj.__type__==='cc.Sprite'){
     const target=uuids.get(obj._spriteFrame.__uuid__);assert(target,`missing sprite ${obj._spriteFrame.__uuid__}`);
     const targetBundle=path.relative(bundleRoot,target).split(path.sep)[0];
     assert(target.startsWith(dir+path.sep)||targetBundle.startsWith('shared-')||targetBundle==='characters',`illegal cross-feature dependency: ${p} -> ${target}`);
    }
   }
   for(const match of JSON.stringify(data).matchAll(/"__id__":(\d+)/g))assert(Number(match[1])<data.length,`invalid internal id in ${p}`);
  }
 }
}
assert(count>=requiredBundles.length,'missing feature prefabs');
if(bundles.includes('characters')){
 const characterDir=path.join(bundleRoot,'characters');
 const catalog=JSON.parse(fs.readFileSync(path.join(characterDir,'configs/characters.json'),'utf8'));
 let expressions=0,portraits=0;
 for(const character of Object.values(catalog.characters)){
  for(const [kind,assets] of [['expressions',character.expressions],['portraits',character.portraits]]){
   for(const asset of Object.values(assets)){
    const p=path.join(characterDir,asset.path+'.png'),png=fs.readFileSync(p);
    assert.equal(png.toString('ascii',1,4),'PNG',`not a PNG: ${p}`);
    const w=png.readUInt32BE(16),h=png.readUInt32BE(20);
    assert(w>0&&h>0&&w<=512&&h<=512,`character exceeds 512x512: ${p}`);
    assert.equal(w,asset.width);assert.equal(h,asset.height);
    assert.equal(png[25],6,`character alpha channel missing: ${p}`);
    assert.equal(uuids.get(asset.spriteFrame),p,`wrong character sprite reference: ${p}`);
    if(kind==='expressions')expressions++;else portraits++;
   }
  }
  assert(fs.existsSync(path.join(characterDir,character.prefab+'.prefab')));
 }
 console.log(`PASS character textures: ${expressions} expressions + ${portraits} portraits, RGBA PNG, all <=512x512.`);
}
for(const platform of ['web-mobile','bytedance-mini-game']){
 const cfg=JSON.parse(fs.readFileSync(path.join(root,'configs/build',platform+'.json'),'utf8'));
 assert.deepEqual(cfg.bundleConfigs.map(b=>b.name).sort(),[...bundles].sort());assert.equal(cfg.scenes.length,1);assert(cfg.scenes[0].url.endsWith('Boot.scene'));
 if(platform==='bytedance-mini-game')assert(cfg.bundleConfigs.every(b=>b.compressionType==='subpackage'&&!b.isRemote));
}
const boot=JSON.parse(fs.readFileSync(path.join(root,'assets/scenes/Boot.scene'),'utf8'));
assert(!bundles.includes('gameplay'),'legacy mixed gameplay bundle must not return');
const registry=JSON.parse(fs.readFileSync(path.join(root,'assets/bundles/level-config/configs/levels.json'),'utf8'));
assert.deepEqual(registry,JSON.parse(fs.readFileSync(path.join(root,'configs/levels/registry.json'),'utf8')),'registry changed: run npm run levels:build');
const prefab=(ref)=>JSON.parse(fs.readFileSync(path.join(bundleRoot,ref.bundle,ref.path+'.prefab'),'utf8'));
for(const level of registry.levels){
 assert(level.scene.bundle.startsWith('level-'),'chapter art must belong to a level bundle');
 const ui=registry.uiProfiles[level.uiProfile];assert(ui.page.bundle.startsWith('ui-'),'functional UI must belong to a UI bundle');
 const scene=prefab(level.scene),page=prefab(ui.page);
 assert(page.some(n=>n.__type__==='cc.Node'&&n._name==='SceneSlot'),'UI scene mount missing');
 assert(!scene.some(n=>n.__type__==='cc.Node'&&['SceneSlot','HudRoot','DialogueSlot','Action_undo','Action_hint','Order_0'].includes(n._name)),'UI nodes leaked into chapter prefab');
 assert(!page.some(n=>n.role==='item'||n.role==='hotspot'),'chapter bindings leaked into UI prefab');
 if(level.mode==='collection'){
  const data=JSON.parse(fs.readFileSync(path.join(bundleRoot,level.config.bundle,level.config.path+'.json'),'utf8'));
  assert.deepEqual(data,JSON.parse(fs.readFileSync(path.join(root,'configs/levels/chapters',level.id+'.json'),'utf8')),'chapter config changed: run npm run levels:build');
  const bindings=scene.filter(n=>n.role==='item'),ids=bindings.map(b=>b.id);assert.equal(new Set(ids).size,ids.length,'duplicate chapter instance IDs');
  assert.equal(ids.length,data.items.length,'chapter/config item count mismatch');
  for(const item of data.items){const binding=bindings.find(b=>b.id===item.id);assert(binding&&binding.assetKey===item.assetKey,'missing or mismatched chapter binding');assert(!['x','y','box','order'].some(k=>k in item),'placement must be authored only in the chapter prefab');}
 }
}
assert(!fs.existsSync(path.join(bundleRoot,'level-dorm/prefabs/dorm/DormPage.prefab')),'functional dorm page leaked into scene bundle');
console.log(`PASS UI/chapter boundaries: ${registry.levels.length} registered levels, separate resource/config refs and stable item IDs.`);
if(bundles.includes('level-dorm')){
 const manifest=JSON.parse(fs.readFileSync(path.join(root,'docs/generated/dorm-asset-manifest.json'),'utf8'));
 const byKey=new Map(),byPath=new Map(),folder=path.join(bundleRoot,'level-dorm');
 for(const layer of Object.values(manifest.variants).flat()){
  assert(layer.assetKey,`missing shared asset identity: ${layer.name}`);
  const resource=layer.path+'|'+layer.spriteFrame;
  if(byKey.has(layer.assetKey))assert.equal(byKey.get(layer.assetKey),resource,`one style exported more than once: ${layer.assetKey}`);
  byKey.set(layer.assetKey,resource);assert(!byPath.has(layer.path)||byPath.get(layer.path)===layer.assetKey,'different identities exported to one PNG');byPath.set(layer.path,layer.assetKey);
  assert.equal(uuids.get(layer.spriteFrame),path.join(folder,layer.path+'.png'));
 }
 const png=files(path.join(folder,'textures')).filter(p=>p.endsWith('.png'));assert.equal(png.length,byKey.size,'orphan or duplicate dorm PNG');
 console.log(`PASS dorm shared masters: ${byKey.size} styles for ${manifest.variants.complete.length} scene nodes; no per-instance texture copies.`);
}
assert(!JSON.stringify(boot).includes('__uuid__'),'Boot must not reference any subpackage art/prefab');
console.log(`PASS UI asset graph: ${bundles.length} bundles, ${count} prefabs, all texture references local; Boot has no subpackage static references.`);
const built=process.argv[2];
if(built){
 const dir=path.resolve(built),game=JSON.parse(fs.readFileSync(path.join(dir,'game.json'),'utf8'));
 const subs=game.subpackages||game.subPackages;assert(Array.isArray(subs)&&bundles.every(b=>subs.some(s=>s.name===b)),'missing generated game.json subpackages');
 const entries=files(dir).filter(p=>!p.endsWith('.map')&&!p.includes(path.sep+'node_modules'+path.sep));
 const total=entries.reduce((n,p)=>n+fs.statSync(p).size,0);
 const main=entries.filter(p=>!p.startsWith(path.join(dir,'subpackages')+path.sep)).reduce((n,p)=>n+fs.statSync(p).size,0);
 assert(main<=4*1024*1024,`main package exceeds 4MiB: ${main}`);assert(total<=20*1024*1024,`package exceeds 20MiB: ${total}`);
 console.log(JSON.stringify({mainBytes:main,totalBytes:total,subpackageCount:subs.length}));
}
