"""Replace the 126 maternity cutouts with whole-object art, keeping live centers."""
from pathlib import Path
import collections,copy,hashlib,json,math,shutil
import cv2,numpy as np
R=Path(__file__).resolve().parents[1]
exec(compile((R/'tools/import-ui-psd.py').read_text(encoding='utf-8').split('\nPAGES=')[0],str(R/'tools/import-ui-psd.py'),'exec'))
from psd_tools.api.layers import Group,PixelLayer
O=R/'outputs/Level006_产科失物招领_完整道具重绘';B=R/'assets/bundles/LevelPart/level-maternity';PF=B/'prefabs/chapters/Level006.prefab'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
manifest=read(O/'完整重绘切图清单.json');assert len(manifest['items'])==126 and len(manifest['atlases'])==18 and not manifest['issues'],manifest['issues']
report=read(R/'docs/generated/maternity-import.json');assert report['sourceMode']=='prefab-authority-maternity-cleanup-v1','This migration requires the current native cutout version.'
user_source=R/report['sourcePSD'];assert sha(user_source)==report['sourceSHA256']
plan=read(O/'重绘分组与尺寸策略.json');assert sha(PF)==plan['prefabSHA256'],'Prefab changed after repaint inventory; preserve current edits before migration.'
cfg=read(R/'configs/levels/chapters/chapter-06.json');pf=read(PF);before=copy.deepcopy(pf)
bindings={b['id']:b for b in pf if b.get('role')=='item'};assert set(bindings)=={a['id'] for a in manifest['items']}
rows={r['id']:r for r in report['layers']};items={r['id']:r for r in cfg['items']};oldassets={a['assetKey']:a for a in report['assets']};assets={};images={};changes=[]
bgkey=report['backgroundAssetKey'];bg=copy.deepcopy(oldassets[bgkey]);background_hash=sha(R/bg['file']);bg['nativePsdLayer']=bgkey
assets[bgkey]=bg;images[bgkey]=Image.open(R/bg['file']).convert('RGBA')
for fixed in report['furniture']:
    key=fixed['assetKey'];asset=copy.deepcopy(oldassets[key]);asset['nativePsdLayer']=key;assets[key]=asset;images[key]=Image.open(R/asset['file']).convert('RGBA')
for art in manifest['items']:
    binding=bindings[art['id']];node=pf[binding['node']['__id__']];cs=[pf[c['__id__']] for c in node['_components']]
    ui=next(c for c in cs if c['__type__']=='cc.UITransform');sprite=next(c for c in cs if c['__type__']=='cc.Sprite')
    oldkey=binding['assetKey'];key=art['assetKey'];image=Image.open(R/art['png']).convert('RGBA');w,h=image.size
    target=B/'textures'/(key+'.png');dirs(target.parent);shutil.copyfile(R/art['png'],target);frame=image_meta(target,image.size)
    metadata=read(Path(str(target)+'.meta'));metadata['userData']['fixAlphaTransparencyArtifacts']=True
    metadata['subMetas']['f9941']['userData'].update(width=w,height=h,rawWidth=w,rawHeight=h,trimX=0,trimY=0,offsetX=0,offsetY=0,packable=False)
    metadata['subMetas']['6c48a']['userData']['mipfilter']='linear';write(Path(str(target)+'.meta'),metadata)
    binding['assetKey']=key;sprite['_spriteFrame']['__uuid__']=frame;ui['_contentSize'].update(width=w,height=h)
    node['_name']=f'{art["index"]:03d}_{art["name"]}'
    mask=np.uint8(np.array(image.getchannel('A'))>90);contours,_=cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
    polygons=[cv2.approxPolyDP(c,.6,True).reshape(-1,2) for c in contours if cv2.contourArea(c)>1]
    shape=[[round(float(v),6) for px,py in poly for v in (px/w,py/h)] for poly in polygons if len(poly)>=3];assert shape
    items[art['id']].update(assetKey=key,shape=shape,kind=art['kind'],name=art['name'])
    row=rows[art['id']];row.update(kind=art['kind'],name=art['name'],assetKey=key,nodeName=node['_name'],sourceLayer=node['_name'],
        nativePsdLayer=key,box=[node['_lpos']['x']+1000-w/2,1000-node['_lpos']['y']-h/2,w,h],
        rotationDegrees=node['_euler']['z'],shape=shape,partial=False,artStatus='complete-redraw',uniformPixelToScene=1,
        targetFitBox=art['targetFitBox'],targetSizeReason=art['targetSizeReason'])
    assets[key]=dict(assetKey=key,path=target.relative_to(B).with_suffix('').as_posix(),file=target.relative_to(R).as_posix(),
        spriteFrame=frame,nativePsdLayer=key,textureSize=[w,h],exportPNG=art['png'],masterPNG=art['masterPNG'],
        pixelSHA256=hashlib.sha256(image.tobytes()).hexdigest(),instances=[art['id']])
    images[key]=image;changes.append(dict(id=art['id'],oldAssetKey=oldkey,newAssetKey=key,
        oldPNG=oldassets[oldkey]['file'],newPNG=assets[key]['file'],oldFrame=oldassets[oldkey]['spriteFrame'],newFrame=frame,
        previousSize=[next(before[c['__id__']] for c in before[binding['node']['__id__']]['_components'] if before[c['__id__']]['__type__']=='cc.UITransform')['_contentSize'][k] for k in ('width','height')],
        newSize=[w,h],centerPreserved=True))
