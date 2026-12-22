// Preserve the authored scene and artwork; reconcile gameplay data after scene edits.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const root=path.resolve(__dirname,'..');
const read=p=>JSON.parse(fs.readFileSync(path.join(root,p),'utf8'));
const write=(p,data)=>fs.writeFileSync(path.join(root,p),JSON.stringify(data,null,2)+'\n');
const policyPath='configs/levels/warehouse-collection.json',policy=read(policyPath);
const sceneSource=fs.readFileSync(path.join(root,policy.layoutAuthority),'utf8');
const prefab=JSON.parse(sceneSource),nodes=[],ids=new Set();
function files(dir){return fs.readdirSync(dir,{withFileTypes:true}).flatMap(e=>e.isDirectory()?files(path.join(dir,e.name)):[path.join(dir,e.name)]);}
const bundle='assets/bundles/LevelPart/level-warehouse';
const textureByFrame=new Map(files(path.join(root,bundle,'textures')).filter(p=>p.endsWith('.png')).map(p=>{
 const meta=JSON.parse(fs.readFileSync(p+'.meta','utf8'));
 return [meta.uuid+'@f9941',path.relative(path.join(root,bundle),p).split(path.sep).join('/')];
}));
const folderKinds=new Map();
for(const obj of prefab){if(!obj||obj.__type__!=='cc.Node')continue;
 const components=(obj._components||[]).map(c=>prefab[c.__id__]);
 const binding=components.find(c=>c.role==='item'),sprite=components.find(c=>c.__type__==='cc.Sprite');
 if(!binding)continue;
 const location=textureByFrame.get(sprite?._spriteFrame?.__uuid__);
 assert(location,'Missing PNG for scene item: '+binding.id);
 const match=location.match(/^textures\/shared\/props\/([^/]+)\/[^/]+\.png$/);
 assert(match&&policy.categories.some(c=>c.kind===match[1]),'Unknown prop folder: '+location);
 folderKinds.set(binding.id,match[1]);
}
function visit(node,active=true){
 active=active&&node._active!==false;
 const binding=(node._components||[]).map(c=>prefab[c.__id__]).find(c=>c.role==='item');
 if(active&&binding){assert(!ids.has(binding.id),'Duplicate scene item: '+binding.id);ids.add(binding.id);nodes.push(binding);}
 for(const child of node._children||[])visit(prefab[child.__id__],active);
}
visit(prefab[prefab[0].data.__id__]);
const configPath='configs/levels/chapters/chapter-01.json',config=read(configPath);
const known=new Map(config.items.map(i=>[i.id,i]));
const items=nodes.map(binding=>{
 const item=known.get(binding.id);
 assert(item,'New scene item needs category and alpha contour authoring: '+binding.id);
 assert.equal(item.assetKey,binding.assetKey,'Changed artwork needs contour reimport: '+binding.id);
 return {...item,kind:folderKinds.get(binding.id)};
});
const stock={};for(const item of items)stock[item.kind]=(stock[item.kind]||0)+1;
const quantities={},orders=[];
for(const [kind,count]of Object.entries(stock)){
 const old=policy.orderQuantities[kind]||[];
 if(old.reduce((a,b)=>a+b,0)===count){quantities[kind]=old;continue;}
 const {min,max}=policy.orderBatchSize;
 const batches=Math.max(Math.ceil(count/max),Math.min(old.length,Math.floor(count/min)));
 assert(batches>0&&count>=batches*min&&count<=batches*max,'Inventory cannot satisfy batch limits: '+kind);
 quantities[kind]=Array.from({length:batches},(_,i)=>Math.floor(count/batches)+(i<count%batches?1:0));
}
const occurrence={},sequence=[];
function schedule(kind){const index=occurrence[kind]||0;if(index>=(quantities[kind]?.length||0))return;
 occurrence[kind]=index+1;sequence.push(kind);orders.push({id:`warehouse-${kind}-${index+1}`,kind,required:quantities[kind][index]});}
for(const kind of policy.orderSequence||[])schedule(kind);
for(const kind of policy.orderPriority)while((occurrence[kind]||0)<(quantities[kind]?.length||0))schedule(kind);
// Removing a batch can collapse an authored gap. Preserve per-kind batch order
// while finding the closest valid staggered sequence for the remaining stock.
if(orders.some((o,i)=>orders.slice(Math.max(0,i-2),i).some(p=>p.kind===o.kind))){
 function stagger(todo,chosen){
  if(!todo.length)return chosen;
  const kinds=[...new Set(todo.map(o=>o.kind))];
  for(const kind of kinds){const count=todo.filter(o=>o.kind===kind).length,last=chosen.map(o=>o.kind).lastIndexOf(kind),gap=last<0?0:Math.max(0,3-(chosen.length-last));if(gap+3*(count-1)>=todo.length)return null;}
  const tried=new Set();
  for(let i=0;i<todo.length;i++){const order=todo[i];if(tried.has(order.kind)||chosen.slice(-2).some(o=>o.kind===order.kind))continue;tried.add(order.kind);const result=stagger(todo.filter((_,j)=>i!==j),[...chosen,order]);if(result)return result;}
  return null;
 }
 const staggered=stagger(orders,[]);assert(staggered,'Inventory cannot support staggered order batches');orders.splice(0,orders.length,...staggered);sequence.splice(0,sequence.length,...orders.map(o=>o.kind));
}
assert.equal(orders.reduce((n,o)=>n+o.required,0),items.length);
const removed=config.items.filter(i=>!ids.has(i.id)).map(i=>({id:i.id,name:i.name,kind:i.kind}));
config.items=items;config.orders=orders;
policy.classificationAuthority='texture-folder';
for(const category of policy.categories){
 category.styles=[...new Set(items.filter(i=>i.kind===category.kind).map(i=>i.assetKey.split('/').pop()))];
}
config.story.kindNames=Object.fromEntries(policy.categories.filter(c=>stock[c.kind]).map(c=>[c.kind,c.name]));
config.story.remark='按工单找同类旧物，每单3—7件；暂时用不上的放入暂存栏。';
if(config.story.intro[1])config.story.intro[1].text='拖动画面看看四周，按眼前的工单收集。暂时用不上的会进暂存栏，可别塞满了。';
policy.orderQuantities=quantities;policy.orderSequence=sequence;
assert.equal(fs.readFileSync(path.join(root,policy.layoutAuthority),'utf8'),sceneSource,'Scene changed while syncing; retry after saving.');
write(configPath,config);write(policyPath,policy);
const registry=read('configs/levels/registry.json'),entry=registry.levels.find(l=>l.id===config.id);
write(`assets/bundles/${entry.config.bundle}/${entry.config.path}.json`,config);
write('assets/bundles/LevelPart/level-warehouse/configs/scene-items.json',{version:1,id:'warehouse-level-001',items,stock});
const report={scene:policy.layoutAuthority,collectibleInstances:items.length,stock,orders,removedFromGameplay:removed,artworkChanged:false};
write('docs/generated/warehouse-gameplay-sync.json',report);
console.log(`PASS warehouse gameplay reconciled: ${items.length} scene items, ${orders.length} orders, ${removed.length} absent items removed from gameplay; scene and artwork preserved.`);
