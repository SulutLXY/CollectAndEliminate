"""Export the current user PSD and replace Level003 at its authored pixel size."""
from pathlib import Path
import argparse,collections,copy,csv,hashlib,json,math,re,shutil
import cv2,numpy as np

R=Path(__file__).resolve().parents[1]
exec(compile((R/'tools/import-ui-psd.py').read_text(encoding='utf-8').split('\nPAGES=')[0],str(R/'tools/import-ui-psd.py'),'exec'))
parser=argparse.ArgumentParser()
parser.add_argument('--apply',action='store_true')
parser.add_argument('--force',action='store_true',help='Explicitly reapply an unchanged PSD over scene edits.')
args=parser.parse_args()
SOURCE=R/'outputs/Level003_新版客厅_双图切图/Level003_新版客厅_原尺寸分层.psd'
B=R/'assets/bundles/LevelPart/level-livestream';PF=B/'prefabs/chapters/Level003.prefab'
REPORT=R/'docs/generated/livestream-import.json'
MODE='native-livingroom-psd-v2'
CATEGORIES={'包装收纳':'package','书本纸件':'paper','布艺衣物':'textile','餐具厨具':'kitchen','电子工具':'tool','宠物用品':'pet'}
NAMES={value:key for key,value in CATEGORIES.items()}
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def relative(p):return p.relative_to(R).as_posix()

source_hash=sha(SOURCE);psd=PSDImage.open(SOURCE);W,H=psd.size
if args.apply and not args.force and REPORT.exists():
    previous=read(REPORT)
    if previous.get('sourceMode','').startswith('prefab-authority-livingroom-') and previous.get('originalUserSHA256')==source_hash:
        print('Unchanged original PSD: preserved the user-edited prefab, asset cleanup and independent garments.');raise SystemExit(0)
O=R/f'outputs/Level003_新版客厅_{W}x{H}入库';O.mkdir(parents=True,exist_ok=True)
background=next(layer for layer in psd if layer.name.startswith('00_'))
foreground=next(layer for layer in psd if layer.name.startswith('20_'))
assert background.visible and foreground.visible
assert background.bbox==(0,0,W,H)
images={};assets={};rows=[]

def export(layer,key,kind):
    assert layer.kind=='pixel' and layer.opacity==255,layer.name
    image=layer.topil().convert('RGBA')
    image.putalpha(layer.composite(viewport=layer.bbox,force=True).getchannel('A'))
    crop=image.getchannel('A').getbbox();assert crop,layer.name
    image=image.crop(crop)
    x,y=layer.left+crop[0],layer.top+crop[1]
    assert x>=0 and y>=0 and x+image.width<=W and y+image.height<=H,layer.name
    folder=O/'透明PNG'/NAMES.get(kind,'背景')
    folder.mkdir(parents=True,exist_ok=True)
    exported=folder/(key.split('/')[-1]+'.png');image.save(exported,optimize=True)
    runtime=B/'textures'/(key+'.png')
    frame=uid(relative(runtime))+'@f9941'
    assets[key]=dict(assetKey=key,path=runtime.relative_to(B).with_suffix('').as_posix(),
                     file=relative(runtime),spriteFrame=frame,nativePsdLayer=layer.name,
                     textureSize=list(image.size),exportPNG=relative(exported),
                     pixelSHA256=hashlib.sha256(image.tobytes()).hexdigest(),instances=[])
    images[key]=image
    return dict(box=[x,y,*image.size],sourceBounds=list(layer.bbox),alphaCrop=list(crop))

