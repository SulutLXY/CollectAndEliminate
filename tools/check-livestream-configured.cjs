const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const {definitions}=require('./lib/collection-prefab-layout.cjs'),{evaluator}=require('./lib/collection-order-difficulty.cjs');
const {validateCollectionConfig,validateLevelRegistry}=require('../assets/scripts/config/LevelDefinition.ts');
const root=path.resolve(__dirname,'..'),read=p=>JSON.parse(fs.readFileSync(path.join(root,p),'utf8'));
const cfg=read('configs/levels/chapters/chapter-03.json'),policy=read('configs/levels/livestream-collection.json'),manifest=read(policy.classificationManifest),report=read('docs/generated/livestream-import.json');
const source=fs.readFileSync(path.join(root,policy.authorityPrefab),'utf8'),prefab=JSON.parse(source),hash=crypto.createHash('sha256').update(source).digest('hex');
validateCollectionConfig(cfg);const registry=read('configs/levels/registry.json');validateLevelRegistry(registry);
assert.equal(hash,report.authorityPrefabSHA256);assert.equal(hash,manifest.authorityPrefabSHA256);assert.equal(manifest.status,'configured');
const node=prefab[prefab[0].data.__id__],size=node._components.map(c=>prefab[c.__id__]).find(c=>c.__type__==='cc.UITransform')._contentSize;
assert.deepEqual([size.width,size.height],registry.levels.find(l=>l.id===cfg.id).designSize);
assert.deepEqual(read('assets/bundles/LevelPart/level-livestream/configs/chapter-03.json'),cfg);assert.deepEqual(read('assets/bundles/LevelPart/level-livestream/configs/scene-items.json').items,cfg.items);
const stock={},demand={},bindings=new Map();for(const o of prefab)if(o.role){assert(!bindings.has(o.id),'Duplicate ID '+o.id);bindings.set(o.id,o);}
const catalog=require('./lib/asset-locations.cjs').propCatalog();
for(const item of cfg.items){stock[item.kind]=(stock[item.kind]||0)+1;assert.equal(bindings.get(item.id)?.assetKey,item.assetKey);if(policy.classificationAuthority==='prop-catalog'){const binding=bindings.get(item.id),node=prefab[binding.node.__id__],sprite=node._components.map(c=>prefab[c.__id__]).find(c=>c.__type__==='cc.Sprite'),physical=catalog.find(a=>a.spriteFrame===sprite._spriteFrame.__uuid__&&!a.retired);assert(physical&&physical.collectionKinds.includes(item.kind));assert.equal(item.assetKey.split('/')[1],physical.type);}else assert.equal(item.assetKey.split('/')[1],item.kind);}
assert.equal([...bindings.values()].filter(b=>b.role==='item').length,cfg.items.length);
cfg.orders.forEach((o,i)=>{const bounds=policy.orderBatchSizeOverrides[o.kind]||policy.orderBatchSize;assert(o.required>=bounds.min&&o.required<=bounds.max);assert(!cfg.orders.slice(Math.max(0,i-2),i).some(p=>p.kind===o.kind));demand[o.kind]=(demand[o.kind]||0)+o.required;});assert.deepEqual(stock,demand);
assert.deepEqual(cfg.story.kindNames,Object.fromEntries(manifest.categories.map(c=>[c.kind,c.name])));
for(const c of manifest.categories)assert.equal(stock[c.kind],c.count);
assert(!stock.measuring_cup);assert(!cfg.items.some(i=>['level003-028','level003-061','level003-113'].includes(i.id)));
const evaluate=evaluator(definitions(prefab,cfg.items)),hint=evaluate.run(cfg.orders,'hint'),metrics=evaluate.assess(cfg.orders,2048,9401001);
assert.equal(hint.status,'won');assert(hint.peakTray<=3);assert.equal(metrics.losses,0);assert(metrics.worstPeak<=4);
const result={passed:true,collectibles:cfg.items.length,categories:manifest.categories.length,orders:cfg.orders.length,stock,hintPeakTray:hint.peakTray,difficulty:{runs:metrics.runs,wins:metrics.wins,worstPeak:metrics.worstPeak,meanPeak:metrics.meanPeak},allIDsUnique:true,allPropsBound:true};
fs.writeFileSync(path.join(root,'docs/generated/livestream-layout-check.json'),JSON.stringify(result,null,2)+'\n');console.log('PASS configured Level003:',JSON.stringify(result));
