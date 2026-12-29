// Use the production model for difficulty checks; only the player's picking policy varies.
require('./collection-prefab-layout.cjs');
const {CollectionModel}=require('../../assets/scripts/core/CollectionModel.ts');
function evaluator(definitions){
 const base=new CollectionModel(definitions,[]);
 const ancestors=new Map();
 function above(item,seen=new Set()){
  for(const id of item.blockers){if(seen.has(id))continue;seen.add(id);above(base.get(id),seen);}return seen;
 }
 for(const item of base.items)ancestors.set(item.id,above(item));
 function run(orders,mode='hint',seed=1,trace=false){
  const model=new CollectionModel([],orders);model.items=base.items.map(i=>({...i,removed:false,blockers:new Set(i.blockers),blocks:new Set(i.blocks)}));
  let peakTray=0,pressure=0,parked=0,forced=0;const steps=[];
  const random=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;};
  while(model.status==='playing'){
   const available=model.available(),active=new Set(model.slots.filter(Boolean).map(s=>s.kind));
   let candidates=available.filter(i=>active.has(i.kind)),target;
   if(mode==='hint')target=model.hint();
   else if(candidates.length){
    if(mode==='random')target=candidates[Math.floor(random()*candidates.length)];
    else target=candidates.sort((a,b)=>mode==='left'?a.x-b.x:mode==='right'?b.x-a.x:a.y-b.y)[0];
   }else{
    forced++;
    const useful=new Set();for(const item of model.items)if(!item.removed&&active.has(item.kind))for(const id of ancestors.get(item.id))useful.add(id);
    candidates=available.filter(i=>useful.has(i.id));
    if(candidates.length)target=mode==='random'?candidates[Math.floor(random()*candidates.length)]:candidates.sort((a,b)=>b.blocks.size-a.blocks.size||a.order-b.order)[0];
    else target=model.hint();
   }
   if(!target)break;
   const result=model.collect(target.id);if(!result.ok)throw Error('Invalid simulated pick');
   if(result.destination==='tray')parked++;peakTray=Math.max(peakTray,model.tray.length);pressure+=model.tray.length;
   if(trace)steps.push({id:target.id,kind:target.kind,destination:result.destination,tray:model.tray.length,orders:model.slots.filter(Boolean).map(s=>({kind:s.kind,collected:s.collected,required:s.required}))});
  }
  return {status:model.status,remaining:model.remaining,pickups:model.steps,peakTray,pressure,parked,forced,steps};
 }
 function assess(orders,seeds=16,start=1000){
  const samples=['hint','left','right','top'].map(mode=>({mode,...run(orders,mode)}));
  for(let i=0;i<seeds;i++)samples.push({mode:'random',seed:start+i*7919,...run(orders,'random',start+i*7919)});
  const losses=samples.filter(r=>r.status!=='won').length,worstPeak=Math.max(...samples.map(r=>r.peakTray)),meanPeak=samples.reduce((n,r)=>n+r.peakTray,0)/samples.length;
  const meanParked=samples.reduce((n,r)=>n+r.parked,0)/samples.length,meanPressure=samples.reduce((n,r)=>n+r.pressure,0)/samples.length;
  return {runs:samples.length,wins:samples.length-losses,losses,worstPeak,meanPeak,meanParked,meanPressure,score:losses*1e6+worstPeak*1e4+meanPeak*100+meanParked*10+meanPressure/10,samples};
 }
 return {run,assess,base};
}
module.exports={evaluator};
