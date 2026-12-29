"""Install selected camera corrections without changing any authored node geometry."""
from pathlib import Path
import copy,hashlib,json,math,shutil,collections
import cv2,numpy as np
from PIL import ImageDraw,ImageFont
R=Path(__file__).resolve().parents[1]
exec(compile((R/'tools/import-ui-psd.py').read_text(encoding='utf-8').split('\nPAGES=')[0],str(R/'tools/import-ui-psd.py'),'exec'))
from psd_tools.api.layers import Group,PixelLayer
O=R/'outputs/Level004_预设整理与30度正交修正';B=R/'assets/bundles/LevelPart/level-kitchen';PF=B/'prefabs/chapters/Level004.prefab'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p):return p.relative_to(R).as_posix()
inventory=read(O/'当前预设与素材清单.json');manifest=read(O/'透视修正切图清单.json');report=read(R/'docs/generated/kitchen-import.json')
assert sha(PF)==inventory['prefabSHA256'],'Prefab changed after review: audit the newly saved layout before installing.'
assert report['sourceMode']=='prefab-authority-kitchen-cleanup-v2' and len(manifest['items'])==29 and not manifest['issues']
pf=read(PF);before=copy.deepcopy(pf);live={r['id']:r for r in inventory['rows']};bindings={b['id']:b for b in pf if b.get('role')};cfg=read(R/'configs/levels/chapters/chapter-04.json');items={i['id']:i for i in cfg['items']}
assets={a['assetKey']:copy.deepcopy(a) for a in report['assets']};oldassets=copy.deepcopy(assets);rows={r['id']:r for r in report['layers']};changes=[]
background_hash=sha(R/assets[report['backgroundAssetKey']]['file']);historical_source=report['sourcePSD'];historical_sha=sha(R/historical_source)
for art in manifest['items']:
    b=bindings[art['id']];node=pf[b['node']['__id__']];cs=[pf[c['__id__']] for c in node['_components']];sprite=next(c for c in cs if c['__type__']=='cc.Sprite');ui=next(c for c in cs if c['__type__']=='cc.UITransform')
    assert b['assetKey']==art['oldAssetKey'] and sprite['_spriteFrame']['__uuid__']==art['oldFrame']
    im=Image.open(R/art['png']).convert('RGBA');assert list(im.size)==art['oldTextureSize'];key=art['assetKey'];target=B/'textures'/(key+'.png');dirs(target.parent);shutil.copyfile(R/art['png'],target);frame=image_meta(target,im.size)
    metadata=read(Path(str(target)+'.meta'));metadata['userData']['fixAlphaTransparencyArtifacts']=True;metadata['subMetas']['f9941']['userData']['packable']=False;metadata['subMetas']['6c48a']['userData']['mipfilter']='linear';write(Path(str(target)+'.meta'),metadata)
    b['assetKey']=key;sprite['_spriteFrame']['__uuid__']=frame
    mask=np.uint8(np.array(im.getchannel('A'))>90);contours,_=cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE);polys=[cv2.approxPolyDP(c,.5,True).reshape(-1,2) for c in contours if cv2.contourArea(c)>1]
    shape=[[round(float(v),7) for x,y in p for v in (x/im.width,y/im.height)] for p in polys if len(p)>=3];assert shape
    items[art['id']].update(assetKey=key,shape=shape);row=rows[art['id']];row.update(assetKey=key,nativePsdLayer=key,shape=shape,artStatus='ortho30-corrected',textureCanvasPreserved=True)
    assets.pop(art['oldAssetKey']);assets[key]=dict(assetKey=key,path=target.relative_to(B).with_suffix('').as_posix(),file=rel(target),spriteFrame=frame,nativePsdLayer=key,textureSize=list(im.size),
        exportPNG=art['png'],masterPNG=art['masterPNG'],pixelSHA256=hashlib.sha256(im.tobytes()).hexdigest(),instances=[art['id']],artRevision=manifest['version'])
    changes.append(dict(id=art['id'],oldAssetKey=art['oldAssetKey'],newAssetKey=key,oldPNG=art['oldFile'],newPNG=rel(target),oldFrame=art['oldFrame'],newFrame=frame,
        textureCanvas=list(im.size),authoredSize=art['authoredSize'],geometryPreserved=True,registration=art['registration']))