bgkey='backgrounds/livingroom-v2';bgrow=export(background,bgkey,'background')
assert bgrow['box']==[0,0,W,H]
for group in foreground:
    if not group.visible:continue
    assert group.name in CATEGORIES and group.opacity==255,group.name
    kind=CATEGORIES[group.name]
    for layer in group:
        if not layer.visible:continue
        match=re.match(r'^(\d{3})_(.*?)(?:__.*)?$',layer.name);assert match,layer.name
        index=int(match[1]);name=match[2]
        key=f'props/{kind}/livingroom-v2/{index:03d}_{name}'
        bounds=export(layer,key,kind);im=images[key]
        contours,_=cv2.findContours(np.uint8(np.array(im.getchannel('A'))>90),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
        polys=[cv2.approxPolyDP(contour,.65,True).reshape(-1,2) for contour in contours if cv2.contourArea(contour)>1]
        shape=[[round(float(v),6) for px,py in poly for v in (px/im.width,py/im.height)] for poly in polys if len(poly)>=3]
        assert shape,layer.name
        item_id=f'level003-{index:03d}'
        rows.append(dict(id=item_id,index=index,name=name,nodeName=layer.name,sourceLayer=layer.name,
                         sourceGroup=group.name,kind=kind,assetKey=key,**bounds,rotationDegrees=0,
                         shape=shape,partial='待补全' in layer.name,uniformPixelToScene=1))
        assets[key]['instances'].append(item_id)
assert rows and len({row['id'] for row in rows})==len(rows)
stock=dict(collections.Counter(row['kind'] for row in rows));quantities={}
for kind,n in stock.items():
    count=max(1,math.ceil(n/7));base,extra=divmod(n,count)
    quantities[kind]=[base+(i>=count-extra) for i in range(count)]
orders=[dict(id=f'livestream-{kind}-{wave+1}',kind=kind,required=counts[wave])
        for wave in range(max(map(len,quantities.values()))) for kind,counts in quantities.items() if wave<len(counts)]
canvas=images[bgkey].copy()
for row in rows:canvas.alpha_composite(images[row['assetKey']],tuple(row['box'][:2]))
canvas.convert('RGB').save(O/'项目原尺寸拼回预览.png')
expected=np.array(psd.composite(ignore_preview=True).convert('RGB'))
diff=np.abs(np.array(canvas.convert('RGB')).astype(int)-expected.astype(int))
assert diff.mean()<.6,('PSD layer reconstruction',float(diff.mean()))
assert sha(SOURCE)==source_hash,'PSD changed during export; rerun from the saved document.'
report=dict(version=2,sourceMode=MODE,sourcePSD=relative(SOURCE),sourceSHA256=source_hash,
            bundle='level-livestream',scenePrefab=relative(PF),designSize=[W,H],sceneScale=[1,1,1],
            outputDirectory=relative(O),backgroundAssetKey=bgkey,backgroundUnmodified=True,
            textureResizeApplied=False,alphaPaddingCropped=True,collectibleInstances=len(rows),
            sharedStyles=len(assets),stock=stock,assets=list(assets.values()),layers=rows,
            orders=orders,partialLayers=sum(row['partial'] for row in rows),
            scenePixelMeanError=float(diff.mean()),scenePixelMaxError=int(diff.max()))
write(O/'当前PSD原尺寸导出清单.json',report)
with (O/'当前PSD图层与资源坐标.csv').open('w',encoding='utf-8-sig',newline='') as f:
    writer=csv.writer(f);writer.writerow(['实例ID','PSD图层','分类','X','Y','宽','高','仅可见部分待补全','输出PNG','项目PNG'])
    for row in rows:
        asset=assets[row['assetKey']]
        writer.writerow([row['id'],row['sourceLayer'],NAMES[row['kind']],*row['box'],row['partial'],asset['exportPNG'],asset['file']])
write(O/'分类与订单.json',dict(stock=stock,quantities=quantities,orders=orders))
partial=[row for row in rows if row['partial']]
(O/'遮挡待补全清单.md').write_text('当前PSD内保留的可见部分标记；本次未补画隐藏表面。\n\n'+'\n'.join('- '+row['sourceLayer'] for row in partial)+'\n',encoding='utf-8')
if not args.apply:
    print(json.dumps(dict(staged=True,canvas=[W,H],props=len(rows),PNGs=len(assets),partial=len(partial),output=relative(O)),ensure_ascii=False));raise SystemExit(0)
previous=read(REPORT)
if (previous.get('sourceMode')=='complete-livingroom-atlases-v3' or previous.get('sourceMode','').startswith('prefab-authority-livingroom-')) and previous.get('originalUserSHA256')==source_hash and not args.force:
    print('The unchanged user PSD already has complete repainted assets; kept complete sprites and current scene edits.');raise SystemExit(0)
if previous.get('sourceMode')==MODE and previous.get('sourceSHA256')==source_hash and not args.force:
    print('PSD already imported; kept current scene edits. Use --force to explicitly reapply.');raise SystemExit(0)

# Keep the prior third-level state locally; other levels and their pending edits are not copied back.
snapshot=O/('替换前快照_'+sha(PF)[:12]);snapshot.mkdir(exist_ok=True)
if not (snapshot/'level-livestream').exists():shutil.copytree(B,snapshot/'level-livestream')
backup_files=[REPORT,R/'configs/levels/chapters/chapter-03.json',R/'configs/levels/registry.json',
              R/'configs/levels/livestream-collection.json',R/'configs/art/livestream-sprite-revision.json',
              R/'configs/campaigns/human-unclaimed-v2/assets.json',R/'configs/assets/image-formats.json']
backup_files+=list((R/'configs/campaigns/human-unclaimed-v2/levels/level-003').glob('*.json'))
for path in backup_files:
    target=snapshot/'project-configs'/path.relative_to(R)
    if not target.exists():target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(path,target)
old_prefab=read(PF);binding_type=next(obj['__type__'] for obj in old_prefab if obj.get('role')=='item')
old_files=list((B/'textures').rglob('*.png'))+list((B/'textures').rglob('*.jpg'))+list((B/'textures').rglob('*.jpeg'))
old_frames={}
for path in old_files:
    metadata=Path(str(path)+'.meta')
    old_frames[path]=read(metadata)['uuid']+'@f9941' if metadata.exists() else None
external=[]
for ext in ('*.prefab','*.scene','*.json'):
    for path in (R/'assets').rglob(ext):
        if path==PF or path.is_relative_to(B/'configs'):continue
        external.append(path.read_text(encoding='utf-8',errors='replace'))
external='\n'.join(external)

for asset in assets.values():
    target=R/asset['file'];dirs(target.parent);shutil.copyfile(R/asset['exportPNG'],target)
    frame=image_meta(target,images[asset['assetKey']].size)
    assert frame==asset['spriteFrame']
    metadata=read(Path(str(target)+'.meta'));metadata['userData']['fixAlphaTransparencyArtifacts']=True
    data=metadata['subMetas']['f9941']['userData'];w,h=asset['textureSize']
    data.update(width=w,height=h,rawWidth=w,rawHeight=h,trimX=0,trimY=0,offsetX=0,offsetY=0,packable=False)
    metadata['subMetas']['6c48a']['userData']['mipfilter']='linear'
    write(Path(str(target)+'.meta'),metadata)

p=Prefab('Level003');p.data[p.data[p.root]['_components'][0]['__id__']]['_contentSize'].update(width=W,height=H)
p.data[p.root]['__editorExtras__'].update(sourcePSD=relative(SOURCE),sourceSHA256=source_hash,
    sceneSize=[W,H],layoutAuthority='user-edited-psd',spriteRevision=MODE)
groups={name:p.node(name,p.root,0,0,W,H) for name in ('Background','Furniture','Items','Hotspots','StoryAnchors','Effects')}
def sprite(name,parent,box,key,item_id,role):
    x,y,w,h=box;p.sprite(name,parent,[x+375-W/2,y+834-H/2,w,h],assets[key]['spriteFrame'])
    node=p.data[parent]['_children'][-1]['__id__']
    p.component(node,dict(__type__=binding_type,id=item_id,role=role,assetKey=key))
sprite('新版客厅_背景',groups['Background'],[0,0,W,H],bgkey,'level003-background','background')
for row in rows:sprite(row['nodeName'],groups['Items'],row['box'],row['assetKey'],row['id'],'item')
assert sha(SOURCE)==source_hash,'PSD changed before installation; export it again.'
p.save(PF)
items=[{key:row[key] for key in ('id','assetKey','kind','name','shape')} for row in rows]
cfg=read(R/'configs/levels/chapters/chapter-03.json')
cfg.update(items=items,orders=orders,storyManagedBy='livingroom-scene-v2')
cfg['story']['kindNames']=NAMES
cfg['story']['remark']='包装、书本、布艺、厨具、电子工具与宠物用品按类别分箱交付。'
for line in cfg['story'].get('intro',[]):
    if '摄影设备' in line['text']:line['text']='第三张搬家单，客厅的物件按包装、书本、布艺、厨具、电子工具和宠物用品分箱，照工单交付。'
write(R/'configs/levels/chapters/chapter-03.json',cfg);write(B/'configs/chapter-03.json',cfg)
write(B/'configs/scene-items.json',dict(version=2,id='livestream-level-003',stock=stock,items=items))
registry=read(R/'configs/levels/registry.json');entry=next(e for e in registry['levels'] if e['id']=='chapter-03')
entry['designSize']=[W,H];write(R/'configs/levels/registry.json',registry)
write(R/'configs/levels/livestream-collection.json',dict(version=2,sourcePSD=relative(SOURCE),sourceSHA256=source_hash,
    sceneSize=[W,H],rootScale=[1,1,1],orderBatchSize=dict(min=3,max=7),orderQuantities=quantities,
    orderPriority=list(stock),layoutAuthority='scene-prefab',partialArtworkMarked=bool(partial),artWorkflow=MODE))
write(R/'configs/art/livestream-sprite-revision.json',dict(version=MODE,sourcePSD=relative(SOURCE),
    sourceSHA256=source_hash,sourceMode=MODE,designSize=[W,H],hiddenPartsRedrawn=False,
    partialLayers=len(partial),nativePixelScale=1,exportedSprites=len(rows)))
production=R/'configs/campaigns/human-unclaimed-v2';folder=production/'levels/level-003'
ledger=read(production/'assets.json')
prefix=relative(B/'textures')+'/'
ledger['entries']=[e for e in ledger['entries'] if not e.get('path','').startswith(prefix)]
asset_id=lambda key:'livestream-'+uid(key)[:12]
for key,asset in assets.items():
    ledger['entries'].append(dict(id=asset_id(key),kind='livestream-texture',name=key,path=asset['file'],
        status='imported',required=True,reuseOf=None,
        reviewStatus='source-cutout-partial-review-required' if any(r['partial'] and r['assetKey']==key for r in rows) else 'assembled',
        spriteFrame=asset['spriteFrame'],sourcePsd=relative(SOURCE)))
next(e for e in ledger['entries'] if e['id']=='level-003-scene-prefab').update(path=relative(PF),status='imported',reviewStatus='assembled')
write(production/'assets.json',ledger)
scene=read(folder/'scene.json');scene.update(designSize=[W,H],designSizeStatus='confirmed',sourcePsd=relative(SOURCE),backgroundAssetId=asset_id(bgkey),variantAssetIds=[])
write(folder/'scene.json',scene)
props=read(folder/'props.json');props.update(categories=[dict(id='livestream-category-'+kind,kind=kind,name=NAMES[kind],
    assetIds=[asset_id(key) for key in assets if key.startswith('props/'+kind+'/')],variants=[],instanceCount=n,
    orderQuantity=n,matchingPolicy='primary-kind',layoutStatus='assembled',notes='按当前用户PSD原尺寸导出；可见部分待补全标记保留。') for kind,n in stock.items()],
    instances=[dict(id=r['id'],assetKey=r['assetKey'],assetId=asset_id(r['assetKey']),categoryKind=r['kind'],role='item',shape=r['shape']) for r in rows])
write(folder/'props.json',props)
level=read(folder/'level.json');level.update(status='scene-assembled',runtimePreviewEnabled=True,orderWaves=[dict(id='staggered-schedule',orders=orders)])
level['runtimeBinding']['scenePresentation']=entry['scenePresentation']
level['completion'].update(requiredCategories=[c['id'] for c in props['categories']],collectibleCount=len(rows))
write(folder/'level.json',level)

keep={str((R/a['file']).resolve()) for a in assets.values()};removed=[];retained=[]
texture_root=(B/'textures').resolve()
for path in old_files:
    resolved=path.resolve();assert resolved.is_relative_to(texture_root)
    if str(resolved) in keep:continue
    if old_frames[path] and old_frames[path] in external:
        retained.append(relative(path));continue
    path.unlink();metadata=Path(str(path)+'.meta')
    if metadata.exists():metadata.unlink()
    removed.append(relative(path))
formats_path=R/'configs/assets/image-formats.json';formats=read(formats_path)
formats['backgrounds']={k:v for k,v in formats['backgrounds'].items() if v not in removed}
write(formats_path,formats)
for directory in sorted(texture_root.rglob('*'),key=lambda p:len(p.parts),reverse=True):
    if directory.is_dir() and not any(directory.iterdir()):
        assert directory.resolve().is_relative_to(texture_root)
        directory.rmdir();metadata=Path(str(directory)+'.meta')
        if metadata.exists():metadata.unlink()
report.update(textureBytes=sum((R/a['file']).stat().st_size for a in assets.values()),
    previousDesignSize=previous.get('designSize'),replacedOldCollectibles=previous.get('collectibleInstances'),
    removedOldTextureFiles=removed,retainedSharedTextureFiles=retained,backupDirectory=relative(snapshot),
    scenePresentation=entry['scenePresentation'])
write(REPORT,report);write(O/'当前PSD原尺寸导出清单.json',report)
(O/'交付说明.md').write_text(f'当前PSD入库：{W}×{H}，道具{len(rows)}个、背景1张。\n\n所有道具使用PSD当前图层的原生像素，只裁外围透明边，不再次缩放。CSV的X/Y从画布左上角计；项目预设转换为画布中心坐标。\n\n{len(partial)}个图层保留原PSD“可见部分／待补全”标记，本次未补画隐藏表面。第三关沿用现有{entry["scenePresentation"]}展示方式。\n\n旧第三关素材和配置备份：{relative(snapshot)}。\n',encoding='utf-8')
assert sha(SOURCE)==source_hash,'Source PSD was modified during installation.'
print(json.dumps(dict(installed=True,designSize=[W,H],props=len(rows),textures=len(assets),partial=len(partial),
    stock=stock,removedOldTextures=len(removed),retainedSharedTextures=len(retained),sourcePSDUnmodified=True,output=relative(O)),ensure_ascii=False),flush=True)
