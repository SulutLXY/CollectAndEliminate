// Trace serialized references from live routes, configured gameplay UI and authored animation clips.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const {root,files,bundleDir,relative,builtinAssets,resolveUiAsset}=require('./lib/asset-locations.cjs');
const builtin=builtinAssets();
const scopes=[bundleDir('MainUI'),bundleDir('ui-gameplay')],all=files(path.join(root,'assets')),byUuid=new Map();
for(const p of all.filter(p=>p.endsWith('.meta'))){const m=JSON.parse(fs.readFileSync(p));function add(v){if(v.uuid)byUuid.set(v.uuid,p.slice(0,-5));for(const s of Object.values(v.subMetas||{}))add(s);}add(m);}
const ui=p=>scopes.some(s=>p.startsWith(s+path.sep));
const registry=JSON.parse(fs.readFileSync(path.join(bundleDir('level-config'),'configs/levels.json'))),routes=fs.readFileSync(path.join(root,'assets/scripts/config/GameConfig.ts'),'utf8');
const roots=[path.join(bundleDir('MainUI'),'ui-common/prefabs/common/OverlayRoot.prefab')];
for(const m of routes.matchAll(/bundle: '([^']+)', prefab: '([^']+)'/g))roots.push(path.join(bundleDir(m[1]),m[2]+'.prefab'));
for(const p of Object.values(registry.uiProfiles))for(const r of [p.page,p.dialogue].filter(Boolean))roots.push(path.join(bundleDir(r.bundle),r.path+'.prefab'));
roots.push(...all.filter(p=>/\.(scene|prefab)$/.test(p)&&!ui(p)),...all.filter(p=>p.endsWith('.anim')&&ui(p)));
// Explicit dynamic loads outside the page graph must stay rooted too.
const scripts=all.filter(p=>p.endsWith('.ts')).map(p=>fs.readFileSync(p,'utf8')).join('\n');
for(const p of all.filter(p=>ui(p)&&p.endsWith('.png'))){const m=JSON.parse(fs.readFileSync(p+'.meta'));if(scripts.includes(m.uuid)||scripts.includes(relative(p)))roots.push(p);}
const live=new Set(),missing=[];
function visit(p){if(live.has(p))return;assert(fs.existsSync(p),'Missing live root '+relative(p));live.add(p);if(!/\.(prefab|scene|anim|json)$/.test(p))return;const text=fs.readFileSync(p,'utf8');for(const m of text.matchAll(/"__uuid__"\s*:\s*"([^"]+)"/g)){const target=byUuid.get(m[1]);if(target)visit(target);else if(!builtin.has(m[1]))missing.push({file:relative(p),uuid:m[1]});}}
roots.forEach(visit);assert.equal(missing.length,0,JSON.stringify(missing));
const candidates=all.filter(p=>ui(p)&&/\.(png|prefab)$/.test(p)&&!live.has(p));
const removed=candidates.map(p=>({path:relative(p),uuid:JSON.parse(fs.readFileSync(p+'.meta')).uuid,bytes:fs.statSync(p).size,sha256:crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex')}));
const report={applied:process.argv.includes('--apply'),roots:roots.map(relative),preservedAnimations:all.filter(p=>ui(p)&&p.endsWith('.anim')).map(relative),removed,removedBytes:removed.reduce((n,r)=>n+r.bytes,0),backup:'.tmp/unused-ui-backup'};
if(report.applied){
 for(const entry of removed){const p=path.resolve(root,entry.path);assert(ui(p)&&p.startsWith(root+path.sep));assert.equal(crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex'),entry.sha256,'Asset changed after planning');const backup=path.resolve(root,report.backup,entry.path);assert(backup.startsWith(path.resolve(root,report.backup)+path.sep));fs.mkdirSync(path.dirname(backup),{recursive:true});for(const suffix of ['', '.meta']){fs.copyFileSync(p+suffix,backup+suffix);fs.unlinkSync(p+suffix);}}
 for(const p of all.filter(p=>ui(p)&&p.endsWith('-layout.json'))){const data=JSON.parse(fs.readFileSync(p));data.layers=data.layers.filter(r=>!r.path||fs.existsSync(r.path.startsWith('UI/')?path.join(bundleDir('MainUI'),r.path+'.png'):resolveUiAsset(path.join(path.dirname(p),'..',r.path+'.png'))));fs.writeFileSync(p,JSON.stringify(data,null,2)+'\n');}
}
const out=path.join(root,'docs/generated/ui-resource-cleanup'+(report.applied?'':'-preview')+'.json');
if(report.applied&&fs.existsSync(out)){const previous=JSON.parse(fs.readFileSync(out));report.removedThisRun=removed;report.removed=[...new Map([...(previous.removed||[]),...removed].map(r=>[r.uuid,r])).values()];report.removedBytes=report.removed.reduce((n,r)=>n+r.bytes,0);}
fs.writeFileSync(out,JSON.stringify(report,null,2)+'\n');
console.log(JSON.stringify({applied:report.applied,unusedFiles:removed.length,bytes:report.removedBytes,animationsKept:report.preservedAnimations.length,report:relative(out)}));