report['stock']=dict(collections.Counter(i['kind'] for i in cfg['items']))
quantities={}
for kind,n in report['stock'].items():
    count=max(1,min(n//3,math.ceil(n/4)));q,extra=divmod(n,count);quantities[kind]=[q+(j>=count-extra) for j in range(count)]
todo=copy.deepcopy(quantities);orders=[]
while any(todo.values()):
    options=[k for k,v in todo.items() if v and k not in [o['kind'] for o in orders[-2:]]];assert options
    kind=max(options,key=lambda k:len(todo[k]));batch=len(quantities[kind])-len(todo[kind])+1;orders.append(dict(id=f'maternity-{kind}-{batch}',kind=kind,required=todo[kind].pop(0)))
cfg['orders']=orders;report['orders']=orders
for i,node in enumerate(pf):
    if node.get('__type__')=='cc.Node':
        assert node['_lpos']==before[i]['_lpos'] and node['_children']==before[i]['_children'] and node['_euler']==before[i]['_euler'] and node['_lscale']==before[i]['_lscale']
psd=PSDImage.new('RGB',(2000,2000));masters=Group.new(psd,'80_高精度完整对象母版_隐藏');masters.visible=False
for art in manifest['items']:PixelLayer.frompil(Image.open(R/art['masterPNG']).convert('RGBA'),masters,name=art['assetKey'])
runtime=Group.new(psd,'81_项目尺寸PNG母版_隐藏');runtime.visible=False
for key,image in images.items():PixelLayer.frompil(image,runtime,name=key)
scene=Group.new(psd,'90_Level006_完整对象替换预览');PixelLayer.frompil(images[bgkey],scene,name='000_当前背景_保持原样')
for row in report['furniture']+report['layers']:
    im=images[row['assetKey']];x,y,w,h=row['box'];raster=im
    if row['rotationDegrees']:raster=im.rotate(row['rotationDegrees'],Image.Resampling.BICUBIC,expand=True)
    PixelLayer.frompil(raster,scene,name=row['nodeName'],left=round(x+(w-raster.width)/2),top=round(y+(h-raster.height)/2))
for layer in psd.descendants():layer.name=layer.name
psd_path=O/'Level006_2000_完整道具重绘.psd';psd.save(psd_path)
PSDImage.open(psd_path).composite(ignore_preview=True).convert('RGB').save(O/'Level006_完整道具替换预览.png')
root=pf[pf[0]['data']['__id__']];root['__editorExtras__'].update(layoutAuthority='scene-prefab',sourcePSD=psd_path.relative_to(R).as_posix(),sourceSHA256=sha(psd_path),spriteRevision=manifest['version'])
write(PF,pf);write(R/'configs/levels/chapters/chapter-06.json',cfg);write(B/'configs/chapter-06.json',cfg)
si=read(B/'configs/scene-items.json');si.update(items=cfg['items'],stock=report['stock']);write(B/'configs/scene-items.json',si)
policy=read(R/'configs/levels/maternity-collection.json');policy.update(sourcePSD=psd_path.relative_to(R).as_posix(),sourceSHA256=sha(psd_path),
    originalUserPSD=report['sourcePSD'],originalUserSHA256=report['sourceSHA256'],artWorkflow='complete-maternity-atlases-v2',partialArtworkMarked=False)
policy.update(orderQuantities=quantities,authorityPrefab=PF.relative_to(R).as_posix(),authorityPrefabSHA256=sha(PF));write(R/'configs/levels/maternity-collection.json',policy)
production=R/'configs/campaigns/human-unclaimed-v2';ledger=read(production/'assets.json')
preserved={bgkey,*[r['assetKey'] for r in report['furniture']]}
oldids={'maternity-'+uid(key)[:12] for key in oldassets if key not in preserved};ledger['entries']=[e for e in ledger['entries'] if e['id'] not in oldids]
for key,asset in assets.items():
    if key in preserved:continue
    ledger['entries'].append(dict(id='maternity-'+uid(key)[:12],kind='maternity-texture',name=key,path=asset['file'],status='imported',required=True,
        reuseOf=None,reviewStatus='complete-redraw-reviewed',spriteFrame=asset['spriteFrame'],sourcePsd=psd_path.relative_to(R).as_posix()))
write(production/'assets.json',ledger)
folder=production/'levels/level-006';level=read(folder/'level.json');level['orderWaves']=[dict(id='staggered-schedule',orders=orders)];level['completion']['collectibleCount']=126;write(folder/'level.json',level);props=read(folder/'props.json')
props['instances']=[dict(id=r['id'],assetKey=r['assetKey'],assetId='maternity-'+uid(r['assetKey'])[:12],categoryKind=r['kind'],role='item',shape=r['shape']) for r in report['layers']]
for category in props['categories']:
    category.update(instanceCount=report['stock'][category['kind']],orderQuantity=report['stock'][category['kind']],assetIds=['maternity-'+uid(key)[:12] for key in assets if key.startswith('props/'+category['kind']+'/')],notes='完整重绘独立对象；场景中心和层级保留，可重新摆放堆叠。')
write(folder/'props.json',props);sc=read(folder/'scene.json');sc['sourcePsd']=psd_path.relative_to(R).as_posix();write(folder/'scene.json',sc)
external='\n'.join(path.read_text(encoding='utf-8',errors='replace') for ext in ('*.prefab','*.scene') for path in (R/'assets').rglob(ext))
removed=[]
for key,asset in oldassets.items():
    if key in preserved:continue
    assert asset['spriteFrame'] not in external,('Old frame still used',key)
    path=(R/asset['file']).resolve();assert path.is_relative_to((B/'textures/props').resolve())
    path.unlink();Path(str(path)+'.meta').unlink();removed.append(asset['file'])
for folderpath in sorted((B/'textures/props').rglob('*'),key=lambda p:len(p.parts),reverse=True):
    if folderpath.is_dir() and not any(folderpath.iterdir()):
        assert folderpath.resolve().is_relative_to((B/'textures/props').resolve());folderpath.rmdir()
        metadata=Path(str(folderpath)+'.meta')
        if metadata.exists():metadata.unlink()
report.update(originalSourcePreviewSHA256=report.get('sourcePreviewSHA256'),sourceBackgroundLayer='000_当前背景_保持原样',sourceForegroundGroup=scene.name,authorityPrefab=PF.relative_to(R).as_posix(),authorityPrefabSHA256=sha(PF),frameClippedLayersBeforeRedraw=report.get('partialLayers',0),occlusionReviewPending=0,excludedByPrefabIDs=plan['excludedByPrefabIDs'],hiddenPartsRedrawn=True,originalUserPSD=report['sourcePSD'],originalUserSHA256=report['sourceSHA256'],sourcePSD=psd_path.relative_to(R).as_posix(),
    sourceSHA256=sha(psd_path),sourceMode='complete-maternity-atlases-v2',assets=list(assets.values()),partialLayers=0,
    textureResizeApplied=True,redrawnInstances=126,originalPixelsPasted=0,sceneCentersPreserved=True,siblingOrderPreserved=True,
    removedOldTextureFiles=removed,retainedSharedTextureFiles=[],outputDirectory=O.relative_to(R).as_posix(),
    textureBytes=sum((R/a['file']).stat().st_size for a in assets.values()),atlases=manifest['atlases'])
write(R/'docs/generated/maternity-import.json',report)
write(R/'configs/art/maternity-sprite-revision.json',dict(version=manifest['version'],sourcePSD=report['sourcePSD'],sourceSHA256=report['sourceSHA256'],
    sourceMode=report['sourceMode'],hiddenPartsRedrawn=True,redrawnMasters=126,originalPixelsPasted=0,designSize=[2000,2000]))
write(O/'实际替换与尺寸清单.json',dict(replaced=126,atlases=18,backgroundSHA256=background_hash,backgroundUnmodified=True,originalPixelsPasted=0,
    sourcePSD=report['sourcePSD'],originalUserPSD=report['originalUserPSD'],originalUserSHA256=report['originalUserSHA256'],changes=changes))
assert sha(R/bg['file'])==background_hash and sha(user_source)==report['originalUserSHA256']
report['scenePixelMeanError']=None;report['scenePixelMaxError']=None;report['scenePixelComparison']='Whole objects intentionally replace originally occluded silhouettes.';write(R/'docs/generated/maternity-import.json',report)
print('Installed 126 complete objects from 18 atlases; background, fixed furniture, live centers and sibling order preserved.',flush=True)
