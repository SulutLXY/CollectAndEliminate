"""Import only the visible retained layers of the user's saved Level006 PSD."""
from pathlib import Path
import argparse,collections,copy,csv,hashlib,json,math,re,shutil,runpy
import cv2,numpy as np
R=Path(__file__).resolve().parents[1]
exec(compile((R/'tools/import-ui-psd.py').read_text(encoding='utf-8').split('\nPAGES=')[0],str(R/'tools/import-ui-psd.py'),'exec'))
parser=argparse.ArgumentParser();parser.add_argument('--force',action='store_true');parser.add_argument('--source',default='D:/AppData/WeixinSave/xwechat_files/wxid_ms7vi7fri1g321_9354/msg/file/2026-12/拾遗司_产科失物招领_道具独立拆层01.psd');args=parser.parse_args()
O=R/'outputs/Level006_产科失物招领_PSD导入';O.mkdir(exist_ok=True);UPSTREAM=Path(args.source).resolve()
B=R/'assets/bundles/LevelPart/level-maternity';PF=B/'prefabs/chapters/Level006.prefab';REPORT=R/'docs/generated/maternity-import.json';MODE='native-maternity-psd-v1'
common=runpy.run_path(str(R/'tools/maternity-psd-common.py'));NAMES=common['CATEGORY_NAMES']
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p):return p.relative_to(R).as_posix()
source_hash=sha(UPSTREAM)
current=read(REPORT) if REPORT.exists() else {}
if not args.force and (current.get('sourceSHA256')==source_hash or (current.get('sourceMode')=='complete-maternity-atlases-v2' and current.get('originalUserSHA256')==source_hash)):
    print('The unchanged maternity PSD is already imported; current prefab edits were preserved.');raise SystemExit(0)
if PF.exists() and not REPORT.exists():raise AssertionError('An existing untracked Level006 prefab needs review before replacement.')
SOURCE=O/'源PSD'/source_hash[:12]/UPSTREAM.name;SOURCE.parent.mkdir(parents=True,exist_ok=True)
if not SOURCE.exists():shutil.copyfile(UPSTREAM,SOURCE)
assert sha(SOURCE)==source_hash
psd=PSDImage.open(SOURCE);W,H=psd.size;assert (W,H)==(2000,2000)
inspection=O/'原PSD图层检查.json';preview=O/'原PSD合成预览.png'
if not inspection.exists() or read(inspection)['sourceSHA256']!=source_hash or not preview.exists():
    psd.composite(ignore_preview=True).convert('RGB').save(preview)
    write(inspection,dict(sourcePSD=str(UPSTREAM),sourceSHA256=source_hash,canvas=[W,H]))
background=next(l for l in psd if l.name=='图一 原始底图');foreground=next(l for l in psd if l.name=='组 1');assert background.visible and foreground.visible and background.bbox==(0,0,W,H)
exportroot=O/'用户PSD项目导出'/source_hash[:12];exportroot.mkdir(parents=True,exist_ok=True);images={};assets={};rows=[];excluded=[]
def export(layer,key):
    assert layer.kind=='pixel' and layer.opacity==255,(layer.name,layer.kind,layer.opacity)
    image=layer.topil().convert('RGBA');image.putalpha(layer.composite(viewport=layer.bbox,force=True).getchannel('A'));crop=image.getchannel('A').getbbox();assert crop,layer.name;image=image.crop(crop);x,y=layer.left+crop[0],layer.top+crop[1]
    assert 0<=x<x+image.width<=W and 0<=y<y+image.height<=H,layer.name
    path=exportroot/(key+'.png');path.parent.mkdir(parents=True,exist_ok=True);image.save(path,optimize=True);runtime=B/'textures'/(key+'.png');frame=uid(rel(runtime))+'@f9941'
    assets[key]=dict(assetKey=key,path=runtime.relative_to(B).with_suffix('').as_posix(),file=rel(runtime),spriteFrame=frame,nativePsdLayer=layer.name,textureSize=list(image.size),exportPNG=rel(path),pixelSHA256=hashlib.sha256(image.tobytes()).hexdigest(),instances=[]);images[key]=image
    return dict(box=[x,y,*image.size],sourceBounds=list(layer.bbox),alphaCrop=list(crop))
