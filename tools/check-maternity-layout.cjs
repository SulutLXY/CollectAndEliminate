const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const root=path.resolve(__dirname,'..');
const ts=require('D:/CocosCreator/v3.8.8/resources/app.asar.unpacked/node_modules/typescript');
require.extensions['.ts']=(m,f)=>m._compile(ts.transpileModule(fs.readFileSync(f,'utf8'),{compilerOptions:{target:ts.ScriptTarget.ES2018,module:ts.ModuleKind.CommonJS}}).outputText,f);
const {CollectionModel}=require('../assets/scripts/core/CollectionModel.ts');
const {validateCollectionConfig,validateLevelRegistry}=require('../assets/scripts/config/LevelDefinition.ts');
const read=p=>JSON.parse(fs.readFileSync(path.join(root,p),'utf8')),write=(p,v)=>fs.writeFileSync(path.join(root,p),JSON.stringify(v,null,2)+'\n');
const prefab=read('assets/bundles/LevelPart/level-maternity/prefabs/chapters/Level006.prefab'),cfg=read('configs/levels/chapters/chapter-06.json'),registry=read('configs/levels/registry.json');validateCollectionConfig(cfg);validateLevelRegistry(registry);
const entry=registry.levels.find(e=>e.id==='chapter-06'),report=read('docs/generated/maternity-import.json'),[sceneWidth,sceneHeight]=report.designSize;assert.deepEqual(entry.designSize,report.designSize);assert(['native-pan','cover-pan'].includes(entry.scenePresentation));assert.equal(entry.scene.path,'prefabs/chapters/Level006');
const rootNode=prefab[prefab[0].data.__id__],size=prefab[rootNode._components[0].__id__]._contentSize;assert.equal(size.width,sceneWidth);assert.equal(size.height,sceneHeight);assert.deepEqual([rootNode._lscale.x,rootNode._lscale.y,rootNode._lscale.z],[1,1,1]);
const ids=[],bindings=new Map();
function walk(n){const components=n._components.map(c=>prefab[c.__id__]),b=components.find(c=>c.id&&c.role==='item');if(b){assert(!bindings.has(b.id));ids.push(b.id);bindings.set(b.id,{n,b,components});}n._children.forEach(c=>walk(prefab[c.__id__]));}walk(rootNode);
assert.equal(ids.length,report.collectibleInstances);assert.equal(cfg.items.length,report.collectibleInstances);
const definitions=cfg.items.map(i=>{const {n,b,components}=bindings.get(i.id);assert.equal(b.assetKey,i.assetKey);const {width:w,height:h}=components.find(c=>c.__type__==='cc.UITransform')._contentSize;const a=n._euler.z*Math.PI/180,c=Math.cos(a),s=Math.sin(a);const point=(u,v)=>{const x=(u-.5)*w,y=(.5-v)*h;return {x:sceneWidth/2+n._lpos.x+c*x-s*y,y:sceneHeight/2-n._lpos.y-s*x-c*y};};return {...i,...point(.5,.5),scale:1,angle:0,order:ids.indexOf(i.id),hitPolygons:i.shape.map(p=>Array.from({length:p.length/2},(_,j)=>point(p[j*2],p[j*2+1])))};});
const stock={},demand={};cfg.items.forEach(i=>stock[i.kind]=(stock[i.kind]||0)+1);cfg.orders.forEach(o=>{assert(o.required>=3&&o.required<=7);demand[o.kind]=(demand[o.kind]||0)+o.required;});assert.deepEqual(stock,demand);
if(process.argv.includes('--small-batches'))cfg.orders=Object.keys(stock).flatMap(kind=>{const count=Math.max(1,Math.min(Math.floor(stock[kind]/3),Math.ceil(stock[kind]/4))),q=Math.floor(stock[kind]/count),extra=stock[kind]%count;return Array.from({length:count},(_,j)=>({id:'maternity-'+kind+'-'+(j+1),kind,required:q+(j>=count-extra?1:0)}));});
const base=new CollectionModel(definitions,cfg.orders);
function simulate(orders){const model=new CollectionModel([],orders),steps=[];let peakTray=0;model.items=base.items.map(i=>({...i,removed:false,blockers:new Set(i.blockers),blocks:new Set(i.blocks)}));while(model.status==='playing'){const target=model.hint();if(!target)break;const result=model.collect(target.id);assert(result.ok);steps.push({id:target.id,kind:target.kind,destination:result.destination});peakTray=Math.max(peakTray,model.tray.length);}return {model,steps,peakTray};}
if(process.argv.includes('--find-order')&&simulate(cfg.orders).model.status!=='won'){
 let randomState=6102026;const random=()=>{randomState=(Math.imul(randomState,1664525)+1013904223)>>>0;return randomState/4294967296;};
 let found=null,best=0;const kinds=Object.keys(stock);
 for(let trial=0;trial<12000&&!found;trial++){
  const queues=Object.fromEntries(kinds.map(k=>[k,cfg.orders.filter(o=>o.kind===k)])),orders=[];
  function arrange(){
   if(orders.length===cfg.orders.length)return true;
   const choices=kinds.filter(k=>queues[k].length&&!orders.slice(-2).some(o=>o.kind===k)).map(k=>({k,tie:random()})).sort((a,b)=>a.tie-b.tie);
   for(const {k} of choices){const order=queues[k].shift();orders.push(order);const left=cfg.orders.length-orders.length;
    const feasible=kinds.every(t=>{const recent=orders.slice(-2).map(o=>o.kind).lastIndexOf(t);const wait=recent<0?0:recent+1;return queues[t].length<=Math.max(0,Math.floor((left-1-wait)/3)+1);});
    if(feasible&&arrange())return true;orders.pop();queues[k].unshift(order);
   }return false;
  }
  if(!arrange())continue;const result=simulate(orders);best=Math.max(best,result.model.steps);
  if(result.model.status==='won')found={priority:orders.slice(0,8).map(o=>o.kind),orders,peakTray:result.peakTray,trial};
  if(trial&&trial%2000===0)console.log('Order candidates '+trial+'; best partial clear '+best+'/'+ids.length);
 }
 assert(found,'No safe staggered sequence found');cfg.orders=found.orders;write('configs/levels/chapters/chapter-06.json',cfg);const r=read('docs/generated/maternity-import.json');r.orders=cfg.orders;write('docs/generated/maternity-import.json',r);write(r.outputDirectory+'/项目导入清单.json',r);const policy=read('configs/levels/maternity-collection.json');policy.orderPriority=found.priority;policy.orderQuantities=Object.fromEntries(Object.keys(stock).map(k=>[k,cfg.orders.filter(o=>o.kind===k).map(o=>o.required)]));write('configs/levels/maternity-collection.json',policy);const level=read('configs/campaigns/human-unclaimed-v2/levels/level-006/level.json');level.orderWaves=[{id:'staggered-schedule',orders:cfg.orders}];write('configs/campaigns/human-unclaimed-v2/levels/level-006/level.json',level);
}
cfg.orders.forEach((o,index)=>{const previous=cfg.orders.slice(0,index).map((p,i)=>p.kind===o.kind?i:-1).filter(i=>i>=0).pop();if(previous!==undefined)assert(index-previous>=3,'same category needs staggered waves');});
const {model,steps,peakTray}=simulate(cfg.orders);write('docs/generated/maternity-layout-check.json',{passed:model.status==='won',stock,demand,collectibles:ids.length,status:model.status,collected:model.steps,remaining:model.remaining,peakTray,steps,sceneSize:[sceneWidth,sceneHeight],nativeScale:1});assert.equal(model.status,'won','Hint must fully clear without rewarded unlock');assert.equal(model.remaining,0);console.log('PASS Level006: '+ids.length+' items, '+cfg.orders.length+' staggered orders, native '+sceneWidth+'x'+sceneHeight+'; full clear peak tray '+peakTray+'/7.');
