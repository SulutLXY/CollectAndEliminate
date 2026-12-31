const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
require('./check-settlement-prefabs.cjs');
require('./check-ui-texture-catalog.cjs');
const root=path.resolve(__dirname,'..');
const locations=require('./lib/asset-locations.cjs'),enabled=locations.bundles(),builtin=locations.builtinAssets();
function files(dir){return fs.readdirSync(dir,{withFileTypes:true}).flatMap(e=>e.isDirectory()?files(path.join(dir,e.name)):[path.join(dir,e.name)]);}
const paths=files(path.join(root,'assets')),uuids=new Map();
for(const p of paths.filter(p=>p.endsWith('.meta'))){const m=JSON.parse(fs.readFileSync(p,'utf8'));assert(!uuids.has(m.uuid),`duplicate UUID ${m.uuid}`);uuids.set(m.uuid,p.slice(0,-5));for(const s of Object.values(m.subMetas||{}))uuids.set(s.uuid,p.slice(0,-5));}
const bundleRoot=path.join(root,'assets','bundles');
const bundles=[...enabled.keys()];
const requiredBundles=['MainUI','ui-gameplay','level-config'];
for(const retired of ['level-dorm','level-tomb','level-stories','level-car'])assert(!bundles.includes(retired),'retired bundle recreated: '+retired);
assert(requiredBundles.every(b=>bundles.includes(b)),'missing required UI/gameplay bundle');
assert(!bundles.includes('ui-fonts')&&!bundles.includes('characters'),'shared modules now belong to MainUI');
assert(enabled.get('MainUI').settings.priority>enabled.get('ui-gameplay').settings.priority,'shared UI assets must remain in the boot-loaded MainUI bundle');
assert(fs.existsSync(path.join(enabled.get('MainUI').dir,'ui-fonts/noto-serif-sc.ttf')),'missing subset Noto font');
for(const name of ['RelicUISans-Regular','RelicUISerif-ExtraBold'])assert(!fs.existsSync(path.join(enabled.get('MainUI').dir,'ui-fonts',name+'.ttf')),'retired embedded font restored: '+name);
let count=0;
for(const bundle of bundles){
 const dir=enabled.get(bundle).dir,m=JSON.parse(fs.readFileSync(dir+'.meta','utf8'));
 assert.equal(m.userData.isBundle,true);assert.equal(m.userData.bundleConfigID,'local-subpackage');
 for(const p of files(dir)){
  assert(!/\.psd$/i.test(p),`source/editor-only asset in bundle ${p}`);
  if(/\.(jpg|jpeg)$/i.test(p))assert(p.split(path.sep).includes('backgrounds'),'Only opaque backgrounds use JPEG');
  if(p.endsWith('.prefab')){
   count++;const data=JSON.parse(fs.readFileSync(p,'utf8'));
   assert.equal(data[0].__type__,'cc.Prefab');
   for(const obj of data){
    if(obj.__type__==='cc.Sprite'){
     const id=obj._spriteFrame.__uuid__,target=uuids.get(id)||builtin.get(id);assert(target,`missing sprite ${id}`);
     const targetBundle=[...enabled.values()].find(b=>target.startsWith(b.dir+path.sep))?.name;
     const sharedCharacter=target.startsWith(path.join(enabled.get('MainUI').dir,'characters')+path.sep);
     const sharedProp=bundle.startsWith('level-')&&locations.propCatalog().some(a=>!a.retired&&a.spriteFrame===id&&target===path.join(root,a.file));
     assert(builtin.has(id)||target.startsWith(dir+path.sep)||targetBundle?.startsWith('shared-')||sharedCharacter||sharedProp,`illegal cross-feature dependency: ${p} -> ${target}`);
    }
   }
   for(const match of JSON.stringify(data).matchAll(/"__id__":(\d+)/g))assert(Number(match[1])<data.length,`invalid internal id in ${p}`);
   for(const obj of data.filter(o=>o.__type__==='cc.Label')){if(obj._font){assert(uuids.has(obj._font.__uuid__),'missing embedded font: '+p);assert.equal(obj._isSystemFontUsed,false);}else assert.equal(obj._isSystemFontUsed,true,'body text must use the system font: '+p);}
  }
 }
}
assert(count>=requiredBundles.length,'missing feature prefabs');
{
 const characterDir=path.join(enabled.get('MainUI').dir,'characters');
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
 for(const b of cfg.bundleConfigs)assert.equal(b.root,'db://'+locations.relative(enabled.get(b.name).dir));
 assert(cfg.includeModules.includes('animation'),'authored AnimationClip module must be included');
 if(platform==='bytedance-mini-game')assert(cfg.bundleConfigs.every(b=>b.compressionType==='subpackage'&&!b.isRemote));
}
const boot=JSON.parse(fs.readFileSync(path.join(root,'assets/scenes/Boot.scene'),'utf8'));
const gameplayPage=JSON.parse(fs.readFileSync(path.join(enabled.get('ui-gameplay').dir,'prefabs/gameplay/GameplayPage.prefab'),'utf8'));
const orderCards=gameplayPage.filter(c=>c.activePanel&&c.lockedPanel&&c.progress&&c.target);
assert.equal(orderCards.length,3);
assert.equal(new Set(orderCards.map(c=>c.npc?.__id__)).size,3,'order cards must have independent NPC bindings');
for(const card of orderCards)assert(/^item_NPC/.test(gameplayPage[card.npc?.__id__]?._name),'order NPC binding missing');
assert(!bundles.includes('gameplay'),'legacy mixed gameplay bundle must not return');
const registry=JSON.parse(fs.readFileSync(path.join(root,'assets/bundles/LevelPart/level-config/configs/levels.json'),'utf8'));
assert.deepEqual(registry,JSON.parse(fs.readFileSync(path.join(root,'configs/levels/registry.json'),'utf8')),'registry changed: run npm run levels:build');
const prefab=(ref)=>JSON.parse(fs.readFileSync(path.join(enabled.get(ref.bundle).dir,ref.path+'.prefab'),'utf8'));
for(const level of registry.levels){
 assert(level.scene.bundle.startsWith('level-'),'chapter art must belong to a level bundle');
 const ui=registry.uiProfiles[level.uiProfile];assert(ui.page.bundle.startsWith('ui-'),'functional UI must belong to a UI bundle');
 const scene=prefab(level.scene),page=prefab(ui.page);
 assert(page.some(n=>n.__type__==='cc.Node'&&n._name==='SceneSlot'),'UI scene mount missing');
 assert(!scene.some(n=>n.__type__==='cc.Node'&&['SceneSlot','HudRoot','DialogueSlot','Action_undo','Action_hint','Order_0'].includes(n._name)),'UI nodes leaked into chapter prefab');
 assert(!page.some(n=>n.role==='item'||n.role==='hotspot'),'chapter bindings leaked into UI prefab');
 if(level.mode==='collection'){
  const data=JSON.parse(fs.readFileSync(path.join(enabled.get(level.config.bundle).dir,level.config.path+'.json'),'utf8'));
  assert.deepEqual(data,JSON.parse(fs.readFileSync(path.join(root,'configs/levels/chapters',level.id+'.json'),'utf8')),'chapter config changed: run npm run levels:build');
  const bindings=scene.filter(n=>n.role==='item'),ids=bindings.map(b=>b.id);assert.equal(new Set(ids).size,ids.length,'duplicate chapter instance IDs');
  assert.equal(ids.length,data.items.length,'chapter/config item count mismatch');
  for(const item of data.items){const binding=bindings.find(b=>b.id===item.id);assert(binding&&binding.assetKey===item.assetKey,'missing or mismatched chapter binding');assert(!['x','y','box','order'].some(k=>k in item),'placement must be authored only in the chapter prefab');}
  if(locations.propCatalog().length){
   const rows=new Map(locations.propCatalog().filter(a=>!a.retired).map(a=>[a.spriteFrame,a]));
   for(const item of data.items){const binding=bindings.find(b=>b.id===item.id),node=scene[binding.node.__id__],sprite=node._components.map(c=>scene[c.__id__]).find(c=>c.__type__==='cc.Sprite'),row=rows.get(sprite._spriteFrame.__uuid__);assert(row&&row.collectionKinds.includes(item.kind),'prop catalog/gameplay classification mismatch: '+item.id);assert.equal(path.basename(path.dirname(uuids.get(sprite._spriteFrame.__uuid__))),row.type,'prop catalog/folder mismatch: '+item.id);}
  }else if(level.id==='chapter-01'){
   const policy=JSON.parse(fs.readFileSync(path.join(root,'configs/levels/warehouse-collection.json'),'utf8'));
   if(policy.classificationAuthority==='texture-folder')for(const item of data.items){
    const binding=bindings.find(b=>b.id===item.id),node=scene[binding.node.__id__];
    const sprite=node._components.map(c=>scene[c.__id__]).find(c=>c.__type__==='cc.Sprite');
    const png=uuids.get(sprite._spriteFrame.__uuid__);
    assert.equal(path.basename(path.dirname(png)),item.kind,'prop category differs from its actual texture folder: '+item.id);
   }
  }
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
