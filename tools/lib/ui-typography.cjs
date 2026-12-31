const fs=require('node:fs'),path=require('node:path');
const {root,bundleDir}=require('./asset-locations.cjs');
const settings=JSON.parse(fs.readFileSync(path.join(root,'configs/ui/typography.json')));
const font=role=>role==='title'?{__uuid__:JSON.parse(fs.readFileSync(path.join(bundleDir('ui-fonts'),'noto-serif-sc.ttf.meta'))).uuid,__expectedType__:'cc.Font'}:null;
const labelSettings=role=>({_font:font(role),_fontFamily:role==='title'?'':'sans-serif',_isSystemFontUsed:role!=='title',_isBold:role==='title'});
const role=(name,size)=>/title|chapter|heading/i.test(name)||size>=40?'title':'body';
function layers(module,images){const texts=Object.entries(settings.text).filter(([k,v])=>k.startsWith(module+'/')&&v.box).map(([k,v])=>({name:k.slice(module.length+1),box:v.box,group:module==='ui-levels'?'02_页面标题':v.group,textStyle:v}));return [...images,...texts.filter(t=>!images.some(i=>i.name===t.name))];}
module.exports={font,role,labelSettings,layers};