bgkey='backgrounds/maternity-v1';assert export(background,bgkey)['box']==[0,0,W,H]
selected,excluded=common['numbered_layers'](psd)
for selected_row in selected:
    layer=selected_row['layer'];index=selected_row['index'];name=selected_row['name'];kind=selected_row['kind'];group=NAMES[kind]
    itemid=f'level006-{index:03d}';key=f'props/{kind}/source-v1/{index:03d}_{name}';bounds=export(layer,key);im=images[key]
    contours,_=cv2.findContours(np.uint8(np.array(im.getchannel('A'))>90),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE);polys=[cv2.approxPolyDP(c,.5,True).reshape(-1,2) for c in contours if cv2.contourArea(c)>1]
    shape=[[round(float(v),7) for x,y in poly for v in (x/im.width,y/im.height)] for poly in polys if len(poly)>=3];assert shape,layer.name
    x,y,w,h=bounds['box'];clipped=x==0 or y==0 or x+w>=W-1 or y+h>=H-1
    rows.append(dict(id=itemid,index=index,name=name,nodeName=layer.name,sourceLayer=layer.name,sourcePath=selected_row['sourcePath'],sourceGroup=group,kind=kind,role='item',assetKey=key,**bounds,rotationDegrees=0,shape=shape,partial=clipped,frameClipped=clipped,occlusionReview='pending',artStatus='native-psd-cutout',uniformPixelToScene=1));assets[key]['instances'].append(itemid)
