// Collect authored Label text, active runtime JSON and literal runtime strings.
const fs=require('node:fs'),path=require('node:path');
const root=path.resolve(__dirname,'..'),ts=require(process.env.TYPESCRIPT_PATH||'D:/CocosCreator/v3.8.8/resources/app.asar.unpacked/node_modules/typescript');
const chars=new Set(),sources=[];
const read=p=>JSON.parse(fs.readFileSync(path.join(root,p),'utf8'));
function files(dir){return fs.readdirSync(dir,{withFileTypes:true}).flatMap(e=>e.isDirectory()?files(path.join(dir,e.name)):[path.join(dir,e.name)]);}
function add(text){for(const c of String(text))if(c===' '||!/[\p{Cc}\p{Cf}]/u.test(c))chars.add(c);}
function strings(v){if(typeof v==='string')add(v);else if(Array.isArray(v))v.forEach(strings);else if(v&&typeof v==='object')Object.values(v).forEach(strings);}
for(const f of files(path.join(root,'assets/scripts')).filter(f=>f.endsWith('.ts'))){const text=fs.readFileSync(f,'utf8'),ast=ts.createSourceFile(f,text,ts.ScriptTarget.Latest,true);function walk(n){if(ts.isStringLiteral(n)||ts.isNoSubstitutionTemplateLiteral(n)||[ts.SyntaxKind.TemplateHead,ts.SyntaxKind.TemplateMiddle,ts.SyntaxKind.TemplateTail].includes(n.kind))add(n.text);ts.forEachChild(n,walk);}walk(ast);sources.push(path.relative(root,f).split(path.sep).join('/'));}
for(const f of files(path.join(root,'assets')).filter(f=>/\.(prefab|scene)$/.test(f))){const data=JSON.parse(fs.readFileSync(f,'utf8'));for(const n of data)if(n.__type__==='cc.Label'||n.__type__==='cc.RichText')add(n._string||'');sources.push(path.relative(root,f).split(path.sep).join('/'));}
const registry=read('configs/levels/registry.json');strings(registry);
for(const l of registry.levels.filter(l=>l.mode==='collection')){const p='configs/levels/chapters/'+l.id+'.json';strings(read(p));sources.push(p);}
const {bundleDir}=require('./lib/asset-locations.cjs'),campaign=path.join(bundleDir(registry.campaign.bundle),registry.campaign.path+'.json');strings(JSON.parse(fs.readFileSync(campaign,'utf8')));sources.push(path.relative(root,campaign).split(path.sep).join('/'));
for(const v of Object.values(read('configs/ui/typography.json').text||{}))add(v.text||'');
const extra=path.join(root,'configs/ui/font-extra-characters.txt');if(fs.existsSync(extra)){add(fs.readFileSync(extra,'utf8'));sources.push('configs/ui/font-extra-characters.txt');}
for(let i=32;i<127;i++)chars.add(String.fromCodePoint(i));
process.stdout.write(JSON.stringify({codepoints:[...chars].map(c=>c.codePointAt(0)).sort((a,b)=>a-b),sources,note:'Current runtime literals + authored text + active chapter/campaign JSON + printable ASCII; no GB2312 blanket inclusion.'}));
