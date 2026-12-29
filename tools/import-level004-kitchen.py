"""Import the saved 2000px kitchen PSD at 1:1 pixel scale into Level004."""
from pathlib import Path
import argparse,collections,copy,csv,hashlib,json,math,re,shutil
import cv2,numpy as np

R=Path(__file__).resolve().parents[1]
exec(compile((R/'tools/import-ui-psd.py').read_text(encoding='utf-8').split('\nPAGES=')[0],str(R/'tools/import-ui-psd.py'),'exec'))
parser=argparse.ArgumentParser();parser.add_argument('--force',action='store_true');args=parser.parse_args()
O=R/'outputs/Level004_雨夜厨房_原图分层PSD';SOURCE=O/'Level004_雨夜厨房_2000原尺寸分层.psd'
B=R/'assets/bundles/LevelPart/level-kitchen';PF=B/'prefabs/chapters/Level004.prefab'
REPORT=R/'docs/generated/kitchen-import.json';MODE='native-kitchen-psd-v1'
CATEGORIES={'装饰日用':'decor','书本纸件':'paper','餐具厨具':'kitchen','电子工具':'tool','食材调料':'food','包装收纳':'package','布艺衣物':'textile','固定家具':'furniture'}
NAMES={v:k for k,v in CATEGORIES.items()}
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def relative(p):return p.relative_to(R).as_posix()

source_hash=sha(SOURCE)
if REPORT.exists() and not args.force:
    previous=read(REPORT)
    if (previous.get('sourceMode')=='complete-kitchen-atlases-v1' or previous.get('sourceMode','').startswith('prefab-authority-kitchen-')) and previous.get('originalUserSHA256')==source_hash:
        print('The unchanged source PSD already has reviewed kitchen artwork; current sprites, cleanup and authored scene edits were preserved.');raise SystemExit(0)
if REPORT.exists() and read(REPORT)['sourceSHA256']==source_hash and not args.force:
    print('The saved kitchen PSD is already imported; current scene edits were preserved.');raise SystemExit(0)
psd=PSDImage.open(SOURCE);W,H=psd.size;assert (W,H)==(2000,2000)
background=next(l for l in psd if l.name.startswith('00_'));foreground=next(l for l in psd if l.name.startswith('20_'))
assert background.bbox==(0,0,W,H) and background.visible and foreground.visible
images={};assets={};rows=[];exportroot=O/'项目导出';exportroot.mkdir(exist_ok=True)
def export(layer,key):
    assert layer.kind=='pixel' and layer.opacity==255,layer.name
    image=layer.topil().convert('RGBA');image.putalpha(layer.composite(viewport=layer.bbox,force=True).getchannel('A'))
    crop=image.getchannel('A').getbbox();assert crop,layer.name
    image=image.crop(crop);x,y=layer.left+crop[0],layer.top+crop[1]
    assert 0<=x<x+image.width<=W and 0<=y<y+image.height<=H
    path=exportroot/(key+'.png');path.parent.mkdir(parents=True,exist_ok=True);image.save(path,optimize=True)
    runtime=B/'textures'/(key+'.png');frame=uid(relative(runtime))+'@f9941'
    assets[key]=dict(assetKey=key,path=runtime.relative_to(B).with_suffix('').as_posix(),file=relative(runtime),
        spriteFrame=frame,nativePsdLayer=layer.name,textureSize=list(image.size),exportPNG=relative(path),
        pixelSHA256=hashlib.sha256(image.tobytes()).hexdigest(),instances=[])
    images[key]=image
    return dict(box=[x,y,*image.size],sourceBounds=list(layer.bbox),alphaCrop=list(crop))