assert rows and len({r['id'] for r in rows})==len(rows)
# PSD raster layers already resolve occlusion; retain its current stacking order.
stock=dict(collections.Counter(r['kind'] for r in rows));quantities={}
for kind,n in stock.items():
    count=max(1,min(n//3,math.ceil(n/4)));q,extra=divmod(n,count);quantities[kind]=[q+(j>=count-extra) for j in range(count)];assert min(quantities[kind])>=3,(kind,'Too few retained props for the existing order rules')
todo=copy.deepcopy(quantities);orders=[]
while any(todo.values()):
    choices=[k for k,v in todo.items() if v and k not in [o['kind'] for o in orders[-2:]]];assert choices;kind=max(choices,key=lambda k:len(todo[k]));batch=len(quantities[kind])-len(todo[kind])+1;orders.append(dict(id=f'maternity-{kind}-{batch}',kind=kind,required=todo[kind].pop(0)))
canvas=images[bgkey].copy()
for row in rows:canvas.alpha_composite(images[row['assetKey']],tuple(row['box'][:2]))
diff=np.abs(np.array(canvas.convert('RGB')).astype(int)-np.array(Image.open(O/'原PSD合成预览.png').convert('RGB')).astype(int));assert diff.mean()<.7,('Current PSD reconstruction mismatch',float(diff.mean()));canvas.convert('RGB').save(exportroot/'项目原尺寸拼回预览.png');assert sha(SOURCE)==source_hash
snapshot=exportroot/'导入前项目快照'
if snapshot.exists():
    suffix=1
    while (exportroot/f'导入前项目快照_{suffix:02d}').exists():suffix+=1
    snapshot=exportroot/f'导入前项目快照_{suffix:02d}'
snapshot.mkdir()
for name in ['configs/levels/chapters/chapter-06.json','configs/levels/registry.json','configs/campaigns/human-unclaimed-v2/assets.json','configs/build/web-mobile.json','configs/build/bytedance-mini-game.json','docs/generated/campaign-100/audit.json']:
    p=R/name
    if p.exists():
        dest=snapshot/name
        if not dest.exists():dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,dest)
if not (snapshot/'production-level-006').exists():shutil.copytree(R/'configs/campaigns/human-unclaimed-v2/levels/level-006',snapshot/'production-level-006')
if B.exists() and not (snapshot/'level-maternity').exists():shutil.copytree(B,snapshot/'level-maternity')
lockfile=snapshot/'existing-level-assets-SHA256.json'
if not lockfile.exists():
    locks={rel(p):sha(p) for bundle in ('level-warehouse','level-restaurant','level-livestream','level-kitchen','level-car') for p in (R/'assets/bundles/LevelPart'/bundle).rglob('*') if p.is_file()};write(lockfile,locks)
previous=read(REPORT) if REPORT.exists() else None
dirs(B);bm=read(Path(str(B)+'.meta'));bm['userData'].update(isBundle=True,bundleName='level-maternity',priority=7,bundleConfigID='local-subpackage');write(Path(str(B)+'.meta'),bm)
for key,a in assets.items():
    p=R/a['file'];dirs(p.parent);shutil.copyfile(R/a['exportPNG'],p);assert image_meta(p,images[key].size)==a['spriteFrame'];m=read(Path(str(p)+'.meta'));w,h=images[key].size;m['userData']['fixAlphaTransparencyArtifacts']=True;m['subMetas']['f9941']['userData'].update(width=w,height=h,rawWidth=w,rawHeight=h,trimX=0,trimY=0,offsetX=0,offsetY=0,packable=False);m['subMetas']['6c48a']['userData']['mipfilter']='linear';write(Path(str(p)+'.meta'),m)
binding_type=next(c['__type__'] for c in read(R/'assets/bundles/LevelPart/level-livestream/prefabs/chapters/Level003.prefab') if c.get('role')=='item');prefab=Prefab('Level006');prefab.data[prefab.data[prefab.root]['_components'][0]['__id__']]['_contentSize'].update(width=W,height=H);prefab.data[prefab.root]['__editorExtras__'].update(sourcePSD=rel(SOURCE),sourceSHA256=source_hash,sceneSize=[W,H],layoutAuthority='user-psd',spriteRevision=MODE)
groups={name:prefab.node(name,prefab.root,0,0,W,H) for name in ('Background','Furniture','Items','Hotspots','StoryAnchors','Effects')}
def sprite(name,parent,box,key,itemid,role):
    x,y,w,h=box;prefab.sprite(name,parent,[x+375-W/2,y+834-H/2,w,h],assets[key]['spriteFrame']);node=prefab.data[parent]['_children'][-1]['__id__'];prefab.component(node,dict(__type__=binding_type,id=itemid,role=role,assetKey=key))
sprite('产科失物招领_固定背景',groups['Background'],[0,0,W,H],bgkey,'level006-background','background')
for row in rows:sprite(row['nodeName'],groups['Items'],row['box'],row['assetKey'],row['id'],'item')
dirs(PF.parent);prefab.save(PF)
production=R/'configs/campaigns/human-unclaimed-v2';folder=production/'levels/level-006';level=read(folder/'level.json');title='产科失物招领';cfg=read(R/'configs/levels/chapters/chapter-04.json');cfg.update(id='chapter-06',items=[{k:r[k] for k in ('id','assetKey','kind','name','shape')} for r in rows],orders=orders,storyManagedBy='maternity-scene-v1',storyStatus='scene-integration-placeholder')
cfg['story'].update(id=6,title=title,room='产科失物招领处',atmosphere='夜间候诊区',furniture=[],client='失物招领登记员',remark='整理失物招领处的母婴用品与随身物件，按工单分类交付。',kindNames={k:NAMES[k] for k in stock},chain=None,phaseComplete=False,essentialId=None,essentialName=None,relicId=None,awakening=[],specials=[],provisionalInventory=False,
    intro=[dict(speaker='牛头',text='失物按工单分类登记，先清点容易拿到的物件。',portrait='bull-head:recite'),dict(speaker='马面',text='拖动画面检查四周，暂存栏只有七格。',portrait='horse-face:scratch_head')],ending=[dict(speaker='牛头',text='物件清点完毕，搬运单已签收。',portrait='bull-head:stamp')])
write(R/'configs/levels/chapters/chapter-06.json',cfg);dirs(B/'configs');write(B/'configs/chapter-06.json',cfg);meta(B/'configs/chapter-06.json','json','1.0.0');write(B/'configs/scene-items.json',dict(version=1,id='maternity-level-006',stock=stock,items=cfg['items']));meta(B/'configs/scene-items.json','json','1.0.0')
registry=read(R/'configs/levels/registry.json');entry=dict(id='chapter-06',slotId=6,title=title,relicId=None,progressId=6,mode='collection',uiProfile='collection',scene=dict(bundle='level-maternity',path='prefabs/chapters/Level006'),config=dict(bundle='level-maternity',path='configs/chapter-06'),designSize=[W,H],scenePresentation='native-pan');registry['levels']=[e for e in registry['levels'] if e['id']!='chapter-06']+[entry];write(R/'configs/levels/registry.json',registry)
write(R/'configs/levels/maternity-collection.json',dict(version=1,sourcePSD=rel(SOURCE),sourceSHA256=source_hash,sceneSize=[W,H],rootScale=[1,1,1],orderBatchSize=dict(min=3,max=7),orderQuantities=quantities,layoutAuthority='scene-prefab',partialArtworkMarked=True,artWorkflow=MODE))
write(R/'configs/art/maternity-sprite-revision.json',dict(version=MODE,sourcePSD=rel(SOURCE),sourceSHA256=source_hash,designSize=[W,H],nativePixelScale=1,hiddenPartsRedrawn=False,exportedSprites=len(rows),partialLayers=sum(r['partial'] for r in rows)))
ledger=read(production/'assets.json');prefix=rel(B/'textures')+'/';ledger['entries']=[e for e in ledger['entries'] if not e.get('path','').startswith(prefix)];assetid=lambda key:'maternity-'+uid(key)[:12]
for key,a in assets.items():ledger['entries'].append(dict(id=assetid(key),kind='maternity-texture',name=key,path=a['file'],status='imported',required=True,reuseOf=None,reviewStatus='source-cutout-partial-review-required' if any(r['partial'] and r['assetKey']==key for r in rows) else 'assembled',spriteFrame=a['spriteFrame'],sourcePsd=rel(SOURCE)))
next(e for e in ledger['entries'] if e['id']=='level-006-scene-prefab').update(path=rel(PF),status='imported',reviewStatus='assembled');write(production/'assets.json',ledger)
scene=read(folder/'scene.json');scene.update(designSize=[W,H],designSizeStatus='confirmed',sourcePsd=rel(SOURCE),backgroundAssetId=assetid(bgkey),variantAssetIds=[]);write(folder/'scene.json',scene)
props=read(folder/'props.json');props.update(categories=[dict(id='maternity-category-'+k,kind=k,name=NAMES[k],assetIds=[assetid(key) for key in assets if key.startswith('props/'+k+'/')],variants=[],instanceCount=n,orderQuantity=n,matchingPolicy='primary-kind',layoutStatus='assembled',notes='按用户PSD原像素、位置与图层顺序导出；本轮未补绘遮挡部分，完整度待后续复核。') for k,n in stock.items()],instances=[dict(id=r['id'],assetKey=r['assetKey'],assetId=assetid(r['assetKey']),categoryKind=r['kind'],role='item',shape=r['shape']) for r in rows]);write(folder/'props.json',props)
level.update(runtimeTitle=title,status='scene-assembled',runtimePreviewEnabled=True,runtimeBinding=dict(registryId='chapter-06',bundle='level-maternity',scene='prefabs/chapters/Level006',scenePresentation='native-pan'),orderWaves=[dict(id='staggered-schedule',orders=orders)],trayCapacity=7,completion=dict(type='all-orders',requiredCategories=[c['id'] for c in props['categories']],keyPropAssetIds=[],collectibleCount=len(rows)));level['production'].update(scene='assembled',props='configured');write(folder/'level.json',level)
# Future reimports may remove sprites; delete only superseded files with no live references.
removed=[]
if previous:
    text='\n'.join(p.read_text(encoding='utf-8',errors='replace') for ext in ('*.prefab','*.scene') for p in (R/'assets').rglob(ext));wanted={a['file'] for a in assets.values()}
    for a in previous['assets']:
        if a['file'] in wanted:continue
        assert a['spriteFrame'] not in text;target=(R/a['file']).resolve();assert target.is_relative_to((B/'textures').resolve());target.unlink();Path(str(target)+'.meta').unlink();removed.append(a['file'])
assert sha(SOURCE)==sha(UPSTREAM)==source_hash
retained={r['index'] for r in rows};missing=sorted(set(range(1,max(retained)+1))-retained);deleted=[]
report=dict(version=1,sourceMode=MODE,sourcePSD=rel(SOURCE),sourceSHA256=source_hash,upstreamSourcePSD=str(UPSTREAM),upstreamSourceSHA256=source_hash,sourceBackgroundLayer=background.name,sourceForegroundGroup=foreground.name,missingOriginalNumbers=missing,occlusionReviewPending=len(rows),hiddenPartsRedrawn=False,bundle='level-maternity',scenePrefab=rel(PF),designSize=[W,H],sceneScale=[1,1,1],outputDirectory=rel(exportroot),backgroundAssetKey=bgkey,backgroundUnmodified=True,textureResizeApplied=False,alphaPaddingCropped=True,collectibleInstances=len(rows),furnitureInstances=0,stock=stock,assets=list(assets.values()),layers=rows,furniture=[],orders=orders,partialLayers=sum(r['partial'] for r in rows),scenePixelMeanError=float(diff.mean()),scenePixelMaxError=int(diff.max()),scenePresentation='native-pan',textureBytes=sum((R/a['file']).stat().st_size for a in assets.values()),backupDirectory=rel(snapshot),deletedFromOriginalPSD=deleted,hiddenLayersExcluded=excluded,removedOldTextures=removed)
report['sourcePreviewSHA256']=sha(O/'原PSD合成预览.png')
write(REPORT,report);write(exportroot/'项目导入清单.json',report)
with (exportroot/'项目导入坐标.csv').open('w',encoding='utf-8-sig',newline='') as f:
    writer=csv.writer(f);writer.writerow(['ID','名称','分类','X','Y','宽','高','资源路径'])
    for r in rows:writer.writerow([r['id'],r['name'],r['sourceGroup'],*r['box'],assets[r['assetKey']]['file']])
print(json.dumps(dict(installed=True,canvas=[W,H],props=len(rows),textures=len(assets),missingOriginalNumbers=missing,stock=stock,orders=len(orders),additionalScaling=False),ensure_ascii=True),flush=True)
