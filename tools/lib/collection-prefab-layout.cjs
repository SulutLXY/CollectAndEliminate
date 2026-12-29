// Match ChapterSceneView's normalized-point conversion, including parent transforms and mirroring.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const ts=require('D:/CocosCreator/v3.8.8/resources/app.asar.unpacked/node_modules/typescript');
require.extensions['.ts']=(m,f)=>m._compile(ts.transpileModule(fs.readFileSync(f,'utf8'),{compilerOptions:{target:ts.ScriptTarget.ES2018,module:ts.ModuleKind.CommonJS}}).outputText,f);
const {CollectionModel}=require('../../assets/scripts/core/CollectionModel.ts');
function definitions(prefab,items){
 const root=prefab[prefab[0].data.__id__],size=root._components.map(r=>prefab[r.__id__]).find(c=>c.__type__==='cc.UITransform')._contentSize;
 const bindings=new Map();let order=0;
 function walk(n,chain=[]){
  const cs=n._components.map(r=>prefab[r.__id__]),b=cs.find(c=>c.role==='item');
  if(b){assert(!bindings.has(b.id),'Duplicate item ID: '+b.id);bindings.set(b.id,{n,cs,b,chain:[n,...chain],order:order++});}
  for(const child of n._children)walk(prefab[child.__id__],n===root?[]:[n,...chain]);
 }walk(root);
 assert.equal(bindings.size,items.length,'Scene/config item count differs');
 return items.map(item=>{
  const row=bindings.get(item.id);assert(row,'Missing binding: '+item.id);assert.equal(row.b.assetKey,item.assetKey);
  const t=row.cs.find(c=>c.__type__==='cc.UITransform');
  function point(u,v){
   let x=(u-t._anchorPoint.x)*t._contentSize.width,y=(1-v-t._anchorPoint.y)*t._contentSize.height;
   for(const n of row.chain){const q=n._lrot,a=2*Math.atan2(q.z,q.w),c=Math.cos(a),s=Math.sin(a),sx=x*n._lscale.x,sy=y*n._lscale.y;x=n._lpos.x+c*sx-s*sy;y=n._lpos.y+s*sx+c*sy;}
   return {x:x+size.width/2,y:size.height/2-y};
  }
  return {...item,...point(.5,.5),scale:1,angle:0,order:row.order,hitPolygons:item.shape.map(p=>Array.from({length:p.length/2},(_,j)=>point(p[j*2],p[j*2+1])))};
 });
}
function simulator(defs){
 const base=new CollectionModel(defs,[]);
 return orders=>{
  const model=new CollectionModel([],orders),steps=[];let peakTray=0;
  model.items=base.items.map(i=>({...i,removed:false,blockers:new Set(i.blockers),blocks:new Set(i.blocks)}));
  while(model.status==='playing'){const target=model.hint();if(!target)break;assert(model.collect(target.id).ok);steps.push(target.id);peakTray=Math.max(peakTray,model.tray.length);}
  return {status:model.status,remaining:model.remaining,steps,peakTray};
 };
}
function findOrders(prefab,items,orders,priority){
 const simulate=simulator(definitions(prefab,items));
 const staggered=orders=>orders.every((o,i)=>!orders.slice(Math.max(0,i-2),i).some(p=>p.kind===o.kind));
 if(staggered(orders)&&simulate(orders).status==='won')return {orders,...simulate(orders)};
 function* perm(a){if(!a.length){yield [];return;}for(let i=0;i<a.length;i++)for(const rest of perm(a.filter((_,j)=>j!==i)))yield [a[i],...rest];}
 function* priorities(){
  if(priority.length<=8){yield* perm(priority);return;}
  yield priority;
  let seed=0x4d595df4;
  for(let attempt=0;attempt<4000;attempt++){
   const a=[...priority];for(let i=a.length-1;i>0;i--){seed=(Math.imul(seed,1664525)+1013904223)>>>0;const j=seed%(i+1);[a[i],a[j]]=[a[j],a[i]];}yield a;
  }
 }
 for(const kinds of priorities()){
  const queues=Object.fromEntries(kinds.map(k=>[k,orders.filter(o=>o.kind===k)])),chosen=[];
  function arrange(){
   if(chosen.length===orders.length)return true;
   const candidates=kinds.filter(k=>queues[k].length&&!chosen.slice(-2).some(o=>o.kind===k)).sort((a,b)=>queues[b].length-queues[a].length||kinds.indexOf(a)-kinds.indexOf(b));
   for(const k of candidates){const o=queues[k].shift();chosen.push(o);if(arrange())return true;chosen.pop();queues[k].unshift(o);}return false;
  }
  if(arrange()){const result=simulate(chosen);if(result.status==='won')return {orders:chosen,...result};}
 }
 throw Error('No solvable staggered order schedule; review inventory/occlusion before publishing.');
}
module.exports={definitions,simulator,findOrders};
if(require.main===module){
 const input=JSON.parse(fs.readFileSync(0,'utf8')),result=findOrders(input.prefab,input.items,input.orders,input.priority);
 if(input.difficultyPolicy?.mode==='easy'){
  const {evaluator}=require('./collection-order-difficulty.cjs');
  const evaluate=evaluator(definitions(input.prefab,input.items)),metrics=evaluate.assess(result.orders,input.difficultyPolicy.validationSeeds||64,input.difficultyPolicy.validationSeedStart||521001);
  const opening=input.difficultyPolicy.openingMinimumExposed||0;
  for(const order of result.orders.slice(0,2))assert(evaluate.base.available().filter(i=>i.kind===order.kind).length>=Math.min(opening,order.required),'Opening orders need visible targets; redesign orders for the edited layout.');
  assert(metrics.losses===0&&metrics.worstPeak<=input.difficultyPolicy.maxPeakTray,'Scene edits exceed the easy-order tray budget; run node tools/design-restaurant-orders.cjs --apply before syncing.');
  result.difficulty=metrics;
 }
 process.stdout.write(JSON.stringify(result));
}