bgkey='backgrounds/kitchen-v1';assert export(background,bgkey)['box']==[0,0,W,H]
for group in foreground:
    if not group.visible:continue
    kind=CATEGORIES[group.name]
    for layer in group:
        if not layer.visible:continue
        match=re.match(r'^(\d{3})_(.*?)(?:__.*)?$',layer.name);assert match,layer.name
        index=int(match[1]);name=match[2];role='furniture' if kind=='furniture' else 'item'
        key=f'{"furniture" if role=="furniture" else "props"}/{kind}/source-v1/{index:03d}_{name}'
        bounds=export(layer,key);im=images[key]
        cs,_=cv2.findContours(np.uint8(np.array(im.getchannel('A'))>90),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
        polys=[cv2.approxPolyDP(c,.5,True).reshape(-1,2) for c in cs if cv2.contourArea(c)>1]
        shape=[[round(float(v),7) for px,py in poly for v in (px/im.width,py/im.height)] for poly in polys if len(poly)>=3]
        assert shape,layer.name
        itemid=f'level004-{index:03d}'
        rows.append(dict(id=itemid,index=index,name=name,nodeName=layer.name,sourceLayer=layer.name,sourceGroup=group.name,
            kind=kind,role=role,assetKey=key,**bounds,rotationDegrees=0,shape=shape,partial='待补全' in layer.name,uniformPixelToScene=1))
        assets[key]['instances'].append(itemid)
rows.sort(key=lambda r:r['index']);itemsrows=[r for r in rows if r['role']=='item'];furniture=[r for r in rows if r['role']=='furniture']
assert len({r['id'] for r in rows})==len(rows)
stock=dict(collections.Counter(r['kind'] for r in itemsrows));quantities={}
for kind,n in stock.items():
    count=math.ceil(n/7);base,extra=divmod(n,count);quantities[kind]=[base+(i>=count-extra) for i in range(count)]
    assert all(3<=q<=7 for q in quantities[kind])
remaining=copy.deepcopy(quantities);orders=[]
while any(remaining.values()):
    candidates=[k for k,v in remaining.items() if v and k not in [o['kind'] for o in orders[-2:]]]
    assert candidates,'Cannot schedule categories with two intervening orders.'
    kind=max(candidates,key=lambda k:len(remaining[k]));wave=len(quantities[kind])-len(remaining[kind])+1
    orders.append(dict(id=f'kitchen-{kind}-{wave}',kind=kind,required=remaining[kind].pop(0)))
canvas=images[bgkey].copy()
for row in furniture+itemsrows:canvas.alpha_composite(images[row['assetKey']],tuple(row['box'][:2]))
diff=np.abs(np.array(canvas.convert('RGB')).astype(int)-np.array(psd.composite(ignore_preview=True).convert('RGB')).astype(int))
assert diff.mean()<.7,('PSD reconstruction',float(diff.mean()))
canvas.convert('RGB').save(O/'项目原尺寸拼回预览.png');assert sha(SOURCE)==source_hash
snapshot=exportroot/('导入前配置备份_'+source_hash[:12]);snapshot.mkdir(exist_ok=True)
backup=[R/'configs/levels/chapters/chapter-04.json',R/'configs/levels/registry.json',R/'configs/campaigns/human-unclaimed-v2/assets.json']
backup+=list((R/'configs/campaigns/human-unclaimed-v2/levels/level-004').glob('*.json'))
for path in backup:
    dest=snapshot/path.relative_to(R)
    if not dest.exists():dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(path,dest)
if PF.exists() and not (snapshot/'level-kitchen').exists():shutil.copytree(B,snapshot/'level-kitchen')
dirs(B);metadata=read(Path(str(B)+'.meta'));metadata['userData'].update(isBundle=True,bundleName='level-kitchen',priority=5,bundleConfigID='local-subpackage');write(Path(str(B)+'.meta'),metadata)
for key,asset in assets.items():
    path=R/asset['file'];dirs(path.parent);shutil.copyfile(R/asset['exportPNG'],path)
    assert image_meta(path,images[key].size)==asset['spriteFrame']
    m=read(Path(str(path)+'.meta'));w,h=images[key].size;m['userData']['fixAlphaTransparencyArtifacts']=True
    m['subMetas']['f9941']['userData'].update(width=w,height=h,rawWidth=w,rawHeight=h,trimX=0,trimY=0,offsetX=0,offsetY=0,packable=False)
    m['subMetas']['6c48a']['userData']['mipfilter']='linear';write(Path(str(path)+'.meta'),m)
binding_type=next(c['__type__'] for c in read(R/'assets/bundles/LevelPart/level-livestream/prefabs/chapters/Level003.prefab') if c.get('role')=='item')
p=Prefab('Level004');p.data[p.data[p.root]['_components'][0]['__id__']]['_contentSize'].update(width=W,height=H)
p.data[p.root]['__editorExtras__'].update(sourcePSD=relative(SOURCE),sourceSHA256=source_hash,sceneSize=[W,H],layoutAuthority='user-psd',spriteRevision=MODE)
groups={name:p.node(name,p.root,0,0,W,H) for name in ('Background','Furniture','Items','Hotspots','StoryAnchors','Effects')}
def sprite(name,parent,box,key,itemid,role):
    x,y,w,h=box;p.sprite(name,parent,[x+375-W/2,y+834-H/2,w,h],assets[key]['spriteFrame'])
    node=p.data[parent]['_children'][-1]['__id__'];p.component(node,dict(__type__=binding_type,id=itemid,role=role,assetKey=key))
sprite('雨夜厨房_背景',groups['Background'],[0,0,W,H],bgkey,'level004-background','background')
for row in furniture+itemsrows:sprite(row['nodeName'],groups['Furniture' if row['role']=='furniture' else 'Items'],row['box'],row['assetKey'],row['id'],row['role'])
dirs(PF.parent);p.save(PF)
cfg=read(R/'configs/levels/chapters/chapter-03.json');title='凶宅直播间：别拿报警器当节目效果'
cfg.update(id='chapter-04',items=[{k:r[k] for k in ('id','assetKey','kind','name','shape')} for r in itemsrows],orders=orders,storyManagedBy='kitchen-scene-v1',storyStatus='scene-integration-placeholder')
cfg['story'].update(id=4,title=title,room='凶宅公寓厨房',atmosphere='雨夜厨房',furniture=[],client='厨房整理委托人',
    remark='厨房物件按装饰日用、书本纸件、餐具厨具、电子工具、食材调料、包装收纳和布艺衣物分类交付。',
    kindNames={k:NAMES[k] for k in stock},chain=None,phaseComplete=False,essentialId=None,essentialName=None,relicId=None,awakening=[],specials=[],provisionalInventory=False,
    intro=[dict(speaker='牛头',text='第四张搬家单，厨房的物件按工单分类交付，先清点容易拿到的物件。',portrait='bull-head:recite'),
           dict(speaker='马面',text='拖动画面检查四周，暂存栏只有七格。',portrait='horse-face:scratch_head')],
    ending=[dict(speaker='牛头',text='物件清点完毕，搬运单已签收。',portrait='bull-head:stamp')])
write(R/'configs/levels/chapters/chapter-04.json',cfg);dirs(B/'configs')
write(B/'configs/chapter-04.json',cfg);meta(B/'configs/chapter-04.json','json','1.0.0')
write(B/'configs/scene-items.json',dict(version=1,id='kitchen-level-004',stock=stock,items=cfg['items']));meta(B/'configs/scene-items.json','json','1.0.0')
registry=read(R/'configs/levels/registry.json');entry=dict(id='chapter-04',slotId=4,title=title,relicId=None,progressId=4,mode='collection',uiProfile='collection',
    scene=dict(bundle='level-kitchen',path='prefabs/chapters/Level004'),config=dict(bundle='level-kitchen',path='configs/chapter-04'),designSize=[W,H],scenePresentation='cover-pan')
registry['levels']=[e for e in registry['levels'] if e['id']!='chapter-04']+[entry];write(R/'configs/levels/registry.json',registry)
write(R/'configs/levels/kitchen-collection.json',dict(version=1,sourcePSD=relative(SOURCE),sourceSHA256=source_hash,sceneSize=[W,H],rootScale=[1,1,1],
    orderBatchSize=dict(min=3,max=7),orderQuantities=quantities,layoutAuthority='scene-prefab',partialArtworkMarked=True,artWorkflow=MODE))
write(R/'configs/art/kitchen-sprite-revision.json',dict(version=MODE,sourcePSD=relative(SOURCE),sourceSHA256=source_hash,designSize=[W,H],nativePixelScale=1,hiddenPartsRedrawn=False,exportedSprites=len(rows),partialLayers=sum(r['partial'] for r in itemsrows)))
production=R/'configs/campaigns/human-unclaimed-v2';folder=production/'levels/level-004';ledger=read(production/'assets.json');prefix=relative(B/'textures')+'/'
ledger['entries']=[e for e in ledger['entries'] if not e.get('path','').startswith(prefix)]
assetid=lambda key:'kitchen-'+uid(key)[:12]
for key,asset in assets.items():
    ledger['entries'].append(dict(id=assetid(key),kind='kitchen-texture',name=key,path=asset['file'],status='imported',required=True,reuseOf=None,
        reviewStatus='source-cutout-partial-review-required' if any(r['partial'] and r['assetKey']==key for r in rows) else 'assembled',spriteFrame=asset['spriteFrame'],sourcePsd=relative(SOURCE)))
next(e for e in ledger['entries'] if e['id']=='level-004-scene-prefab').update(path=relative(PF),status='imported',reviewStatus='assembled');write(production/'assets.json',ledger)
scene=read(folder/'scene.json');scene.update(designSize=[W,H],designSizeStatus='confirmed',sourcePsd=relative(SOURCE),backgroundAssetId=assetid(bgkey),variantAssetIds=[]);write(folder/'scene.json',scene)
props=read(folder/'props.json');props.update(categories=[dict(id='kitchen-category-'+k,kind=k,name=NAMES[k],assetIds=[assetid(key) for key in assets if key.startswith('props/'+k+'/')],
    variants=[],instanceCount=n,orderQuantity=n,matchingPolicy='primary-kind',layoutStatus='assembled',notes='2000画布原尺寸切图；遮挡部分保留待补全标记。') for k,n in stock.items()],
    instances=[dict(id=r['id'],assetKey=r['assetKey'],assetId=assetid(r['assetKey']),categoryKind=r['kind'],role='item',shape=r['shape']) for r in itemsrows]);write(folder/'props.json',props)
level=read(folder/'level.json');level.update(status='scene-assembled',runtimePreviewEnabled=True,
    runtimeBinding=dict(registryId='chapter-04',bundle='level-kitchen',scene='prefabs/chapters/Level004',scenePresentation='cover-pan'),
    orderWaves=[dict(id='staggered-schedule',orders=orders)],trayCapacity=7,
    completion=dict(type='all-orders',requiredCategories=[c['id'] for c in props['categories']],keyPropAssetIds=[],collectibleCount=len(itemsrows)))
level['production'].update(scene='assembled',props='configured');write(folder/'level.json',level)
assert sha(SOURCE)==source_hash
report=dict(version=1,sourceMode=MODE,sourcePSD=relative(SOURCE),sourceSHA256=source_hash,bundle='level-kitchen',scenePrefab=relative(PF),
    designSize=[W,H],sceneScale=[1,1,1],outputDirectory=relative(O),backgroundAssetKey=bgkey,backgroundUnmodified=True,textureResizeApplied=False,
    alphaPaddingCropped=True,collectibleInstances=len(itemsrows),furnitureInstances=len(furniture),stock=stock,assets=list(assets.values()),layers=itemsrows,furniture=furniture,
    orders=orders,partialLayers=sum(r['partial'] for r in itemsrows),scenePixelMeanError=float(diff.mean()),scenePixelMaxError=int(diff.max()),
    scenePresentation='cover-pan',textureBytes=sum((R/a['file']).stat().st_size for a in assets.values()),backupDirectory=relative(snapshot))
write(REPORT,report);write(O/'项目导入清单.json',report)
with (O/'项目导入坐标.csv').open('w',encoding='utf-8-sig',newline='') as f:
    writer=csv.writer(f);writer.writerow(['ID','名称','类型','分类','X','Y','宽','高','资产路径'])
    for r in furniture+itemsrows:writer.writerow([r['id'],r['name'],r['role'],r['sourceGroup'],*r['box'],assets[r['assetKey']]['file']])
print(json.dumps(dict(installed=True,canvas=[W,H],props=len(itemsrows),fixedFurniture=len(furniture),textures=len(assets),stock=stock,orders=len(orders),additionalScaling=False),ensure_ascii=False),flush=True)
