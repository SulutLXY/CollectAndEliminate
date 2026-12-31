"""Import only the visible retained layers of the user's saved Level005 PSD."""
from pathlib import Path
import argparse,collections,copy,csv,hashlib,json,math,re,shutil
import cv2,numpy as np
R=Path(__file__).resolve().parents[1]
raise SystemExit('Level005 was retired. Its runtime assets must not be recreated by the historical car importer.')
exec(compile((R/'tools/import-ui-psd.py').read_text(encoding='utf-8').split('\nPAGES=')[0],str(R/'tools/import-ui-psd.py'),'exec'))
parser=argparse.ArgumentParser();parser.add_argument('--force',action='store_true');args=parser.parse_args()
O=R/'outputs/Level005_雨夜车厢_双图切图';SOURCE=O/'Level005_雨夜车厢_2000分层切图.psd'
B=R/'assets/bundles/LevelPart/level-car';PF=B/'prefabs/chapters/Level005.prefab';REPORT=R/'docs/generated/car-import.json';MODE='native-car-psd-v1'
CATEGORIES={'包装收纳':'package','布艺雨具':'textile','书本纸件':'paper','食品饮具':'food','儿童玩具':'toy','护理清洁':'care','电子工具':'tool'};NAMES={v:k for k,v in CATEGORIES.items()}
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p):return p.relative_to(R).as_posix()
source_hash=sha(SOURCE)
current=read(REPORT) if REPORT.exists() else {}
if not args.force and (current.get('sourceSHA256')==source_hash or (current.get('sourceMode')=='complete-car-atlases-v2' and current.get('originalUserSHA256')==source_hash)):
    print('The unchanged car PSD is already imported; current prefab edits were preserved.');raise SystemExit(0)
if PF.exists() and not REPORT.exists():raise AssertionError('An existing untracked Level005 prefab needs review before replacement.')
psd=PSDImage.open(SOURCE);W,H=psd.size;assert (W,H)==(2000,2000)
background=next(l for l in psd if l.name.startswith('00_'));foreground=next(l for l in psd if l.name.startswith('20_'));assert background.visible and foreground.visible and background.bbox==(0,0,W,H)
exportroot=O/'用户PSD项目导出'/source_hash[:12];exportroot.mkdir(parents=True,exist_ok=True);images={};assets={};rows=[];excluded=[]
def export(layer,key):
    assert layer.kind=='pixel' and layer.opacity==255,(layer.name,layer.kind,layer.opacity)
    image=layer.topil().convert('RGBA');image.putalpha(layer.composite(viewport=layer.bbox,force=True).getchannel('A'));crop=image.getchannel('A').getbbox();assert crop,layer.name;image=image.crop(crop);x,y=layer.left+crop[0],layer.top+crop[1]
    assert 0<=x<x+image.width<=W and 0<=y<y+image.height<=H,layer.name
    path=exportroot/(key+'.png');path.parent.mkdir(parents=True,exist_ok=True);image.save(path,optimize=True);runtime=B/'textures'/(key+'.png');frame=uid(rel(runtime))+'@f9941'
    assets[key]=dict(assetKey=key,path=runtime.relative_to(B).with_suffix('').as_posix(),file=rel(runtime),spriteFrame=frame,nativePsdLayer=layer.name,textureSize=list(image.size),exportPNG=rel(path),pixelSHA256=hashlib.sha256(image.tobytes()).hexdigest(),instances=[]);images[key]=image
    return dict(box=[x,y,*image.size],sourceBounds=list(layer.bbox),alphaCrop=list(crop))
bgkey='backgrounds/car-v1';assert export(background,bgkey)['box']==[0,0,W,H]
def walk(layer,kind=None,group=None,active=True):
    active=active and layer.visible
    if layer.is_group():
        if layer.name in CATEGORIES:kind=CATEGORIES[layer.name];group=layer.name
        for child in layer:walk(child,kind,group,active)
        return
    if not active:excluded.append(layer.name);return
    assert kind and group,('Unclassified live PSD layer',layer.name);match=re.match(r'^(\d{3})_(.*?)(?:__.*)?$',layer.name);assert match,layer.name;index=int(match[1]);name=match[2];itemid=f'level005-{index:03d}';key=f'props/{kind}/source-v1/{index:03d}_{name}';bounds=export(layer,key);im=images[key]
    contours,_=cv2.findContours(np.uint8(np.array(im.getchannel('A'))>90),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE);polys=[cv2.approxPolyDP(c,.5,True).reshape(-1,2) for c in contours if cv2.contourArea(c)>1]
    shape=[[round(float(v),7) for x,y in poly for v in (x/im.width,y/im.height)] for poly in polys if len(poly)>=3];assert shape,layer.name
    rows.append(dict(id=itemid,index=index,name=name,nodeName=layer.name,sourceLayer=layer.name,sourceGroup=group,kind=kind,role='item',assetKey=key,**bounds,rotationDegrees=0,shape=shape,partial='待补全' in layer.name,uniformPixelToScene=1));assets[key]['instances'].append(itemid)
