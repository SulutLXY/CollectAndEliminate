const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {root,bundleDir,files,uiCatalog,resolveUiAsset}=require('./lib/asset-locations.cjs');
const base=bundleDir('MainUI'),dir=path.join(base,'UI/textures'),assets=uiCatalog(),paths=new Set(),ids=new Set();
assert(assets.length,'Missing UI texture catalog');
for(const row of assets){
 const file=path.join(root,row.asset),relative=path.relative(dir,file),name=path.basename(file,path.extname(file));
 assert(!relative.startsWith('..')&&!path.isAbsolute(relative),'UI texture outside unified root');
 assert(new RegExp('^'+row.type+'_'+row.page+'_[a-z0-9]+(?:_[a-z0-9]+)*$').test(name),'Invalid English UI texture name: '+file);
 assert(!paths.has(row.asset)&&!ids.has(row.uuid),'Duplicate catalog entry');paths.add(row.asset);ids.add(row.uuid);
 assert(fs.existsSync(file)&&fs.existsSync(file+'.meta'),'Missing UI texture or metadata: '+file);
 const meta=JSON.parse(fs.readFileSync(file+'.meta','utf8'));assert.equal(meta.uuid,row.uuid,'UI texture UUID changed');
 for(const sub of Object.values(meta.subMetas||{}))assert.equal(sub.displayName,name,'Stale non-English editor sprite name');
 assert.equal(row.path,path.relative(base,file).split(path.sep).join('/'));
}
assert.equal(files(dir).filter(p=>/\.(png|jpg)$/.test(p)).length,assets.length,'Unregistered UI texture');
for(const page of new Set(assets.map(r=>r.page))){
 const old=path.join(base,'ui-'+page,'textures');assert(!fs.existsSync(old)||!files(old).some(p=>p.endsWith('.png')),'Legacy UI texture tree restored');
 const configs=path.join(base,'ui-'+page,'configs');
 if(fs.existsSync(configs))for(const p of files(configs).filter(p=>p.endsWith('-layout.json'))){
  const layout=JSON.parse(fs.readFileSync(p,'utf8'));
  for(const layer of layout.layers||[])if(layer.path){assert(layer.path.startsWith('UI/textures/'),'Layout uses legacy texture path');assert(fs.existsSync(resolveUiAsset(path.join(base,layer.path+'.png'))),'Broken layout texture path');}
 }
}
console.log('PASS unified UI textures: '+assets.length+' English filenames, stable UUIDs, editor names and layout paths.');
