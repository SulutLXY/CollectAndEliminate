// Reconcile current runtime metadata, then prune only unreferenced warehouse PNGs.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const crypto=require('node:crypto');
const root=path.resolve(__dirname,'..'),bundle='assets/bundles/LevelPart/level-warehouse',base=path.join(root,bundle);
if(require('../configs/levels/warehouse-collection.json').layoutRevision==='saved-prefab')throw Error('Current scene uses saved-prefab coordinates and JPEG. Use warehouse:sync; this historical PNG/1254x1254 cleanup cannot rewrite it.');
const read=p=>JSON.parse(fs.readFileSync(path.join(root,p),'utf8'));
const write=(p,data)=>fs.writeFileSync(path.join(root,p),JSON.stringify(data,null,2)+'\n');
function files(dir){return fs.readdirSync(dir,{withFileTypes:true}).flatMap(e=>e.isDirectory()?files(path.join(dir,e.name)):[path.join(dir,e.name)]);}
const rel=p=>path.relative(root,p).split(path.sep).join('/');
const report=read('docs/generated/warehouse-import.json'),prefab=read(report.scenePrefab);
const sceneHash=crypto.createHash('sha256').update(fs.readFileSync(path.join(root,report.scenePrefab))).digest('hex');
const cfg=read('configs/levels/chapters/chapter-01.json'),policy=read('configs/levels/warehouse-collection.json');
const pngs=files(path.join(base,'textures')).filter(p=>p.endsWith('.png'));
const byFrame=new Map(pngs.map(p=>[JSON.parse(fs.readFileSync(p+'.meta','utf8')).uuid+'@f9941',p]));
const rows=[],keys=new Set(),byKey=new Map(report.assets.map(a=>[a.assetKey,a])),kindById=new Map(cfg.items.map(i=>[i.id,i.kind]));
function walk(n,active=true){active=active&&n._active!==false;const cs=n._components.map(c=>prefab[c.__id__]);
 const b=cs.find(c=>c.assetKey&&c.role),sprite=cs.find(c=>c.__type__==='cc.Sprite');
 if(active&&b&&sprite){
  const png=byFrame.get(sprite._spriteFrame.__uuid__);assert(png,'Missing sprite '+b.id);
  const a=byKey.get(b.assetKey);assert(a,'Missing source metadata '+b.assetKey);
  const size=cs.find(c=>c.__type__==='cc.UITransform')._contentSize;
  a.path=path.relative(base,png).split(path.sep).join('/').slice(0,-4);a.instances=[];
  const prior=report.layers.find(r=>r.id===b.id)||{};
  rows.push({...prior,id:b.id,name:n._name,assetKey:b.assetKey,role:b.role,kind:kindById.get(b.id)||null,
   box:[n._lpos.x+627-size.width/2,627-n._lpos.y-size.height/2,size.width,size.height],
   rotationDegrees:n._euler.z,nodeScale:['x','y','z'].map(k=>n._lscale[k]),shape:cfg.items.find(i=>i.id===b.id)?.shape||prior.shape});keys.add(b.assetKey);
 }
 for(const c of n._children)walk(prefab[c.__id__],active);
}walk(prefab[prefab[0].data.__id__]);
assert.deepEqual(rows.filter(r=>r.role==='item').map(r=>r.id).sort(),cfg.items.map(i=>i.id).sort(),'Scene changed since gameplay sync; save the scene and run warehouse:sync again.');
const assets=[...keys].map(k=>byKey.get(k));for(const row of rows)byKey.get(row.assetKey).instances.push(row.id);
const production='configs/campaigns/human-unclaimed-v2',folder=production+'/levels/level-001';
const ledger=read(production+'/assets.json'),assetId=new Map();
for(const a of assets){const entry=ledger.entries.find(e=>e.kind==='warehouse-texture'&&(e.name===a.assetKey||e.spriteFrame===a.spriteFrame));
 assert(entry,'Missing ledger entry '+a.assetKey);entry.path=bundle+'/'+a.path+'.png';assetId.set(a.assetKey,entry.id);}