walk(foreground);assert rows and len({r['id'] for r in rows})==len(rows)
# PSD raster layers already resolve occlusion; retain its current stacking order.
stock=dict(collections.Counter(r['kind'] for r in rows));quantities={}
for kind,n in stock.items():
    count=math.ceil(n/7);q,extra=divmod(n,count);quantities[kind]=[q+(j>=count-extra) for j in range(count)];assert min(quantities[kind])>=3,(kind,'Too few retained props for the existing order rules')
todo=copy.deepcopy(quantities);orders=[]
while any(todo.values()):
    choices=[k for k,v in todo.items() if v and k not in [o['kind'] for o in orders[-2:]]];assert choices;kind=max(choices,key=lambda k:len(todo[k]));batch=len(quantities[kind])-len(todo[kind])+1;orders.append(dict(id=f'car-{kind}-{batch}',kind=kind,required=todo[kind].pop(0)))
canvas=images[bgkey].copy()
for row in rows:canvas.alpha_composite(images[row['assetKey']],tuple(row['box'][:2]))
diff=np.abs(np.array(canvas.convert('RGB')).astype(int)-np.array(psd.composite(ignore_preview=True).convert('RGB')).astype(int));assert diff.mean()<.7,('Current PSD reconstruction mismatch',float(diff.mean()));canvas.convert('RGB').save(exportroot/'项目原尺寸拼回预览.png');assert sha(SOURCE)==source_hash
snapshot=exportroot/'导入前项目快照';snapshot.mkdir(exist_ok=True)
for name in ['configs/levels/chapters/chapter-05.json','configs/levels/registry.json','configs/campaigns/human-unclaimed-v2/assets.json','configs/build/web-mobile.json','configs/build/bytedance-mini-game.json','docs/generated/campaign-100/audit.json']:
    p=R/name
    if p.exists():
        dest=snapshot/name
        if not dest.exists():dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,dest)
if not (snapshot/'production-level-005').exists():shutil.copytree(R/'configs/campaigns/human-unclaimed-v2/levels/level-005',snapshot/'production-level-005')
if B.exists() and not (snapshot/'level-car').exists():shutil.copytree(B,snapshot/'level-car')
lockfile=snapshot/'existing-level-assets-SHA256.json'
if not lockfile.exists():
    locks={rel(p):sha(p) for bundle in ('level-warehouse','level-restaurant','level-livestream','level-kitchen') for p in (R/'assets/bundles/LevelPart'/bundle).rglob('*') if p.is_file()};write(lockfile,locks)
previous=read(REPORT) if REPORT.exists() else None
dirs(B);bm=read(Path(str(B)+'.meta'));bm['userData'].update(isBundle=True,bundleName='level-car',priority=6,bundleConfigID='local-subpackage');write(Path(str(B)+'.meta'),bm)
for key,a in assets.items():
    p=R/a['file'];dirs(p.parent);shutil.copyfile(R/a['exportPNG'],p);assert image_meta(p,images[key].size)==a['spriteFrame'];m=read(Path(str(p)+'.meta'));w,h=images[key].size;m['userData']['fixAlphaTransparencyArtifacts']=True;m['subMetas']['f9941']['userData'].update(width=w,height=h,rawWidth=w,rawHeight=h,trimX=0,trimY=0,offsetX=0,offsetY=0,packable=False);m['subMetas']['6c48a']['userData']['mipfilter']='linear';write(Path(str(p)+'.meta'),m)
