// Search order schedules, preserving authored placement and the user's category boundaries.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const {definitions}=require('./lib/collection-prefab-layout.cjs'),{evaluator}=require('./lib/collection-order-difficulty.cjs');
const root=path.resolve(__dirname,'..'),read=p=>JSON.parse(fs.readFileSync(path.join(root,p),'utf8')),write=(p,v)=>fs.writeFileSync(path.join(root,p),JSON.stringify(v,null,2)+'\n');
const scenePath='assets/bundles/LevelPart/level-restaurant/prefabs/chapters/Level002.prefab',source=fs.readFileSync(path.join(root,scenePath),'utf8'),prefab=JSON.parse(source),cfg=read('configs/levels/chapters/chapter-02.json'),policy=read('configs/levels/restaurant-collection.json');
const live=new Set(prefab.filter(o=>o.role==='item').map(o=>o.id)),items=cfg.items.filter(i=>live.has(i.id));assert.equal(items.length,live.size,'New objects need classification first');
const stock={};for(const item of items)stock[item.kind]=(stock[item.kind]||0)+1;
const evaluate=evaluator(definitions(prefab,items)),kinds=Object.keys(stock);
const initiallyAvailable={};for(const item of evaluate.base.available())initiallyAvailable[item.kind]=(initiallyAvailable[item.kind]||0)+1;
let seed=0x21ac587d;const random=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;};
const shuffle=a=>{a=[...a];for(let i=a.length-1;i>0;i--){const j=Math.floor(random()*(i+1));[a[i],a[j]]=[a[j],a[i]];}return a;};
function partitions(count,min,max){
 const all=[];
 function visit(todo,prefix){if(!todo){all.push(prefix);return;}for(let n=min;n<=Math.min(max,todo);n++)if(!todo||todo-n===0||todo-n>=min)visit(todo-n,[...prefix,n]);}
 visit(count,[]);return all.filter(a=>a.length<=Math.ceil(count/max)+1);
}
const variants=Object.fromEntries(kinds.map(k=>{const limits=policy.orderBatchSizeOverrides?.[k]||policy.orderBatchSize;return [k,partitions(stock[k],limits.min,limits.max)];}));
function makeOrders(parts,sequence){const used={};return sequence.map(kind=>{const n=used[kind]||0;used[kind]=n+1;return {id:`restaurant-${kind}-${n+1}`,kind,required:parts[kind][n]};});}
function stagger(sequence){return sequence.every((k,i)=>!sequence.slice(Math.max(0,i-2),i).includes(k));}
const baselineParts=Object.fromEntries(kinds.map(k=>{const old=policy.orderQuantities[k]||[],limits=policy.orderBatchSizeOverrides?.[k]||policy.orderBatchSize,batches=Math.max(Math.ceil(stock[k]/limits.max),Math.min(old.length,Math.floor(stock[k]/limits.min))),balanced=Array.from({length:batches},(_,i)=>Math.floor(stock[k]/batches)+(i<stock[k]%batches?1:0));return [k,old.reduce((a,b)=>a+b,0)===stock[k]?old:balanced];}));
const used={},baselineSequence=[];for(const o of cfg.orders){if((used[o.kind]||0)<(baselineParts[o.kind]?.length||0)){baselineSequence.push(o.kind);used[o.kind]=(used[o.kind]||0)+1;}}
for(const k of kinds)while((used[k]||0)<baselineParts[k].length){baselineSequence.push(k);used[k]=(used[k]||0)+1;}
const baselineOrders=makeOrders(baselineParts,baselineSequence),baseline=evaluate.assess(baselineOrders,128,91001);
let pool=[],best=null;const seen=new Set();
function consider(parts,sequence){
 for(const kind of kinds){const limits=policy.orderBatchSizeOverrides?.[kind]||policy.orderBatchSize;if(!parts[kind]?.length||parts[kind].some(n=>!Number.isInteger(n)||n<limits.min||n>limits.max)||parts[kind].reduce((a,b)=>a+b,0)!==stock[kind]||sequence.filter(k=>k===kind).length!==parts[kind].length)return;}
 if(!stagger(sequence))return;
 const orders=makeOrders(parts,sequence),key=JSON.stringify(orders);if(seen.has(key))return;seen.add(key);
 if(orders.slice(0,2).some(o=>(initiallyAvailable[o.kind]||0)<Math.min(3,o.required)))return;
 const metrics=evaluate.assess(orders,16,125);
 const candidate={parts:structuredClone(parts),sequence:[...sequence],orders,metrics};
 if(!best||metrics.score<best.metrics.score){best=candidate;console.log(`candidate ${seen.size}: wins ${metrics.wins}/${metrics.runs}, peak ${metrics.worstPeak}, mean ${metrics.meanPeak.toFixed(2)}, parked ${metrics.meanParked.toFixed(2)}`);}
 pool.push(candidate);pool.sort((a,b)=>a.metrics.score-b.metrics.score);pool=pool.slice(0,40);
}
consider(baselineParts,baselineSequence);
const suppliedIndex=process.argv.indexOf('--candidate-file');
if(suppliedIndex!==-1){
 const supplied=JSON.parse(fs.readFileSync(path.resolve(process.argv[suppliedIndex+1]),'utf8'));
 for(const candidate of Array.isArray(supplied)?supplied:[supplied])consider(candidate.parts,candidate.orders.map(o=>o.kind));
}
const priorPlanPath=path.join(root,'docs/generated/restaurant-order-design.json');
if(suppliedIndex===-1&&fs.existsSync(priorPlanPath)){
 const prior=JSON.parse(fs.readFileSync(priorPlanPath,'utf8'));
 if(prior.authorityPrefabSHA256===crypto.createHash('sha256').update(source).digest('hex')){
  const old=prior.selected.orders.map(o=>o.kind);
  for(let i=0;i<old.length;i++)for(let j=0;j<old.length;j++){const sequence=[...old];[sequence[0],sequence[i]]=[sequence[i],sequence[0]];[sequence[1],sequence[j]]=[sequence[j],sequence[1]];consider(prior.selected.quantities,sequence);}
 }
}
const maxCandidates=Number(process.env.RESTAURANT_ORDER_CANDIDATES||40000);
for(let attempt=0;attempt<(suppliedIndex===-1?maxCandidates:0);attempt++){
 let parts,sequence;
 if(pool.length&&random()<.8){
  const parent=pool[Math.floor(random()*pool.length)];parts=structuredClone(parent.parts);sequence=[...parent.sequence];
  if(random()<.8){const a=Math.floor(random()*sequence.length),b=Math.floor(random()*sequence.length);if(random()<.5)[sequence[a],sequence[b]]=[sequence[b],sequence[a]];else sequence.splice(b,0,sequence.splice(a,1)[0]);}
  else{const kind=kinds[Math.floor(random()*kinds.length)];parts[kind]=variants[kind][Math.floor(random()*variants[kind].length)];sequence=sequence.filter(k=>k!==kind);for(let i=0;i<parts[kind].length;i++)sequence.splice(Math.floor(random()*(sequence.length+1)),0,kind);}
 }else{
  parts=Object.fromEntries(kinds.map(k=>[k,variants[k][Math.floor(random()*variants[k].length)]]));
  const warm=random()<.7&&stock.dish>=8&&stock.cloth>=3&&stock.cloth<=7&&stock.cleaning>=3&&stock.cleaning<=7;
  if(warm){parts.dish=[5,stock.dish-5];parts.cloth=[stock.cloth];parts.cleaning=[stock.cleaning];}
  const left=Object.fromEntries(kinds.map(k=>[k,parts[k].length]));sequence=warm?['dish','cloth','cleaning']:[];
  for(const k of sequence)left[k]--;
  while(Object.values(left).some(n=>n>0)){const choices=shuffle(kinds.filter(k=>left[k]&&!sequence.slice(-2).includes(k)));if(!choices.length)break;const k=choices[0];sequence.push(k);left[k]--;}
  if(Object.values(left).some(n=>n>0))continue;
 }
 consider(parts,sequence);
}
const finalists=pool.slice(0,24).map(candidate=>({...candidate,validation:evaluate.assess(candidate.orders,256,521001)})).sort((a,b)=>a.validation.score-b.validation.score);
const winner=finalists[0];
fs.writeFileSync(path.join(root,'.tmp/restaurant-order-search.json'),JSON.stringify(finalists.slice(0,5).map(c=>({parts:c.parts,orders:c.orders,metrics:c.validation})),null,2));
console.log('validation',winner&&JSON.stringify({peak:winner.validation.worstPeak,wins:winner.validation.wins,runs:winner.validation.runs,orders:winner.orders}));
assert(winner&&winner.validation.losses===0&&winner.validation.worstPeak<=3,'No sufficiently easy schedule found; do not publish the candidate.');
const broadValidation=evaluate.assess(winner.orders,2048,9401001),broadBaseline=evaluate.assess(baselineOrders,2048,9401001);
assert(broadValidation.losses===0&&broadValidation.worstPeak<=4,'Wide validation exceeds the easy-order safety margin.');
const result={authorityPrefab:scenePath,authorityPrefabSHA256:crypto.createHash('sha256').update(source).digest('hex'),collectibles:items.length,stock,candidates:seen.size,initiallyAvailable,baseline:{orders:baselineOrders,metrics:baseline},selected:{orders:winner.orders,quantities:winner.parts,metrics:winner.validation,hint:evaluate.run(winner.orders,'hint',1,true)},constraints:{maxPeakTray:3,lockedThirdSlot:true,openingMinimumExposed:3,ordinaryBatchSize:policy.orderBatchSize,overrides:policy.orderBatchSizeOverrides,minimumSameKindGap:3},strategy:'Current-order items first; hint, left/right/top, and seeded random choices; when stalled, remove a real ancestor blocker of a current-order item.'};
result.selected.broadMetrics=broadValidation;result.baseline.broadMetrics=broadBaseline;result.constraints.maxPeakTray=4;
assert.equal(fs.readFileSync(path.join(root,scenePath),'utf8'),source,'Scene changed during planning');
write('docs/generated/restaurant-order-design.json',result);
if(process.argv.includes('--apply')){
 cfg.items=items;cfg.orders=winner.orders;write('configs/levels/chapters/chapter-02.json',cfg);
 policy.orderQuantities=winner.parts;policy.orderSequence=winner.sequence;policy.orderDesign={mode:'easy',maxPeakTray:4,validationSeeds:2048,validationSeedStart:9401001,openingMinimumExposed:3};write('configs/levels/restaurant-collection.json',policy);
 const manifest=read(policy.classificationManifest);for(const c of manifest.categories)c.items=c.items.filter(id=>live.has(id));manifest.furniture=manifest.furniture.filter(f=>prefab.some(b=>b.id===f.id&&b.role==='furniture'));write(policy.classificationManifest,manifest);
}
console.log(`PASS selected ${winner.orders.length} orders: ${winner.validation.wins}/${winner.validation.runs} wins, worst tray ${winner.validation.worstPeak}/7, hint tray ${result.selected.hint.peakTray}/7; baseline ${baseline.wins}/${baseline.runs} wins, worst ${baseline.worstPeak}/7.`);