const props=read(folder+'/props.json'),oldCategories=new Map(props.categories.map(c=>[c.kind,c]));
props.categories=policy.categories.filter(c=>cfg.items.some(i=>i.kind===c.kind)).map(c=>{
 const members=cfg.items.filter(i=>i.kind===c.kind),old=oldCategories.get(c.kind);assert(old,'Missing category '+c.kind);
 return {...old,assetIds:[...new Set(members.map(i=>assetId.get(i.assetKey)))],instanceCount:members.length,orderQuantity:members.length,notes:'按当前textures/shared/props目录分类，同款PNG共享。'};
});
props.instances=rows.map(r=>({id:r.id,assetKey:r.assetKey,assetId:assetId.get(r.assetKey),categoryKind:r.kind,role:r.role,shape:r.shape}));
props.notes='分类以当前资源文件夹为准；只登记当前场景实例。';
const level=read(folder+'/level.json');level.orderWaves=[{id:'staggered-schedule',orders:cfg.orders}];level.completion.collectibleCount=cfg.items.length;level.completion.requiredCategories=props.categories.map(c=>c.id);
// All live prefabs/scenes/configs are scanned, including references in other levels.
const runtime=files(path.join(root,'assets')).filter(p=>/\.(prefab|scene|json|ts)$/.test(p)).map(p=>({path:rel(p),text:fs.readFileSync(p,'utf8')}));
const otherConfigs=files(path.join(root,'configs')).filter(p=>p.endsWith('.json')&&!rel(p).startsWith('configs/art/')&&!rel(p).startsWith(folder+'/')&&rel(p)!==production+'/assets.json'&&!rel(p).startsWith('configs/legacy-')).map(p=>({path:rel(p),text:fs.readFileSync(p,'utf8')}));
const livePaths=new Set(assets.map(a=>a.path+'.png')),removed=[],retained=[];
for(const png of pngs){const local=path.relative(base,png).split(path.sep).join('/');if(livePaths.has(local))continue;
 assert(path.resolve(png).startsWith(path.resolve(base,'textures/shared')+path.sep),'Cleanup outside shared textures');
 const uuid=JSON.parse(fs.readFileSync(png+'.meta','utf8')).uuid;
 const source=report.assets.find(a=>a.spriteFrame===uuid+'@f9941'),entry=ledger.entries.find(e=>e.spriteFrame===uuid+'@f9941');
 const references=[...runtime,...otherConfigs].filter(r=>r.text.includes(uuid)||r.text.includes(rel(png))||r.text.includes(local.slice(0,-4))||(entry&&r.text.includes(entry.id)));
 const aliases=entry?ledger.entries.filter(e=>e.reuseOf===entry.id):[];
 if(references.length||aliases.length){retained.push({path:local,references:references.map(r=>r.path),aliases:aliases.map(e=>e.id)});continue;}
 removed.push({path:local,uuid,assetKey:source?.assetKey||null,bytes:fs.statSync(png).size});
}
const cleanup={scope:bundle,classificationAuthority:'texture-folder',sceneHash,retained,removed,remainingPNG:pngs.length-removed.length,stock:Object.fromEntries(props.categories.map(c=>[c.kind,c.instanceCount])),sceneInstances:rows.length};
if(!process.argv.includes('--apply')){console.log(JSON.stringify({...cleanup,note:'Preview: PNG files have not been deleted.'},null,2));process.exit(0);}
assert.equal(crypto.createHash('sha256').update(fs.readFileSync(path.join(root,report.scenePrefab))).digest('hex'),sceneHash,'Scene changed during cleanup planning; retry after saving.');
write(folder+'/props.json',props);write(folder+'/level.json',level);
for(const r of removed){const png=path.resolve(base,r.path);assert(png.startsWith(path.resolve(base,'textures/shared')+path.sep));fs.unlinkSync(png);fs.unlinkSync(png+'.meta');}
const removedUUID=new Set(removed.map(r=>r.uuid));ledger.entries=ledger.entries.filter(e=>!removedUUID.has(e.spriteFrame?.split('@')[0]));write(production+'/assets.json',ledger);
const catalog=read('configs/art/warehouse-shared-assets.json');catalog.assets=catalog.assets.map(a=>{
 const current=byKey.get(a.assetKey);return keys.has(a.assetKey)?{...a,path:current.path}:a;
});write('configs/art/warehouse-shared-assets.json',catalog);
Object.assign(report,{assets,layers:rows,sharedStyles:assets.length,instances:rows.length,collectibleInstances:cfg.items.length,
 stock:cleanup.stock,orders:cfg.orders,orderWaves:level.orderWaves,classificationAuthority:'texture-folder',
 textureBytes:assets.reduce((n,a)=>n+fs.statSync(path.join(base,a.path+'.png')).size,0)});
write('docs/generated/warehouse-import.json',report);
const priorCleanup=read('docs/generated/warehouse-resource-cleanup.json');
const priorRemoved=(priorCleanup.removed||[]).filter(r=>typeof r==='object');
cleanup.removedThisRun=removed;cleanup.removed=[...new Map([...priorRemoved,...removed].map(r=>[r.uuid,r])).values()];
write('docs/generated/warehouse-resource-cleanup.json',cleanup);
assert.equal(crypto.createHash('sha256').update(fs.readFileSync(path.join(root,report.scenePrefab))).digest('hex'),sceneHash);
console.log(JSON.stringify({removed:removed.length,retained:retained.length,remainingPNG:cleanup.remainingPNG,styles:assets.length,stock:cleanup.stock,sceneUnchanged:true}));
