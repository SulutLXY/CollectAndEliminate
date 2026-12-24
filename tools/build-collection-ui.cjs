const fs=require('node:fs');
const base='assets/bundles/Main_UI/ui-collection',folder=base+'/prefabs/collection',pagePath=folder+'/CollectionPage.prefab';
const source=fs.readFileSync(pagePath,'utf8'),old=JSON.parse(source);
const {Prefab,frame,tag,meta,layers}=require('./lib/ui-prefab.cjs')(base,'assets/scripts/ui/collection',base+'/configs/collection-layout.json');
const ts=require(process.env.TYPESCRIPT_PATH||'D:/CocosCreator/v3.8.8/resources/app.asar.unpacked/node_modules/typescript');
require.extensions['.ts']=(m,f)=>m._compile(ts.transpileModule(fs.readFileSync(f,'utf8'),{compilerOptions:{target:ts.ScriptTarget.ES2018,module:ts.ModuleKind.CommonJS}}).outputText,f);
const {RELICS}=require('../assets/scripts/config/GameConfig.ts');
const saveModule=(p,name)=>{const file=folder+'/'+name+'.prefab';return fs.existsSync(file)&&!process.argv.includes('--rebuild-modules')?meta(file,'prefab','1.1.50'):p.save(file);};
if(old.some(o=>o.__type__===tag('CollectionPageView'))&&['RelicCard','CollectionTabs','CollectionProgress'].every(n=>fs.existsSync(folder+'/'+n+'.prefab'))&&!process.argv.includes('--rebuild-page')&&!process.argv.includes('--rebuild-modules')){console.log('Preserved authored collection page, components and animation bindings.');process.exit(0);}
let p=new Prefab('RelicCard',201.546,231.914);
p.sprite('Body',p.root,0,0,201.546,231.022,'旧饭盒_卡片空白底板');
const artworkClip=p.node('ArtworkClip',p.root,0,30,165,140);
const icon=p.sprite('Icon',artworkClip,0,0,138.228,115.957,'旧饭盒_图标');p.data[icon.component]._useGrayscale=true;
const fallback=p.label('FallbackName',p.root,0,25,180,90,'遗物名称',27,'69757a');p.data[fallback.node]._active=false;
const title=p.label('Title',p.root,0,-49,180,40,'旧饭盒',27,'223343'),status=p.label('Status',p.root,0,-86,160,30,'未收集',23,'293a49');
const lock=p.sprite('Lock',p.root,75,94,25.862,31.219,'布老虎_锁定图标'),check=p.sprite('Check',p.root,75,94,32,26,'旧饭盒_绿色对勾');p.data[check.node]._active=false;
p.component(p.root,{__type__:tag('RelicCardView'),icon:p.ref(icon.component),artworkClip:p.ref(artworkClip),fallback:p.ref(fallback.component),title:p.ref(title.component),status:p.ref(status.component),lock:p.ref(lock.node),check:p.ref(check.node)});
const cardUuid=saveModule(p,'RelicCard');
p=new Prefab('CollectionTabs',650,96);const buttons=[],selected=[],unselected=[],underlines=[],labels=[];
['全部','日常旧物','奇趣物件'].forEach((title,i)=>{const x=[-220.2735,-12.931,195.303][i],button=p.node('Category_'+i,p.root,x,0,208,85);buttons.push(button);const inactive=p.sprite('Unselected',button,0,0,201.546,64.222,'日常旧物_未选中底板'),active=p.sprite('Selected',button,0,0,213.139,80.278,'全部_选中刷纹底板'),line=p.sprite('Underline',button,0,-31,150.713,6.244,'全部_红色下划线'),caption=p.label('Caption',button,0,4,190,50,title,31,'233344');selected.push(active.node);unselected.push(inactive.node);underlines.push(line.node);labels.push(caption.component);p.data[active.node]._active=i===0;p.data[line.node]._active=i===0;p.data[inactive.node]._active=i!==0;});
p.component(p.root,{__type__:tag('CollectionTabs'),buttons:buttons.map(i=>p.ref(i)),selected:selected.map(i=>p.ref(i)),unselected:unselected.map(i=>p.ref(i)),underlines:underlines.map(i=>p.ref(i)),labels:labels.map(i=>p.ref(i))});
const tabsUuid=saveModule(p,'CollectionTabs');
p=new Prefab('CollectionProgress',360,100);
p.sprite('Track',p.root,0,0,318.371,26.759,'进度条_空槽');
const fill=p.sprite('Fill',p.root,-157,0,314,23.191,'进度条_填充25百分比');p.data[p.data[fill.node]._components[0].__id__]._anchorPoint.x=0;p.data[fill.node]._active=false;
const count=p.label('Count',p.root,-72,42,260,45,'已收集 0/12',30,'f0e5cf'),percent=p.label('Percent',p.root,0,0,110,26,'0%',20,'f0e5cf');
p.component(p.root,{__type__:tag('CollectionProgress'),count:p.ref(count.component),percent:p.ref(percent.component),fill:p.ref(fill.node),fullWidth:314});
const progressUuid=saveModule(p,'CollectionProgress');
if(!old.some(o=>o.__type__===tag('CollectionPageView'))||process.argv.includes('--rebuild-page')){
 fs.mkdirSync('.tmp',{recursive:true});if(!fs.existsSync('.tmp/CollectionPage-before-modules.prefab.json'))fs.writeFileSync('.tmp/CollectionPage-before-modules.prefab.json',source);
 p=new Prefab('CollectionPage',750,1668);
 const groups=['01_场景背景','02_顶部信息','03_收藏册底板','06_底部说明','07_底部导航'];
 const dynamic=new Set(['收集计数_6比24','进度条_空槽','进度条_填充25百分比','进度文字_25百分比']);
 for(const group of groups){const parent=p.node(group,p.root,0,0,750,1668);for(const row of layers.filter(l=>l.group===group&&!dynamic.has(l.name))){const [x,y,w,h]=row.box;p.sprite(row.name,parent,x+w/2-375,834-y-h/2,w,h,row.name);}}
 const grid=p.node('CardSlots',p.root,0,0,750,1668),slots=[];
 for(let i=0;i<RELICS.length;i++){const relic=RELICS[i],name='CardSlot_'+String(i+1).padStart(2,'0'),artTitle=relic.cardTitle||relic.title,anchor=old.find(n=>n.__type__==='cc.Node'&&(n._name===artTitle+'_卡片空白底板'||n._name===name));if(!anchor)throw Error('Missing authored collection slot '+relic.id);const slot=p.node(name,grid,anchor._lpos.x,anchor._lpos.y,201.546,231.914);slots.push(slot);const preview=p.sprite('EditorPreview',slot,0,0,201.546,231.022,'旧饭盒_卡片空白底板');p.label('PreviewName',preview.node,0,0,180,55,relic.title,25,'69757a');}
 const tabsSlot=p.node('TabsSlot',p.root,0,439.745,650,96),progressSlot=p.node('ProgressSlot',p.root,123.0675,545.8915,360,100),back=p.node('Back',p.root,-243.46,-776.02,218.49,107.037);
 p.component(p.root,{__type__:tag('CollectionPageView'),cardPrefab:{__uuid__:cardUuid,__expectedType__:'cc.Prefab'},tabsPrefab:{__uuid__:tabsUuid,__expectedType__:'cc.Prefab'},progressPrefab:{__uuid__:progressUuid,__expectedType__:'cc.Prefab'},slots:slots.map(i=>p.ref(i)),tabsSlot:p.ref(tabsSlot),progressSlot:p.ref(progressSlot),back:p.ref(back),iconIds:RELICS.map(r=>r.id),icons:RELICS.map(r=>layers.some(l=>l.name===r.title+'_图标')?frame(r.title+'_图标'):null),embeddedLockIds:[]});
 if(fs.readFileSync(pagePath,'utf8')!==source)throw Error('Collection page changed during conversion');p.save(pagePath);
}
console.log('Authored shared relic card, category tabs and progress prefabs with a component page.');