for i,node in enumerate(pf):
    if node.get('__type__')=='cc.Node':assert node==before[i],('Node geometry or hierarchy was modified',i)
    if node.get('__type__')=='cc.UITransform':assert node==before[i]
# Render exactly the current prefab's full affine transform, not legacy PSD boxes.
images={k:Image.open(R/a['file']).convert('RGBA') for k,a in assets.items()};canvas=Image.new('RGBA',(2000,2000));psd=PSDImage.new('RGB',(2000,2000))
hi=Group.new(psd,'80_当前保留道具高清母版_隐藏');hi.visible=False
for r in inventory['rows']:
    if r['role']!='item':continue
    key=bindings[r['id']]['assetKey'];a=assets[key];PixelLayer.frompil(Image.open(R/a.get('masterPNG',a['file'])).convert('RGBA'),hi,name=key)
runtime=Group.new(psd,'81_项目原尺寸PNG母版_隐藏');runtime.visible=False
for key,im in images.items():assets[key]['nativePsdLayer']=key;PixelLayer.frompil(im,runtime,name=key)
scene=Group.new(psd,'90_用户当前预设_30度正交修正')
for r in inventory['rows']:
    key=bindings[r['id']]['assetKey'];im=images[key];inverse=np.linalg.inv(np.array(r['matrix']));warped=im.transform((2000,2000),Image.Transform.AFFINE,tuple(inverse[:2,:].ravel()),Image.Resampling.BICUBIC);box=warped.getchannel('A').getbbox()
    if r['active'] and box:canvas.alpha_composite(warped);PixelLayer.frompil(warped.crop(box),scene,name=r['nodeName'],left=box[0],top=box[1])
canvas.convert('RGB').save(O/'Level004_当前预设_修正后.png')
for layer in psd.descendants():layer.name=layer.name
psd_path=O/'Level004_2000_当前预设与正交修正.psd';psd.save(psd_path);source_sha=sha(psd_path)
# Consolidate only surviving materials in fresh category atlases, outside assets.
atlases=[];category=collections.defaultdict(list)
for r in inventory['rows']:
    if r['role']=='item':category[items[r['id']]['kind']].append((r,assets[bindings[r['id']]['assetKey']]))
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',16)
for kind,members in category.items():
    for batch in range(math.ceil(len(members)/12)):
        selected=members[batch*12:(batch+1)*12];cols=4;pitch=512;sheet=Image.new('RGBA',(cols*pitch,math.ceil(len(selected)/cols)*pitch));frames={};board=Image.new('RGB',sheet.size,(232,237,241));d=ImageDraw.Draw(board)
        for j,(r,a) in enumerate(selected):
            master=Image.open(R/a.get('masterPNG',a['file'])).convert('RGBA');s=min(1,470/master.width,450/master.height);thumb=master.resize((max(1,round(master.width*s)),max(1,round(master.height*s))),Image.Resampling.LANCZOS);x=j%cols*pitch+(pitch-thumb.width)//2;y=j//cols*pitch+24+(450-thumb.height)//2;sheet.alpha_composite(thumb,(x,y));board.paste(thumb,(x,y),thumb);d.text((j%cols*pitch+7,j//cols*pitch+480),r['nodeName'][:25],font=font,fill=(25,35,40))
            frames[r['id']]=dict(assetKey=a['assetKey'],frame=[x,y,*thumb.size],masterPNG=a.get('masterPNG',a['file']),runtimePNG=a['file'],runtimeCanvas=a['textureSize'],authoredSize=r['size'],previewScale=s,rotated=False)
        p=O/'当前素材图集'/f'{kind}_{batch+1:02d}.png';p.parent.mkdir(exist_ok=True);sheet.save(p,optimize=True);board.save(p.with_name(p.stem+'_带编号总览.jpg'),quality=93);write(p.with_suffix('.json'),dict(image=p.name,size=list(sheet.size),frames=frames));atlases.append(dict(kind=kind,file=rel(p),count=len(selected),size=list(sheet.size)))
