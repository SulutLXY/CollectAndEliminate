// Build and score schedules against the production model; authoring transforms never change.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {definitions}=require('./lib/collection-prefab-layout.cjs'),{evaluator}=require('./lib/collection-order-difficulty.cjs');
const {CollectionModel}=require('../assets/scripts/core/CollectionModel.ts');
const root=path.resolve(__dirname,'..'),plan=JSON.parse(fs.readFileSync(path.join(root,'.tmp/livestream-gameplay-plan.json'),'utf8'));
const evaluate=evaluator(definitions(plan.prefab,plan.items)),stock=plan.stock,kinds=Object.keys(stock),prefix='livestream';
const limits=k=>plan.orderBatchSizeOverrides[k]||plan.orderBatchSize;
let seed=0x647218ab;const random=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;};
function model(){const m=new CollectionModel([],[]);m.items=evaluate.base.items.map(i=>({...i,removed:false,blockers:new Set(i.blockers),blocks:new Set(i.blocks)}));return m;}
const initialAvailable={};for(const i of evaluate.base.available())initialAvailable[i.kind]=(initialAvailable[i.kind]||0)+1;
console.log('visible starting targets',JSON.stringify(initialAvailable));
function stagger(seq){return seq.every((k,i)=>!seq.slice(Math.max(0,i-2),i).includes(k));}
function orders(parts,sequence){const count={};return sequence.map(kind=>{const n=count[kind]||0;count[kind]=n+1;return {id:`${prefix}-${kind}-${n+1}`,kind,required:parts[kind][n]};});}
function construct(temperature){
 const m=model();m.totalOrders=1000000; // Offline scheduling sandbox; full replay validates the final list below.
 const left={...stock},sequence=[],parts=Object.fromEntries(kinds.map(k=>[k,[]]));let guard=0;
 while(++guard<500){
  let filled=0;
  while(m.slots.slice(0,2).some(s=>!s)&&Object.values(left).some(n=>n>0)&&filled++<80){
   const active=new Set(m.slots.filter(Boolean).map(s=>s.kind)),available=m.available(),choices=[];
   for(const kind of kinds){
    if(!left[kind]||active.has(kind)||sequence.slice(-2).includes(kind))continue;
    const {min,max}=limits(kind),visible=available.filter(i=>i.kind===kind),buffered=m.tray.filter(id=>m.get(id).kind===kind).length;
    for(let q=min;q<=Math.min(max,left[kind]);q++){
     const rest=left[kind]-q;if(rest&&rest<min)continue;
     const accessible=visible.length+buffered,missing=Math.max(0,q-accessible),unlock=visible.reduce((n,i)=>n+i.blocks.size,0);
     const score=(missing===0?22:0)+Math.min(accessible,q)*3-missing*6+unlock*.35+(left[kind]>max?5:0)-rest*.1+q*.1;
     choices.push({kind,q,score:score+(-Math.log(Math.max(random(),1e-9)))*temperature});
    }
   }
   if(!choices.length)break;
   choices.sort((a,b)=>b.score-a.score);const {kind,q}=choices[0];left[kind]-=q;parts[kind].push(q);sequence.push(kind);m.pending.push({id:`${prefix}-${kind}-${parts[kind].length}`,kind,required:q});m.settle([]);
  }
  if(m.items.every(i=>i.removed)&&!m.tray.length)return {parts,sequence};
  const next=m.hint();if(!next||m.status==='lost')return null;
  if(!m.slots.slice(0,2).some(Boolean))return null;
  if(!m.collect(next.id).ok)return null;
 }
 return null;
}
function partition(count,min,max){const all=[];function visit(n,p){if(!n){all.push(p);return;}for(let q=min;q<=Math.min(max,n);q++)if(n-q===0||n-q>=min)visit(n-q,[...p,q]);}visit(count,[]);return all.filter(a=>a.length<=Math.ceil(count/max)+1);}
const variants=Object.fromEntries(kinds.map(k=>[k,partition(stock[k],limits(k).min,limits(k).max)]));
const pool=[],seen=new Set();let best;
function consider(parts,sequence){
 if(!stagger(sequence))return;
 for(const k of kinds)if(parts[k]?.reduce((a,b)=>a+b,0)!==stock[k]||sequence.filter(v=>v===k).length!==parts[k].length||parts[k].some(n=>n<limits(k).min||n>limits(k).max))return;
 const list=orders(parts,sequence);if(list.slice(0,2).some(o=>(initialAvailable[o.kind]||0)<Math.min(3,o.required)))return;
 const key=JSON.stringify(list);if(seen.has(key))return;seen.add(key);
 const metrics=evaluate.assess(list,8,7111),candidate={parts:structuredClone(parts),sequence:[...sequence],orders:list,metrics};
 if(!best||metrics.score<best.metrics.score){best=candidate;console.log(`candidate ${seen.size}: ${metrics.wins}/${metrics.runs} wins, peak ${metrics.worstPeak}, mean ${metrics.meanPeak.toFixed(2)}, parked ${metrics.meanParked.toFixed(2)}`);}
 pool.push(candidate);pool.sort((a,b)=>a.metrics.score-b.metrics.score);
 // Retain several opening pairs to avoid converging to one local schedule too early.
 const signatures=new Map();for(let i=0;i<pool.length;){const key=pool[i].sequence.slice(0,3).join('/'),n=signatures.get(key)||0;if(n>=6)pool.splice(i,1);else{signatures.set(key,n+1);i++;}}pool.splice(60);
}
const iterations=Number(process.env.LIVESTREAM_ORDER_CANDIDATES||24000);
for(let i=0;i<iterations;i++){
 if(!pool.length||random()<.3){const candidate=construct(i<100?i/8:1+random()*12);if(candidate)consider(candidate.parts,candidate.sequence);}
 else{
  const parent=pool[Math.floor(random()*pool.length)],parts=structuredClone(parent.parts),sequence=[...parent.sequence];
  if(random()<.82){const a=Math.floor(random()*sequence.length),b=Math.floor(random()*sequence.length);if(random()<.5)[sequence[a],sequence[b]]=[sequence[b],sequence[a]];else sequence.splice(b,0,sequence.splice(a,1)[0]);}
  else{const kind=kinds[Math.floor(random()*kinds.length)];parts[kind]=variants[kind][Math.floor(random()*variants[kind].length)];for(let j=sequence.length-1;j>=0;j--)if(sequence[j]===kind)sequence.splice(j,1);for(const q of parts[kind])sequence.splice(Math.floor(random()*(sequence.length+1)),0,kind);}
  consider(parts,sequence);
 }
 if(i%2000===1999)console.log(`searched ${i+1}, retained ${pool.length}, scored ${seen.size}`);
}
assert(pool.length,'No complete schedule found');
const finalists=pool.slice(0,30).map(c=>({...c,validation:evaluate.assess(c.orders,256,521001)})).sort((a,b)=>a.validation.score-b.validation.score);
let selected;
for(const candidate of finalists){
 if(candidate.validation.losses||candidate.validation.worstPeak>4)continue;
 const wide=evaluate.assess(candidate.orders,2048,9401001);if(!wide.losses&&wide.worstPeak<=4){selected={...candidate,validation:wide};break;}
}
fs.writeFileSync(path.join(root,'.tmp/livestream-search-candidates.json'),JSON.stringify(finalists.slice(0,8),null,2));
assert(selected,'No adequately easy schedule; do not apply the prepared assets.');
const hint=evaluate.run(selected.orders,'hint',1,true);assert(hint.status==='won'&&hint.peakTray<=3,'Hint route needs more storage headroom');
const result={sourceSHA256:plan.sourceSHA256,collectibles:plan.items.length,categories:plan.categories,stock,orders:selected.orders,quantities:selected.parts,initialAvailable,hint,validation:selected.validation,validationSummary:{runs:selected.validation.runs,wins:selected.validation.wins,worstPeak:selected.validation.worstPeak,meanPeak:selected.validation.meanPeak,worstRandomSeed:selected.validation.samples.find(s=>s.mode==='random'&&s.peakTray===selected.validation.worstPeak)?.seed},searchCandidates:seen.size,thirdSlotLocked:true};
fs.writeFileSync(path.join(root,'.tmp/livestream-easy-orders.json'),JSON.stringify(result,null,2)+'\n');
console.log('PASS selected',JSON.stringify({orders:result.orders.length,hintPeak:hint.peakTray,...result.validationSummary}));
module.exports={};
