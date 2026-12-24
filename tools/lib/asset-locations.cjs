const fs=require('node:fs'),path=require('node:path');
const root=path.resolve(__dirname,'../..');
function files(dir){return fs.readdirSync(dir,{withFileTypes:true}).flatMap(e=>e.isDirectory()?files(path.join(dir,e.name)):[path.join(dir,e.name)]);}
function bundles(){const result=new Map();for(const p of files(path.join(root,'assets/bundles')).filter(p=>p.endsWith('.meta'))){const m=JSON.parse(fs.readFileSync(p));if(m.importer==='directory'&&m.userData?.isBundle){const name=m.userData.bundleName||path.basename(p,'.meta');if(result.has(name))throw Error('Duplicate bundle '+name);result.set(name,{name,dir:p.slice(0,-5),settings:m.userData});}}return result;}
function bundleDir(name){const b=bundles().get(name);if(!b)throw Error('Missing enabled bundle '+name);return b.dir;}
function featureDir(name){if(['ui-home','ui-common','ui-collection','ui-levels','ui-message','ui-signin','ui-subscribe','characters','ui-fonts'].includes(name)){const dir=path.join(bundleDir('MainUI'),name);if(!fs.existsSync(dir))throw Error('Missing UI module '+name);return dir;}return bundleDir(name);}
const relative=p=>path.relative(root,p).split(path.sep).join('/');
function uiTextureDir(page){return path.join(bundleDir('MainUI'),'UI/textures',page.replace(/^ui-/,''));}
function uiCatalog(){const p=path.join(root,'configs/ui/asset-catalog.json');return fs.existsSync(p)?JSON.parse(fs.readFileSync(p,'utf8')).assets:[];}
function resolveUiAsset(value){const file=path.resolve(value),suffix=file.endsWith('.meta')?'.meta':'',key=relative(suffix?file.slice(0,-5):file),row=uiCatalog().find(r=>r.legacy===key);return row?path.join(root,row.asset)+suffix:file;}
function builtinAssets(){const dir=path.join(process.env.COCOS_EDITOR_PATH||'D:/CocosCreator/v3.8.8','resources/resources/3d/engine/editor/assets'),assets=new Map();if(!fs.existsSync(dir))return assets;for(const file of files(dir).filter(p=>p.endsWith('.meta'))){const add=m=>{if(m.uuid)assets.set(m.uuid,file.slice(0,-5));for(const child of Object.values(m.subMetas||{}))add(child);};add(JSON.parse(fs.readFileSync(file)));}return assets;}
module.exports={root,files,bundles,bundleDir,featureDir,relative,builtinAssets,uiTextureDir,uiCatalog,resolveUiAsset};
