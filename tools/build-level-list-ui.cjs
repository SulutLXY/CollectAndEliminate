// Initial authoring of reusable list modules; normal runs preserve edited page slots.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const base='assets/bundles/Main_UI/ui-levels',folder=base+'/prefabs/levels',pagePath=folder+'/LevelsPage.prefab';
const original=fs.readFileSync(pagePath,'utf8'),old=JSON.parse(original),layers=require('./lib/ui-typography.cjs').layers('ui-levels',JSON.parse(fs.readFileSync(base+'/configs/levels-layout.json','utf8')).layers);
const vec=(x=0,y=0,z=0)=>({__type__:'cc.Vec3',x,y,z});
function meta(file,importer,ver){const p=file+'.meta';if(!fs.existsSync(p))fs.writeFileSync(p,JSON.stringify({ver,importer,imported:true,uuid:crypto.randomUUID(),files:[],subMetas:{},userData:{}},null,2)+'\n');return JSON.parse(fs.readFileSync(p)).uuid;}
function tag(name){const u=meta('assets/scripts/ui/levels/'+name+'.ts','typescript','4.0.24').replaceAll('-',''),b='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/';let s=u.slice(0,5);for(let i=5;i<32;i+=3){const n=parseInt(u.slice(i,i+3),16);s+=b[n>>6]+b[n&63];}return s;}
function frame(name){const row=layers.find(l=>l.name===name);if(!row)throw Error('Missing source layer '+name);return {__uuid__:row.spriteFrame,__expectedType__:'cc.SpriteFrame'};}
const rgba=hex=>({__type__:'cc.Color',r:parseInt(hex.slice(0,2),16),g:parseInt(hex.slice(2,4),16),b:parseInt(hex.slice(4,6),16),a:255});
class Prefab {
 constructor(name,w,h){this.data=[{__type__:'cc.Prefab',_name:name,_objFlags:0,_native:'',data:{__id__:1},optimizationPolicy:0,persistent:false}];this.root=this.node(name,null,0,0,w,h);}
 add(v){this.data.push(v);return this.data.length-1;}
 ref(i){return {__id__:i};}
 component(i,v){const c=this.add({_name:'',_objFlags:0,node:this.ref(i),_enabled:true,__prefab:null,_id:'',...v});this.data[i]._components.push(this.ref(c));return c;}
 node(name,parent,x,y,w,h){const i=this.add({__type__:'cc.Node',_name:name,_objFlags:0,__editorExtras__:{},_parent:parent===null?null:this.ref(parent),_children:[],_active:true,_components:[],_prefab:null,_lpos:vec(x,y),_lrot:{__type__:'cc.Quat',x:0,y:0,z:0,w:1},_lscale:vec(1,1,1),_mobility:0,_layer:33554432,_euler:vec(),_id:''});if(parent!==null)this.data[parent]._children.push(this.ref(i));this.component(i,{__type__:'cc.UITransform',_contentSize:{__type__:'cc.Size',width:w,height:h},_anchorPoint:{__type__:'cc.Vec2',x:.5,y:.5}});const info=this.add({__type__:'cc.PrefabInfo',root:this.ref(1),asset:this.ref(0),fileId:crypto.randomUUID().replaceAll('-','').slice(0,22),instance:null,targetOverrides:null,nestedPrefabInstanceRoots:null});this.data[i]._prefab=this.ref(info);return i;}
 sprite(name,parent,x,y,w,h,source){const text=layers.find(l=>l.name===source)?.textStyle;if(text){const result=this.label(name,parent,x,y,w,h,text.text,text.fontSize,text.color.slice(1));this.data[result.component]._font=require('./lib/ui-typography.cjs').font(text.role);return result;}const n=this.node(name,parent,x,y,w,h);const component=this.component(n,{__type__:'cc.Sprite',_customMaterial:null,_srcBlendFactor:2,_dstBlendFactor:4,_color:rgba('ffffff'),_spriteFrame:frame(source),_type:0,_fillType:0,_sizeMode:0,_fillCenter:{__type__:'cc.Vec2',x:0,y:0},_fillStart:0,_fillRange:0,_isTrimmedMode:false,_useGrayscale:false,_atlas:null});return {node:n,component};}
 label(name,parent,x,y,w,h,text,size=29,hex='34495b'){const n=this.node(name,parent,x,y,w,h);const component=this.component(n,{__type__:'cc.Label',_string:text,_fontSize:size,_lineHeight:size*1.2,_fontFamily:'',_font:require('./lib/ui-typography.cjs').font(require('./lib/ui-typography.cjs').role(name,size)),_color:rgba(hex),_horizontalAlign:1,_verticalAlign:1,_overflow:2,_enableWrapText:false,_isSystemFontUsed:false});return {node:n,component};}
 save(file){for(const o of this.data)if(o.__type__==='cc.Label')Object.assign(o,require('./lib/ui-typography.cjs').labelSettings(o._font?'title':'body'));fs.writeFileSync(file,JSON.stringify(this.data,null,2)+'\n');return meta(file,'prefab','1.1.50');}
}
if(old.some(o=>o.__type__===tag('LevelsPageView'))&&['LevelCard','PaginationBar'].every(n=>fs.existsSync(folder+'/'+n+'.prefab'))&&!process.argv.includes('--rebuild-page')&&!process.argv.includes('--rebuild-modules')){console.log('Preserved authored level page, components and animation bindings.');process.exit(0);}
let p=new Prefab('LevelCard',230.975,270);
const body=p.sprite('CardBody',p.root,0,0,230.975,223.887,'第1关_空白卡片');
const border=p.sprite('CurrentHighlight',p.root,0,0,225.624,218.535,'第8关_当前红框');
const header=p.sprite('NumberBadge',p.root,0,106.59,136.445,51.735,'第1关_空白红色编号签');
const number=p.label('Number',header.node,0,0,130,40,'第1关',29,'f0e5cf');
const title=p.label('Title',p.root,0,46,213,60,'关卡名称',29,'223343');
const status=p.label('Status',p.root,0,0,195,50,'待接单',29,'596d7d');
const time=p.label('BestTime',p.root,0,-59,190,42,'--:--',28,'34495b');
const lock=p.sprite('Lock',p.root,0,0,27,33,'第9关_锁定图标');
p.data[lock.node]._active=false;p.data[border.node]._active=false;
p.label('CurrentCaption',border.node,82,108,66,30,'当前',18,'883d30');
p.component(p.root,{__type__:tag('LevelCardView'),body:p.ref(body.component),header:p.ref(header.component),normalBody:frame('第1关_空白卡片'),lockedBody:frame('第9关_空白卡片'),normalHeader:frame('第1关_空白红色编号签'),lockedHeader:frame('第9关_空白灰色编号签'),number:p.ref(number.component),title:p.ref(title.component),status:p.ref(status.component),time:p.ref(time.component),lock:p.ref(lock.node),current:p.ref(border.node)});
const cardPath=folder+'/LevelCard.prefab';
const cardUuid=fs.existsSync(cardPath)&&!process.argv.includes('--rebuild-modules')?meta(cardPath,'prefab','1.1.50'):p.save(cardPath);
p=new Prefab('PaginationBar',750,110);
const previous=p.sprite('Previous',p.root,-200.6545,0,229.191,80.278,'上一页_禁用空白底板');p.label('Caption',previous.node,0,0,180,55,'上一页',35,'34495b');
const next=p.sprite('Next',p.root,201.5455,0,229.191,80.278,'下一页_空白红底板');p.label('Caption',next.node,0,0,180,55,'下一页',35,'f0e5cf');
const indicator=p.label('PageNumber',p.root,3.121,0,120,45,'1 / 1',32,'f0e5cf');
p.component(p.root,{__type__:tag('PaginationBar'),previous:p.ref(previous.node),next:p.ref(next.node),indicator:p.ref(indicator.component)});
const pagerPath=folder+'/PaginationBar.prefab';
const pagerUuid=fs.existsSync(pagerPath)&&!process.argv.includes('--rebuild-modules')?meta(pagerPath,'prefab','1.1.50'):p.save(pagerPath);
const alreadyModular=old.some(o=>o.__type__===tag('LevelsPageView'));
if(!alreadyModular||process.argv.includes('--rebuild-page')){
 fs.mkdirSync('.tmp',{recursive:true});if(!fs.existsSync('.tmp/LevelsPage-before-modules.prefab.json'))fs.writeFileSync('.tmp/LevelsPage-before-modules.prefab.json',original);
 p=new Prefab('LevelsPage',750,1668);const background=p.node('Background',p.root,0,0,750,1668);
 for(const row of layers.filter(l=>l.group==='01_场景背景')){const [x,y,w,h]=row.box;p.sprite(row.name,background,x+w/2-375,834-y-h/2,w,h,row.name);}
 const navigation=p.node('Navigation',p.root,0,0,750,1668);let back,help;
 for(const row of layers.filter(l=>l.group==='02_页面标题')){const [x,y,w,h]=row.box;if(row.name==='返回_箭头'||row.name==='帮助_问号'){const hit=p.node(row.name==='返回_箭头'?'Back':'Help',navigation,x+w/2-375,834-y-h/2,98,89);p.sprite('Icon',hit,0,0,w,h,row.name);if(row.name==='返回_箭头')back=hit;else help=hit;}else p.sprite(row.name,navigation,x+w/2-375,834-y-h/2,w,h,row.name);}
 const grid=p.node('CardSlots',p.root,0,0,750,1668),slots=[];
 for(let i=1;i<=12;i++){const name='CardSlot_'+String(i).padStart(2,'0'),source=old.find(o=>o.__type__==='cc.Node'&&(o._name===`第${i}关_空白卡片`||o._name===name));if(!source)throw Error('Missing authored card position '+i);const slot=p.node(name,grid,source._lpos.x,source._lpos.y,230.975,223.887);slots.push(slot);const preview=p.sprite('EditorPreview',slot,0,0,230.975,223.887,'第1关_空白卡片');p.sprite('Badge',preview.node,0,106.59,136.445,51.735,'第1关_空白红色编号签');p.label('Number',preview.node,0,106.59,130,40,`第${i}关`,29,'f0e5cf');}
 const paginationSlot=p.node('PaginationSlot',p.root,0,-609.221,750,110);
 p.component(p.root,{__type__:tag('LevelsPageView'),cardPrefab:{__uuid__:cardUuid,__expectedType__:'cc.Prefab'},paginationPrefab:{__uuid__:pagerUuid,__expectedType__:'cc.Prefab'},slots:slots.map(i=>p.ref(i)),paginationSlot:p.ref(paginationSlot),back:p.ref(back),help:p.ref(help)});
 if(fs.readFileSync(pagePath,'utf8')!==original)throw Error('Page changed during conversion');p.save(pagePath);
}
console.log('Authored shared LevelCard and PaginationBar prefabs with a 12-slot component page.');