binding_type=next(c['__type__'] for c in read(R/'assets/bundles/LevelPart/level-livestream/prefabs/chapters/Level003.prefab') if c.get('role')=='item');prefab=Prefab('Level005');prefab.data[prefab.data[prefab.root]['_components'][0]['__id__']]['_contentSize'].update(width=W,height=H);prefab.data[prefab.root]['__editorExtras__'].update(sourcePSD=rel(SOURCE),sourceSHA256=source_hash,sceneSize=[W,H],layoutAuthority='user-psd',spriteRevision=MODE)
groups={name:prefab.node(name,prefab.root,0,0,W,H) for name in ('Background','Furniture','Items','Hotspots','StoryAnchors','Effects')}
def sprite(name,parent,box,key,itemid,role):
    x,y,w,h=box;prefab.sprite(name,parent,[x+375-W/2,y+834-H/2,w,h],assets[key]['spriteFrame']);node=prefab.data[parent]['_children'][-1]['__id__'];prefab.component(node,dict(__type__=binding_type,id=itemid,role=role,assetKey=key))
sprite('雨夜网约车_固定背景',groups['Background'],[0,0,W,H],bgkey,'level005-background','background')
for row in rows:sprite(row['nodeName'],groups['Items'],row['box'],row['assetKey'],row['id'],'item')
dirs(PF.parent);prefab.save(PF)
production=R/'configs/campaigns/human-unclaimed-v2';folder=production/'levels/level-005';level=read(folder/'level.json');title=level['title'];cfg=read(R/'configs/levels/chapters/chapter-04.json');cfg.update(id='chapter-05',items=[{k:r[k] for k in ('id','assetKey','kind','name','shape')} for r in rows],orders=orders,storyManagedBy='car-scene-v1',storyStatus='scene-integration-placeholder')
cfg['story'].update(id=5,title=title,room='雨夜网约车车厢',atmosphere='雨夜停车',furniture=[],client='车厢整理委托人',remark='整理乘客遗落物品与儿童用品，按工单分类交付。',kindNames={k:NAMES[k] for k in stock},chain=None,phaseComplete=False,essentialId=None,essentialName=None,relicId=None,awakening=[],specials=[],provisionalInventory=False,
    intro=[dict(speaker='牛头',text='车里的物品按工单分类交付，先清点容易拿到的物件。',portrait='bull-head:recite'),dict(speaker='马面',text='拖动画面检查四周，暂存栏只有七格。',portrait='horse-face:scratch_head')],ending=[dict(speaker='牛头',text='物件清点完毕，搬运单已签收。',portrait='bull-head:stamp')])