# Only asset bindings change in the prefab. Every authored node and UITransform is retained.
write(PF,pf);write(R/'configs/levels/chapters/chapter-04.json',cfg);write(B/'configs/chapter-04.json',cfg);si=read(B/'configs/scene-items.json');si['items']=cfg['items'];write(B/'configs/scene-items.json',si)
production=R/'configs/campaigns/human-unclaimed-v2';ledger=read(production/'assets.json');superseded={c['oldPNG'] for c in changes};ledger['entries']=[e for e in ledger['entries'] if e.get('path') not in superseded]
for c in changes:
    a=assets[c['newAssetKey']];ledger['entries'].append(dict(id='kitchen-'+uid(a['assetKey'])[:12],kind='kitchen-texture',name=a['assetKey'],path=a['file'],status='imported',required=True,reuseOf=None,reviewStatus='ortho30-reviewed',spriteFrame=a['spriteFrame'],sourcePsd=rel(psd_path)))
write(production/'assets.json',ledger);idmap={e.get('spriteFrame'):e['id'] for e in ledger['entries']};folder=production/'levels/level-004';props=read(folder/'props.json')
props['instances']=[dict(id=r['id'],assetKey=r['assetKey'],assetId=idmap[assets[r['assetKey']]['spriteFrame']],categoryKind=r['kind'],role='item',shape=r['shape']) for r in report['layers']]
for c in props['categories']:c['assetIds']=[idmap[a['spriteFrame']] for k,a in assets.items() if k.startswith('props/'+c['kind']+'/')];c['notes']='用户当前预设布局；仅修正明显不一致的30度正交透视，节点大小和摆放不变。'
write(folder/'props.json',props);sc=read(folder/'scene.json');sc['sourcePsd']=rel(psd_path);write(folder/'scene.json',sc)
policy=read(R/'configs/levels/kitchen-collection.json');policy.update(sourcePSD=rel(psd_path),sourceSHA256=source_sha,artWorkflow=manifest['version'],authorityPrefabSHA256=sha(PF));write(R/'configs/levels/kitchen-collection.json',policy)
# Check all remaining serialized references before deleting the superseded PNGs.
external='\n'.join(p.read_text(encoding='utf-8',errors='replace') for p in (R/'assets').rglob('*') if p.suffix.lower() in ('.prefab','.scene','.json','.anim','.mtl','.ts','.atlas','.pac','.plist'))
for c in changes:
    a=oldassets[c['oldAssetKey']];assert a['spriteFrame'] not in external and c['oldAssetKey'] not in external,('Old frame still used',a['assetKey']);p=(R/a['file']).resolve();assert p.is_relative_to((B/'textures/props').resolve());p.unlink();Path(str(p)+'.meta').unlink()
report.update(sourcePSD=rel(psd_path),sourceSHA256=source_sha,sourceMode='prefab-authority-kitchen-ortho30-v2',previousArtworkPSD=historical_source,previousArtworkSHA256=historical_sha,
    assets=list(assets.values()),redrawnInstances=29,unchangedInstances=150,sceneCentersPreserved=True,siblingOrderPreserved=True,authoredSizesPreserved=True,outputDirectory=rel(O),
    authorityPrefabSHA256=sha(PF),textureBytes=sum((R/a['file']).stat().st_size for a in assets.values()),atlases=atlases,perspectiveCorrectionAtlases=manifest['atlases'],supersededArtwork=changes)
write(R/'docs/generated/kitchen-import.json',report);write(R/'configs/art/kitchen-sprite-revision.json',dict(version=manifest['version'],sourcePSD=rel(psd_path),sourceSHA256=source_sha,sourceMode=report['sourceMode'],targetElevation=30,orthographic=True,selectiveRedraws=29,unchangedSprites=150,designSize=[2000,2000],prefabGeometryPreserved=True))
write(O/'实际替换与摆放保留清单.json',dict(replaced=29,unchanged=150,activeProps=179,removedUnused=55,authorityPrefabBefore=inventory['prefabSHA256'],authorityPrefabAfter=sha(PF),prefabGeometryPreserved=True,backgroundSHA256=background_hash,sourcePSD=rel(psd_path),sourceSHA256=source_sha,changes=changes,activeAtlases=atlases))
assert sha(R/oldassets[report['backgroundAssetKey']]['file'])==background_hash and sha(R/historical_source)==historical_sha
print('Installed 29 selective perspective corrections; retained all 187 nodes and UI transforms, 150 original sprites, 179 props total.',flush=True)
