// Bind components to the currently authored nodes; preserve all existing world positions.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const {root,featureDir,relative,resolveUiAsset}=require('./lib/asset-locations.cjs');
const ref=i=>({__id__:i}),vec=(x=0,y=0,z=0)=>({__type__:'cc.Vec3',x,y,z});
function tag(name,folder){const file=path.join(root,'assets/scripts/ui',folder,name+'.ts.meta'),u=JSON.parse(fs.readFileSync(file)).uuid.replaceAll('-',''),chars='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/';let s=u.slice(0,5);for(let i=5;i<32;i+=3){const n=parseInt(u.slice(i,i+3),16);s+=chars[n>>6]+chars[n&63];}return s;}
const clickTag=tag('UiClickFeedback','common'),idleTag=tag('UiIdleMotion','common');
const changed=[];
class Edit {
 constructor(file){this.file=file;this.source=fs.readFileSync(file,'utf8');this.a=JSON.parse(this.source);this.root=this.a[0].data.__id__;this.original=new Map(this.a.map((n,i)=>[i,n]).filter(([i,n])=>n.__type__==='cc.Node').map(([i,n])=>[i,this.world(i)]));}
 world(i){const n=this.a[i];assert(Math.abs(n._lscale.x-1)<1e-5&&Math.abs(n._lscale.y-1)<1e-5&&Math.abs(n._lrot.z)<1e-5,'Unexpected transform; use editor to reparent '+n._name);const p=n._parent?this.world(n._parent.__id__):vec();return vec(p.x+n._lpos.x,p.y+n._lpos.y,p.z+n._lpos.z);}
 add(o){this.a.push(o);return this.a.length-1;}
 find(name,scope=this.root){if(this.a[scope]._name===name)return scope;for(const r of this.a[scope]._children){const n=this.find(name,r.__id__);if(n!==undefined)return n;}}
 component(n,type,props={}){const existing=this.a[n]._components.find(r=>this.a[r.__id__].__type__===type);if(existing){Object.assign(this.a[existing.__id__],props);return existing.__id__;}const info=this.add({__type__:'cc.CompPrefabInfo',fileId:crypto.randomUUID().replaceAll('-','').slice(0,22)}),i=this.add({__type__:type,_name:'',_objFlags:0,__editorExtras__:{},node:ref(n),_enabled:true,__prefab:ref(info),_id:'',...props});this.a[n]._components.push(ref(i));return i;}
 comp(n,type){const r=this.a[n]._components.find(r=>this.a[r.__id__].__type__===type);assert(r,`Missing ${type} on ${this.a[n]._name}`);return r.__id__;}
 node(name,parent,w=0,h=0){const i=this.add({__type__:'cc.Node',_name:name,_objFlags:0,__editorExtras__:{},_parent:ref(parent),_children:[],_active:true,_components:[],_prefab:null,_lpos:vec(),_lrot:{__type__:'cc.Quat',x:0,y:0,z:0,w:1},_lscale:vec(1,1,1),_mobility:0,_layer:33554432,_euler:vec(),_id:''});this.a[parent]._children.push(ref(i));this.component(i,'cc.UITransform',{_contentSize:{__type__:'cc.Size',width:w,height:h},_anchorPoint:{__type__:'cc.Vec2',x:.5,y:.5}});const info=this.add({__type__:'cc.PrefabInfo',root:ref(this.root),asset:ref(0),fileId:crypto.randomUUID().replaceAll('-','').slice(0,22),instance:null,targetOverrides:null,nestedPrefabInstanceRoots:null});this.a[i]._prefab=ref(info);return i;}
 move(i,parent){const p=this.world(i),q=this.world(parent),n=this.a[i];this.a[n._parent.__id__]._children=this.a[n._parent.__id__]._children.filter(r=>r.__id__!==i);this.a[parent]._children.push(ref(i));n._parent=ref(parent);n._lpos=vec(p.x-q.x,p.y-q.y,p.z-q.z);}
 window(){let w=this.a[this.root]._children.find(r=>this.a[r.__id__]._name==='WindowVisual')?.__id__;if(w===undefined){const children=this.a[this.root]._children.map(r=>r.__id__);w=this.node('WindowVisual',this.root,750,1668);children.forEach(i=>this.move(i,w));}return w;}
 feedback(n,adopt=[]){assert(n!==undefined,'Missing click target');if(this.a[n]._components.some(r=>this.a[r.__id__].__type__===clickTag))return;
  const t=this.a[this.comp(n,'cc.UITransform')]._contentSize,children=this.a[n]._children.map(r=>r.__id__),visual=this.node('ClickVisual',n,t.width,t.height);
  [...children,...adopt].forEach(i=>this.move(i,visual));
  // A directly rendered control (for example a gear) keeps its hit node stationary.
  for(const r of [...this.a[n]._components])if(['cc.Sprite','cc.Label','cc.LabelOutline','cc.LabelShadow'].includes(this.a[r.__id__].__type__)){this.a[n]._components=this.a[n]._components.filter(x=>x.__id__!==r.__id__);this.a[visual]._components.push(r);this.a[r.__id__].node=ref(visual);}
  this.component(n,clickTag,{visual:ref(visual),animationKey:'buttonClick'});return visual;
 }
 idle(n,key){assert(n!==undefined,'Missing idle target');if(this.a[n]._components.some(r=>this.a[r.__id__].__type__===idleTag))return this.a[n]._parent.__id__;const parent=this.a[n]._parent.__id__,anchor=this.node('MotionAnchor_'+key,parent),pos=this.world(n),origin=this.world(parent);this.a[anchor]._lpos=vec(pos.x-origin.x,pos.y-origin.y,pos.z-origin.z);this.move(n,anchor);this.component(n,idleTag,{animationKey:key});return anchor;}
 save(){const typography=require('./lib/ui-typography.cjs');for(const o of this.a.filter(o=>o.__type__==='cc.Label'))if(!o._font||o._isSystemFontUsed){o._font=typography.font(typography.role(this.a[o.node.__id__]._name,o._fontSize));o._isSystemFontUsed=false;}
  for(const [i,p]of this.original){const q=this.world(i);assert(Math.abs(p.x-q.x)<1e-5&&Math.abs(p.y-q.y)<1e-5,'Authored placement changed: '+this.a[i]._name);}assert.equal(fs.readFileSync(this.file,'utf8'),this.source,'Prefab changed during binding; save and retry');const output=JSON.stringify(this.a,null,2)+'\n';if(output!==this.source){const backup=path.join(root,'.tmp/ui-before-signin-bindings',relative(this.file));fs.mkdirSync(path.dirname(backup),{recursive:true});if(!fs.existsSync(backup))fs.writeFileSync(backup,this.source);fs.writeFileSync(this.file,output);changed.push(relative(this.file));}}
}
const file=(module,name)=>path.join(featureDir('ui-'+module),'prefabs',module,name+'.prefab');
const home=new Edit(file('home','HomePage'));
for(const n of home.a.map((n,i)=>[n,i]).filter(([n])=>n.__type__==='cc.Node'&&n._name.startsWith('Action_'))){const [node,i]=n;home.feedback(i,node._name==='Action_settings'&&!node._children.length?[home.find('设置_齿轮')]:[]);}
const startVisual=home.find('ClickVisual',home.find('Action_start'));
let pulse=home.a[startVisual]._children.find(r=>home.a[r.__id__]._name==='IdleVisual')?.__id__;
if(pulse===undefined){const children=home.a[startVisual]._children.map(r=>r.__id__);pulse=home.node('IdleVisual',startVisual);children.forEach(i=>home.move(i,pulse));const old=home.a[startVisual]._components.find(r=>home.a[r.__id__].__type__===idleTag);if(old){home.a[startVisual]._components=home.a[startVisual]._components.filter(r=>r!==old);home.a[pulse]._components.push(old);home.a[old.__id__].node=ref(pulse);}else home.component(pulse,idleTag,{animationKey:'gameflow'});}
home.idle(home.find('订阅礼包_图标'),'subscription');home.idle(home.find('收藏_图标'),'addDesktop');home.save();
for(const [module,name,targets]of [['levels','LevelsPage',['Back','Help']],['levels','LevelCard',null],['levels','PaginationBar',['Previous','Next']],['collection','CollectionPage',['Back']],['collection','RelicCard',null],['collection','CollectionTabs',['Category_0','Category_1','Category_2']]]){const e=new Edit(file(module,name));(targets?targets.map(n=>e.find(n)):[e.root]).forEach(n=>e.feedback(n));e.save();}
for(const [module,name]of [['message','MessageDialog'],['subscribe','SubscribeDialog']]){const e=new Edit(file(module,name));e.window();for(const n of e.a.map((n,i)=>[n,i]).filter(([n])=>n.__type__==='cc.Node'&&n._name.startsWith('Action_'))){const [node,i]=n;const adopt=[];if(module==='subscribe'&&!node._children.length){if(node._name==='Action_close')adopt.push(e.find('订阅弹窗_关闭叉'));if(node._name==='Action_claim')adopt.push(e.find('订阅领取_空白红按钮'),e.find('订阅领取_文字'));}e.feedback(i,adopt);}e.save();}
const signin=new Edit(file('signin','SignInDialog'));signin.window();
const previousPage=signin.a.find(n=>n.__type__===tag('SignInPageView','signin'));
const dayNodes=previousPage?.days?.length===7?previousPage.days.map(r=>signin.a[r.__id__].node.__id__):signin.a.map((n,i)=>[n,i]).filter(([n])=>n.__type__==='cc.Node'&&/^05_第1天奖励/.test(n._name)).map(([,i])=>i);assert.equal(dayNodes.length,7,'Expected seven authored reward cards');
const frame=name=>({__uuid__:JSON.parse(fs.readFileSync(resolveUiAsset(path.join(featureDir('ui-signin'),'textures/cards',name+'.png.meta')))).uuid+'@f9941',__expectedType__:'cc.SpriteFrame'});
const claimed=frame('010_第1天_已领取对勾'),locked=frame('028_第4天_锁定图标'),dayComponents=[];
for(const [index,n]of dayNodes.entries()){
 const get=name=>signin.find(name,n),label=name=>signin.comp(get(name),'cc.Label');
 signin.a[label('laber_Day')]._string=`第${index+1}天`;signin.a[label('laber')]._string=index===6?'搬家礼箱×1':`金币×${[100,150,200,250,300,350][index]}`;
 signin.a[get('BG_Today')]._active=index===0;signin.a[get('icon_get')]._active=index!==0;
 const status=signin.comp(get('icon_get'),'cc.Sprite');signin.a[status]._spriteFrame=index===0?claimed:locked;
 let anchor=signin.find('TodayAnchor',n);if(anchor===undefined){const t=signin.a[signin.comp(n,'cc.UITransform')]._contentSize;anchor=signin.node('TodayAnchor',n);signin.a[anchor]._lpos=vec(t.width/2-28,t.height/2-12);}
 const id=signin.component(n,tag('SignInDayView','signin'),{dayLabel:ref(label('laber_Day')),rewardLabel:ref(label('laber')),rewardIcon:ref(signin.comp(get('icon_item'),'cc.Sprite')),statusIcon:ref(status),highlight:ref(get('BG_Today')),todayAnchor:ref(anchor),claimedFrame:claimed,lockedFrame:locked,coinFrame:frame('008_第1天_金币图标'),giftBoxFrame:frame('045_第7天_搬家礼箱图标')});dayComponents.push(id);
 signin.component(n,'cc.Button',{clickEvents:[],_interactable:index===0,_transition:0,_duration:.1,_zoomScale:1,_target:ref(n)});signin.feedback(n);
}
const today=signin.idle(signin.find('今日_纸签'),'tipsAim');
for(const name of ['Action_claim','Action_close'])signin.feedback(signin.find(name));
const claimNode=signin.find('Action_claim');signin.component(signin.root,tag('SignInPageView','signin'),{days:dayComponents.map(ref),progress:ref(signin.comp(signin.find('已签到2天_文字'),'cc.Label')),claimText:ref(signin.comp(signin.find('领取奖励_文字'),'cc.Label')),claimButton:ref(signin.comp(claimNode,'cc.Button')),closeButton:ref(signin.find('Action_close')),todayMarker:ref(today)});signin.save();
const gameplay=new Edit(path.join(featureDir('ui-gameplay'),'prefabs/gameplay/GameplayPage.prefab'));const hud=gameplay.a.find(o=>o.orders&&o.tray&&o.settings);assert(hud);gameplay.feedback(hud.settings.__id__);gameplay.save();
const backupRoot=path.join(root,'.tmp/ui-before-signin-bindings');
function backups(dir){return fs.readdirSync(dir,{withFileTypes:true}).flatMap(e=>e.isDirectory()?backups(path.join(dir,e.name)):[path.join(dir,e.name)]);}
const report={changedThisRun:changed,changed:backups(backupRoot).filter(p=>p.endsWith('.prefab')).map(p=>path.relative(backupRoot,p).split(path.sep).join('/')),authoredWorldPositionsPreserved:true,sevenDayReferences:true,clickFeedbackComponents:'UiClickFeedback',idleBindings:['gameflow','subscription','addDesktop','tipsAim'],rewardFeedback:'comboTips',backup:'.tmp/ui-before-signin-bindings'};fs.writeFileSync(path.join(root,'docs/generated/ui-signin-bindings.json'),JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report));