write(R/'configs/levels/chapters/chapter-05.json',cfg);dirs(B/'configs');write(B/'configs/chapter-05.json',cfg);meta(B/'configs/chapter-05.json','json','1.0.0');write(B/'configs/scene-items.json',dict(version=1,id='car-level-005',stock=stock,items=cfg['items']));meta(B/'configs/scene-items.json','json','1.0.0')
registry=read(R/'configs/levels/registry.json');entry=dict(id='chapter-05',slotId=5,title=title,relicId=None,progressId=5,mode='collection',uiProfile='collection',scene=dict(bundle='level-car',path='prefabs/chapters/Level005'),config=dict(bundle='level-car',path='configs/chapter-05'),designSize=[W,H],scenePresentation='cover-pan');registry['levels']=[e for e in registry['levels'] if e['id']!='chapter-05']+[entry];write(R/'configs/levels/registry.json',registry)
write(R/'configs/levels/car-collection.json',dict(version=1,sourcePSD=rel(SOURCE),sourceSHA256=source_hash,sceneSize=[W,H],rootScale=[1,1,1],orderBatchSize=dict(min=3,max=7),orderQuantities=quantities,layoutAuthority='scene-prefab',partialArtworkMarked=True,artWorkflow=MODE))
write(R/'configs/art/car-sprite-revision.json',dict(version=MODE,sourcePSD=rel(SOURCE),sourceSHA256=source_hash,designSize=[W,H],nativePixelScale=1,hiddenPartsRedrawn=False,exportedSprites=len(rows),partialLayers=sum(r['partial'] for r in rows)))
ledger=read(production/'assets.json');prefix=rel(B/'textures')+'/';ledger['entries']=[e for e in ledger['entries'] if not e.get('path','').startswith(prefix)];assetid=lambda key:'car-'+uid(key)[:12]
for key,a in assets.items():ledger['entries'].append(dict(id=assetid(key),kind='car-texture',name=key,path=a['file'],status='imported',required=True,reuseOf=None,reviewStatus='source-cutout-partial-review-required' if any(r['partial'] and r['assetKey']==key for r in rows) else 'assembled',spriteFrame=a['spriteFrame'],sourcePsd=rel(SOURCE)))
next(e for e in ledger['entries'] if e['id']=='level-005-scene-prefab').update(path=rel(PF),status='imported',reviewStatus='assembled');write(production/'assets.json',ledger)
scene=read(folder/'scene.json');scene.update(designSize=[W,H],designSizeStatus='confirmed',sourcePsd=rel(SOURCE),backgroundAssetId=assetid(bgkey),variantAssetIds=[]);write(folder/'scene.json',scene)
props=read(folder/'props.json');props.update(categories=[dict(id='car-category-'+k,kind=k,name=NAMES[k],assetIds=[assetid(key) for key in assets if key.startswith('props/'+k+'/')],variants=[],instanceCount=n,orderQuantity=n,matchingPolicy='primary-kind',layoutStatus='assembled',notes='按用户清理后的PSD原像素尺寸导出；遮挡部分保留待补全标记。') for k,n in stock.items()],instances=[dict(id=r['id'],assetKey=r['assetKey'],assetId=assetid(r['assetKey']),categoryKind=r['kind'],role='item',shape=r['shape']) for r in rows]);write(folder/'props.json',props)
level.update(status='scene-assembled',runtimePreviewEnabled=True,runtimeBinding=dict(registryId='chapter-05',bundle='level-car',scene='prefabs/chapters/Level005',scenePresentation='cover-pan'),orderWaves=[dict(id='staggered-schedule',orders=orders)],trayCapacity=7,completion=dict(type='all-orders',requiredCategories=[c['id'] for c in props['categories']],keyPropAssetIds=[],collectibleCount=len(rows)));level['production'].update(scene='assembled',props='configured');write(folder/'level.json',level)
# Future reimports may remove sprites; delete only superseded files with no live references.
removed=[]
if previous:
    text='\n'.join(p.read_text(encoding='utf-8',errors='replace') for ext in ('*.prefab','*.scene') for p in (R/'assets').rglob(ext));wanted={a['file'] for a in assets.values()}
    for a in previous['assets']:
        if a['file'] in wanted:continue
        assert a['spriteFrame'] not in text;target=(R/a['file']).resolve();assert target.is_relative_to((B/'textures').resolve());target.unlink();Path(str(target)+'.meta').unlink();removed.append(a['file'])
assert sha(SOURCE)==source_hash
original=read(O/'图层坐标与切图清单.json');retained={r['index'] for r in rows};deleted=[dict(index=r['index'],id=r['id'],name=r['name']) for r in original['rows'] if r['index'] not in retained]
report=dict(version=1,sourceMode=MODE,sourcePSD=rel(SOURCE),sourceSHA256=source_hash,bundle='level-car',scenePrefab=rel(PF),designSize=[W,H],sceneScale=[1,1,1],outputDirectory=rel(exportroot),backgroundAssetKey=bgkey,backgroundUnmodified=True,textureResizeApplied=False,alphaPaddingCropped=True,collectibleInstances=len(rows),furnitureInstances=0,stock=stock,assets=list(assets.values()),layers=rows,furniture=[],orders=orders,partialLayers=sum(r['partial'] for r in rows),scenePixelMeanError=float(diff.mean()),scenePixelMaxError=int(diff.max()),scenePresentation='cover-pan',textureBytes=sum((R/a['file']).stat().st_size for a in assets.values()),backupDirectory=rel(snapshot),deletedFromOriginalPSD=deleted,hiddenLayersExcluded=excluded,removedOldTextures=removed)
write(REPORT,report);write(exportroot/'项目导入清单.json',report)
with (exportroot/'项目导入坐标.csv').open('w',encoding='utf-8-sig',newline='') as f:
    writer=csv.writer(f);writer.writerow(['ID','名称','分类','X','Y','宽','高','资源路径'])
    for r in rows:writer.writerow([r['id'],r['name'],r['sourceGroup'],*r['box'],assets[r['assetKey']]['file']])
print(json.dumps(dict(installed=True,canvas=[W,H],props=len(rows),textures=len(assets),deletedPSDObjectsExcluded=len(deleted),stock=stock,orders=len(orders),additionalScaling=False),ensure_ascii=True),flush=True)
