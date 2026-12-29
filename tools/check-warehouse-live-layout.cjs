const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const {definitions,simulator}=require('./lib/collection-prefab-layout.cjs');
const {validateCollectionConfig}=require('../assets/scripts/config/LevelDefinition.ts');
const root=path.resolve(__dirname,'..'),read=p=>JSON.parse(fs.readFileSync(path.join(root,p),'utf8'));
const cfg=read('configs/levels/chapters/chapter-01.json'),policy=read('configs/levels/warehouse-collection.json'),source=fs.readFileSync(path.join(root,policy.layoutAuthority),'utf8'),prefab=JSON.parse(source);
validateCollectionConfig(cfg);
const scene=prefab[prefab[0].data.__id__],size=scene._components.map(c=>prefab[c.__id__]).find(c=>c.__type__==='cc.UITransform')._contentSize,designSize=[size.width,size.height];
for(const p of ['configs/levels/registry.json','assets/bundles/LevelPart/level-config/configs/levels.json']){const level=read(p).levels.find(l=>l.id===cfg.id);assert.deepEqual(level.designSize,designSize);assert.equal(level.scenePresentation,'cover-pan');}
assert.deepEqual(read('assets/bundles/LevelPart/level-warehouse/configs/chapter-01.json'),cfg);assert.deepEqual(read('assets/bundles/LevelPart/level-warehouse/configs/scene-items.json').items,cfg.items);
const stock={},demand={};for(const i of cfg.items)stock[i.kind]=(stock[i.kind]||0)+1;
cfg.orders.forEach((o,i)=>{assert(o.required>=policy.orderBatchSize.min&&o.required<=policy.orderBatchSize.max);assert(!cfg.orders.slice(Math.max(0,i-2),i).some(p=>p.kind===o.kind));demand[o.kind]=(demand[o.kind]||0)+o.required;});assert.deepEqual(stock,demand);
assert.deepEqual(Object.keys(policy.orderQuantities).sort(),Object.keys(stock).sort());
for(const [kind,batches] of Object.entries(policy.orderQuantities))assert.deepEqual(cfg.orders.filter(o=>o.kind===kind).map(o=>o.required),batches);
const sync=read('docs/generated/warehouse-gameplay-sync.json');assert.equal(sync.authorityPrefabSHA256,crypto.createHash('sha256').update(source).digest('hex'));
const result=simulator(definitions(prefab,cfg.items))(cfg.orders);assert.equal(result.status,'won');assert.equal(result.remaining,0);
const report={passed:true,designSize,collectibles:cfg.items.length,orders:cfg.orders.length,stock,demand,...result,layoutPreserved:true};
fs.writeFileSync(path.join(root,'docs/generated/warehouse-layout-check.json'),JSON.stringify(report,null,2)+'\n');
console.log(`PASS current warehouse: ${cfg.items.length} items, ${cfg.orders.length} orders, ${designSize.join('x')}; complete clear peak tray ${result.peakTray}/7.`);
