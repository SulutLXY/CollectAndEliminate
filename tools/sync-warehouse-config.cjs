// Preserve the authored scene and artwork; reconcile gameplay data after scene edits.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const root=path.resolve(__dirname,'..');
const crypto=require('node:crypto');
const {bundleDir,propCatalog}=require('./lib/asset-locations.cjs');
const {findOrders}=require('./lib/collection-prefab-layout.cjs');
const read=p=>JSON.parse(fs.readFileSync(path.join(root,p),'utf8'));
const write=(p,data)=>fs.writeFileSync(path.join(root,p),JSON.stringify(data,null,2)+'\n');
const policyPath='configs/levels/warehouse-collection.json',policy=read(policyPath);
const sceneSource=fs.readFileSync(path.join(root,policy.layoutAuthority),'utf8');
const prefab=JSON.parse(sceneSource),nodes=[],ids=new Set();
const sourceHash=crypto.createHash('sha256').update(sceneSource).digest('hex');let sceneHash=sourceHash;
const sceneRoot=prefab[prefab[0].data.__id__],sceneSize=sceneRoot._components.map(c=>prefab[c.__id__]).find(c=>c.__type__==='cc.UITransform')._contentSize;
const designSize=[sceneSize.width,sceneSize.height];
function files(dir){return fs.readdirSync(dir,{withFileTypes:true}).flatMap(e=>e.isDirectory()?files(path.join(dir,e.name)):[path.join(dir,e.name)]);}
const bundle='assets/bundles/LevelPart/level-warehouse';
const textureByFrame=new Map(files(path.join(root,bundle,'textures')).filter(p=>/\.(png|jpe?g)$/.test(p)).map(p=>{
 const meta=JSON.parse(fs.readFileSync(p+'.meta','utf8'));
 return [meta.uuid+'@f9941',path.relative(path.join(root,bundle),p).split(path.sep).join('/')];
}));
const folderKinds=new Map(),actualKeys=new Map(),bindingChanges=[];
const physicalAssets=propCatalog();
for(const a of physicalAssets.filter(a=>!a.retired))textureByFrame.set(a.spriteFrame,path.relative(path.join(root,bundle),path.join(root,a.file)).split(path.sep).join('/'));
for(const obj of prefab){if(!obj||obj.__type__!=='cc.Node')continue;
 const components=(obj._components||[]).map(c=>prefab[c.__id__]);
 const binding=components.find(c=>c.role==='item'),sprite=components.find(c=>c.__type__==='cc.Sprite');
 if(!binding)continue;
 const location=textureByFrame.get(sprite?._spriteFrame?.__uuid__);
 assert(location,'Missing PNG for scene item: '+binding.id);
 const catalog=physicalAssets.find(a=>a.spriteFrame===sprite._spriteFrame.__uuid__&&!a.retired);
 const match=location.match(/^textures\/(?:shared\/)?props\/([^/]+)\/[^/]+\.png$/);
 const kind=policy.classificationAuthority==='prop-catalog'?catalog?.collectionKinds[0]:match?.[1];
 assert(kind&&policy.categories.some(c=>c.kind===kind),'Unknown gameplay classification: '+location);
 folderKinds.set(binding.id,kind);
 actualKeys.set(binding.id,catalog?.assetKey||location.replace(/^textures\//,'').replace(/\.png$/,''));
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
const knownByAsset=new Map(config.items.map(i=>[i.assetKey,i]));
const items=nodes.map(binding=>{
 const item=known.get(binding.id);
 assert(item,'New scene item needs category and alpha contour authoring: '+binding.id);
 const assetKey=actualKeys.get(binding.id),art=knownByAsset.get(assetKey);
 assert(art,'Unknown selected artwork needs an alpha contour: '+assetKey);
 if(binding.assetKey!==assetKey){bindingChanges.push({id:binding.id,old:binding.assetKey,assetKey});binding.assetKey=assetKey;}
 return {...item,assetKey,shape:art.shape,kind:folderKinds.get(binding.id)};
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
const priority=[...new Set([...policy.orderPriority,...Object.keys(stock)])].filter(k=>stock[k]);
const solution=findOrders(prefab,items,orders,priority);
orders.splice(0,orders.length,...solution.orders);sequence.splice(0,sequence.length,...orders.map(o=>o.kind));
const removed=config.items.filter(i=>!ids.has(i.id)).map(i=>({id:i.id,name:i.name,kind:i.kind}));
const priorReportPath=path.join(root,'docs/generated/warehouse-gameplay-sync.json');
if(!removed.length&&fs.existsSync(priorReportPath)){const prior=JSON.parse(fs.readFileSync(priorReportPath,'utf8'));if(prior.authorityPrefabSHA256===sourceHash)removed.push(...prior.removedFromGameplay);}
config.items=items;config.orders=orders;
policy.classificationAuthority=physicalAssets.length?'prop-catalog':'texture-folder';
for(const category of policy.categories){
 category.styles=[...new Set(items.filter(i=>i.kind===category.kind).map(i=>i.assetKey.split('/').pop()))];
}
config.story.kindNames=Object.fromEntries(policy.categories.filter(c=>stock[c.kind]).map(c=>[c.kind,c.name]));
config.story.remark='按工单找同类旧物，每单3—7件；暂时用不上的放入暂存栏。';
if(config.story.intro[1])config.story.intro[1].text='拖动画面看看四周，按眼前的工单收集。暂时用不上的会进暂存栏，可别塞满了。';
policy.orderQuantities=quantities;policy.orderSequence=sequence;
policy.sceneSize=designSize;policy.layoutRevision='saved-prefab';
policy.sourcePSDIsHistorical=true;
assert.equal(fs.readFileSync(path.join(root,policy.layoutAuthority),'utf8'),sceneSource,'Scene changed while syncing; retry after saving.');
const backup=path.join(root,'.tmp/warehouse-prefab-sync',sourceHash.slice(0,12));fs.mkdirSync(backup,{recursive:true});
for(const [source,target] of [[path.join(root,policy.layoutAuthority),path.join(backup,'Level001.prefab')],[path.join(root,configPath),path.join(backup,'chapter-01.json')]])if(!fs.existsSync(target))fs.copyFileSync(source,target);
write(configPath,config);write(policyPath,policy);
if(bindingChanges.length){fs.writeFileSync(path.join(root,policy.layoutAuthority),JSON.stringify(prefab,null,2)+'\n');sceneHash=crypto.createHash('sha256').update(fs.readFileSync(path.join(root,policy.layoutAuthority))).digest('hex');}
const registry=read('configs/levels/registry.json'),entry=registry.levels.find(l=>l.id===config.id);
entry.designSize=designSize;write('configs/levels/registry.json',registry);
fs.writeFileSync(path.join(bundleDir(entry.config.bundle),entry.config.path+'.json'),JSON.stringify(config,null,2)+'\n');
const runtimeRegistry=read('assets/bundles/LevelPart/level-config/configs/levels.json');runtimeRegistry.levels.find(l=>l.id===config.id).designSize=designSize;write('assets/bundles/LevelPart/level-config/configs/levels.json',runtimeRegistry);
write('assets/bundles/LevelPart/level-warehouse/configs/scene-items.json',{version:1,id:'warehouse-level-001',items,stock});
const assets=new Map(),layers=[];
for(const node of prefab.filter(o=>o.__type__==='cc.Node')){
 const cs=node._components.map(c=>prefab[c.__id__]),b=cs.find(c=>c.role),sprite=cs.find(c=>c.__type__==='cc.Sprite');if(!sprite)continue;
 assert(b,'Visible sprite needs explicit classification: '+node._name);
 const location=textureByFrame.get(sprite._spriteFrame.__uuid__);assert(location,'Missing local scene texture: '+b.id);
 const meta=read(bundle+'/'+location+'.meta'),data=meta.subMetas.f9941.userData,t=cs.find(c=>c.__type__==='cc.UITransform');
 if(!assets.has(b.assetKey))assets.set(b.assetKey,{assetKey:b.assetKey,path:location.replace(/\.(png|jpe?g)$/,''),file:path.relative(root,path.resolve(root,bundle,location)).split(path.sep).join('/'),spriteFrame:sprite._spriteFrame.__uuid__,textureSize:[data.rawWidth,data.rawHeight],instances:[]});
 assets.get(b.assetKey).instances.push(b.id);
 const item=items.find(i=>i.id===b.id);
 layers.push({id:b.id,name:node._name,assetKey:b.assetKey,role:b.role,kind:item?.kind||null,nodeIndex:prefab.indexOf(node),position:node._lpos,nodeScale:node._lscale,rotation:node._lrot,size:t._contentSize,parent:node._parent,shape:item?.shape});
}
const production='configs/campaigns/human-unclaimed-v2/levels/level-001',props=read(production+'/props.json'),priorInstances=new Map(props.instances.map(i=>[i.id,i]));
const ledger=read('configs/campaigns/human-unclaimed-v2/assets.json').entries;
props.instances=items.map(i=>{const prior=priorInstances.get(i.id);assert(prior,'Missing production instance: '+i.id);const asset=assets.get(i.assetKey),entry=ledger.find(e=>e.spriteFrame===asset.spriteFrame&&e.path===asset.file);assert(entry,'Missing ledger entry for selected sprite: '+i.id);return {...prior,id:i.id,assetKey:i.assetKey,assetId:entry.id,categoryKind:i.kind,role:'item',shape:i.shape};});
props.categories=props.categories.filter(c=>stock[c.kind]).map(c=>({...c,instanceCount:stock[c.kind],orderQuantity:stock[c.kind],assetIds:[...new Set(props.instances.filter(i=>i.categoryKind===c.kind).map(i=>i.assetId))],notes:'以最新Level001预设为准，保留位置、尺寸、旋转、镜像和层级。'}));
write(production+'/props.json',props);
const level=read(production+'/level.json');level.orderWaves=[{id:'staggered-schedule',orders}];level.completion.collectibleCount=items.length;level.completion.requiredCategories=props.categories.map(c=>c.id);write(production+'/level.json',level);
const scene=read(production+'/scene.json');scene.designSize=designSize;scene.designSizeStatus='saved-prefab';scene.layoutAuthority=policy.layoutAuthority;write(production+'/scene.json',scene);
const importReport=read('docs/generated/warehouse-import.json');Object.assign(importReport,{resourceAuthority:'saved-prefab',sourcePSDIsHistorical:true,designSize,scenePrefab:policy.layoutAuthority,authorityPrefabSHA256:sceneHash,assets:[...assets.values()],layers,sharedStyles:assets.size,instances:layers.length,collectibleInstances:items.length,stock,orders});write('docs/generated/warehouse-import.json',importReport);
const report={scene:policy.layoutAuthority,authorityPrefabSHA256:sceneHash,designSize,collectibleInstances:items.length,stock,orders,removedFromGameplay:removed,bindingChanges,artworkChanged:false,layoutPreserved:true,solution};
if(!bindingChanges.length&&fs.existsSync(priorReportPath)){const prior=JSON.parse(fs.readFileSync(priorReportPath,'utf8'));if(prior.authorityPrefabSHA256===sourceHash)report.bindingChanges=prior.bindingChanges||[];}
write('docs/generated/warehouse-gameplay-sync.json',report);
const csvCell=value=>'"'+String(value??'').replaceAll('"','""')+'"';
const csv=[['id','name','category','kind','assetKey','file','x','y','width','height','scaleX','scaleY']];
for(const item of items){const row=layers.find(r=>r.id===item.id);csv.push([item.id,item.name,config.story.kindNames[item.kind],item.kind,item.assetKey,assets.get(item.assetKey).file,row.position.x,row.position.y,row.size.width,row.size.height,row.nodeScale.x,row.nodeScale.y]);}
fs.writeFileSync(path.join(root,'docs/generated/warehouse-item-classification.csv'),'\ufeff'+csv.map(row=>row.map(csvCell).join(',')).join('\r\n')+'\r\n');
console.log(`PASS warehouse gameplay reconciled: ${items.length} scene items, ${orders.length} orders, ${removed.length} absent items removed from gameplay; scene and artwork preserved.`);
