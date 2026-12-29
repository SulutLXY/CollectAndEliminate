const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
if(require('../configs/levels/warehouse-collection.json').layoutRevision==='saved-prefab'){require('./check-warehouse-live-layout.cjs');process.exit(0);}
const root=path.resolve(__dirname,'..');
const ts=require(process.env.TYPESCRIPT_PATH||'D:/CocosCreator/v3.8.8/resources/app.asar.unpacked/node_modules/typescript');
require.extensions['.ts']=(m,f)=>m._compile(ts.transpileModule(fs.readFileSync(f,'utf8'),{compilerOptions:{target:ts.ScriptTarget.ES2018,module:ts.ModuleKind.CommonJS}}).outputText,f);
const {CollectionModel}=require('../assets/scripts/core/CollectionModel.ts');
const {validateCollectionConfig}=require('../assets/scripts/config/LevelDefinition.ts');
const read=p=>JSON.parse(fs.readFileSync(path.join(root,p),'utf8'));
const prefab=read('assets/bundles/LevelPart/level-warehouse/prefabs/chapters/Level001.prefab'),cfg=read('configs/levels/chapters/chapter-01.json');validateCollectionConfig(cfg);
const items=[];const bindings=new Map();
function walk(node){
 const components=node._components.map(c=>prefab[c.__id__]),b=components.find(c=>c.assetKey&&c.id);
 if(b){assert(!bindings.has(b.id),'duplicate binding '+b.id);bindings.set(b.id,{node,b,components});if(b.role==='item')items.push(b.id);}
 node._children.forEach(c=>walk(prefab[c.__id__]));
}walk(prefab[prefab[0].data.__id__]);
assert.equal(items.length,cfg.items.length);assert.equal(new Set(cfg.items.map(i=>i.id)).size,items.length);
const definitions=cfg.items.map(item=>{
 const {node,b,components}=bindings.get(item.id);assert.equal(b.assetKey,item.assetKey);assert.equal(b.role,'item');
 const {width:w,height:h}=components.find(c=>c.__type__==='cc.UITransform')._contentSize;
 const a=node._euler.z*Math.PI/180,c=Math.cos(a),s=Math.sin(a);
 const point=(u,v)=>{const x=(u-.5)*w*node._lscale.x,y=(.5-v)*h*node._lscale.y;return {x:627+node._lpos.x+c*x-s*y,y:627-node._lpos.y-s*x-c*y};};
 const polys=item.shape.map(p=>Array.from({length:p.length/2},(_,i)=>point(p[i*2],p[i*2+1]))),center=point(.5,.5);
 return {...item,...center,scale:1,angle:0,order:items.indexOf(item.id),hitPolygons:polys};
});
const stock={};cfg.items.forEach(i=>stock[i.kind]=(stock[i.kind]||0)+1);const demand={};cfg.orders.forEach(o=>demand[o.kind]=(demand[o.kind]||0)+o.required);assert.deepEqual(demand,stock);
const policy=read('configs/levels/warehouse-collection.json');
cfg.orders.forEach((o,index)=>{
 assert(o.required>=policy.orderBatchSize.min&&o.required<=policy.orderBatchSize.max,'Order size must be 3–7');
 const previous=cfg.orders.slice(0,index).map((p,i)=>p.kind===o.kind?i:-1).filter(i=>i>=0).pop();
 if(previous!==undefined)assert(index-previous>=3,'Repeated category needs at least two other orders between batches');
});
for(const [kind,batches] of Object.entries(policy.orderQuantities))assert.deepEqual(cfg.orders.filter(o=>o.kind===kind).map(o=>o.required),batches);
if(!process.argv.includes('--current-layout')){
const backup=read(policy.baselinePrefab||'outputs/旧仓库_关卡重配_20261217/Level001_用户布局_配置前.prefab.json');
assert.equal(prefab.length,backup.length);prefab.forEach((obj,i)=>{
 if(obj.__type__==='cc.Node')for(const field of ['_lpos','_lrot','_lscale','_euler','_children','_active'])assert.deepEqual(obj[field],backup[i][field],obj._name+' '+field);
 if(obj.__type__==='cc.UITransform')assert.deepEqual(obj._contentSize,backup[i]._contentSize);
});
}
const base=new CollectionModel(definitions,cfg.orders);
function simulate(orders){
 const model=new CollectionModel([],orders),steps=[];let peakTray=0;
 model.items=base.items.map(i=>({...i,removed:false,blockers:new Set(i.blockers),blocks:new Set(i.blocks)}));
 while(model.status==='playing'){
  const target=model.hint();if(!target)break;const result=model.collect(target.id);assert(result.ok);steps.push({id:target.id,kind:target.kind,destination:result.destination});peakTray=Math.max(peakTray,model.tray.length);
 }
 return {model,steps,peakTray};
}
if(process.argv.includes('--find-order')){
 function* permutations(a){if(!a.length){yield [];return;}for(let i=0;i<a.length;i++)for(const rest of permutations(a.filter((_,j)=>i!==j)))yield [a[i],...rest];}
 const kinds=Object.keys(stock),initial=['badge','glove'],preferred=[...permutations(kinds.filter(k=>!initial.includes(k)))].map(p=>[...initial,...p]);
 let found=null;
 for(const priority of [...preferred,...permutations(kinds)]){
  const orders=[...cfg.orders].sort((a,b)=>Number(a.id.slice(-1))-Number(b.id.slice(-1))||priority.indexOf(a.kind)-priority.indexOf(b.kind));
  const result=simulate(orders);if(result.model.status==='won'){found={priority,orders,peakTray:result.peakTray};break;}
 }
 assert(found,'No safe category priority found');fs.writeFileSync(path.join(root,'docs/generated/warehouse-order-candidate.json'),JSON.stringify(found,null,2));console.log(JSON.stringify(found));process.exit(0);
}
const {model,steps,peakTray}=simulate(cfg.orders);
const report={passed:model.status==='won',status:model.status,stock,demand,collectibles:items.length,collected:model.steps,remaining:model.remaining,peakTray,capacity:model.capacity,layoutUnchanged:process.argv.includes('--current-layout')?null:true,steps};
fs.writeFileSync(path.join(root,'docs/generated/warehouse-layout-check.json'),JSON.stringify(report,null,2)+'\n');
assert.equal(model.status,'won','Configured hints must finish without filling the tray');assert.equal(model.remaining,0);
console.log('PASS authored layout unchanged; '+items.length+' collectibles, all stock assigned; full clear without ads, peak tray '+peakTray+'/7.');
