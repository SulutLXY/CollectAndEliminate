const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {definitions,simulator}=require('./lib/collection-prefab-layout.cjs');
const {validateCollectionConfig,validateLevelRegistry}=require('../assets/scripts/config/LevelDefinition.ts');
const root=path.resolve(__dirname,'..'),read=p=>JSON.parse(fs.readFileSync(path.join(root,p),'utf8'));
const cfg=read('configs/levels/chapters/chapter-02.json'),registry=read('configs/levels/registry.json');
const prefab=read('assets/bundles/LevelPart/level-restaurant/prefabs/chapters/Level002.prefab');
validateCollectionConfig(cfg);validateLevelRegistry(registry);
const node=prefab[prefab[0].data.__id__],size=node._components.map(r=>prefab[r.__id__]).find(c=>c.__type__==='cc.UITransform')._contentSize;
const sceneSize=[size.width,size.height],entry=registry.levels.find(e=>e.id===cfg.id);
assert.deepEqual(entry.designSize,sceneSize);assert.equal(entry.scene.path,'prefabs/chapters/Level002');assert.equal(entry.scenePresentation,'cover-pan');
assert.deepEqual(read('assets/bundles/LevelPart/level-restaurant/configs/chapter-02.json'),cfg);
assert.deepEqual(read('assets/bundles/LevelPart/level-restaurant/configs/scene-items.json').items,cfg.items);
const defs=definitions(prefab,cfg.items),stock={},demand={};
const policy=read('configs/levels/restaurant-collection.json');
cfg.items.forEach(i=>stock[i.kind]=(stock[i.kind]||0)+1);
cfg.orders.forEach((o,i)=>{const limits=(policy.orderBatchSizeOverrides||{})[o.kind]||policy.orderBatchSize;assert(o.required>=limits.min&&o.required<=limits.max);assert(!cfg.orders.slice(Math.max(0,i-2),i).some(p=>p.kind===o.kind));demand[o.kind]=(demand[o.kind]||0)+o.required;});
assert.deepEqual(stock,demand);
if(policy.classificationManifest){
 const manifest=read(policy.classificationManifest);
 assert.equal(manifest.categories.length,11);assert.deepEqual(cfg.story.kindNames,Object.fromEntries(manifest.categories.map(c=>[c.kind,c.name])));
 for(const category of manifest.categories)assert.deepEqual(cfg.items.filter(i=>i.kind===category.kind).map(i=>i.id).sort(),[...category.items].sort(),'Incorrect category '+category.name);
 for(const furniture of manifest.furniture){assert(!cfg.items.some(i=>i.id===furniture.id));assert(prefab.some(b=>b.id===furniture.id&&b.role==='furniture'));}
 assert.deepEqual(cfg.orders.filter(o=>o.kind==='electronics').map(o=>o.required),[2]);
}
const result=simulator(defs)(cfg.orders);
assert.equal(result.status,'won','Hint must clear without rewarded unlock');assert.equal(result.remaining,0);
let difficulty;
if(policy.orderDesign?.mode==='easy'){
 const evaluate=require('./lib/collection-order-difficulty.cjs').evaluator(defs);
 difficulty=evaluate.assess(cfg.orders,policy.orderDesign.validationSeeds||256,policy.orderDesign.validationSeedStart||521001);
 for(const order of cfg.orders.slice(0,2))assert(evaluate.base.available().filter(i=>i.kind===order.kind).length>=Math.min(policy.orderDesign.openingMinimumExposed||0,order.required),'Opening targets must be exposed');
 assert.equal(difficulty.losses,0,'All current-order-first player samples must clear');assert(difficulty.worstPeak<=policy.orderDesign.maxPeakTray,'Easy level requires storage headroom');
}
const report={passed:true,sceneSize,collectibles:defs.length,orders:cfg.orders.length,stock,demand,...result,difficulty,mirrorsAndParentTransformsApplied:true};
fs.writeFileSync(path.join(root,'docs/generated/restaurant-layout-check.json'),JSON.stringify(report,null,2)+'\n');
console.log(`PASS Level002: ${defs.length} items, ${cfg.orders.length} staggered orders, ${sceneSize.join('x')}; full clear peak tray ${result.peakTray}/7.`);
