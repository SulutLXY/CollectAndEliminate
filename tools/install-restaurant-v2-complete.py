"""Install all 84 complete props, preserving centers, IDs and hierarchy."""
from pathlib import Path
import json,copy,math,hashlib
import numpy as np,cv2
R=Path(__file__).resolve().parents[1]
exec(compile((R/'tools/import-ui-psd.py').read_text(encoding='utf-8').split('\nPAGES=')[0],str(R/'tools/import-ui-psd.py'),'exec'))
from psd_tools.api.layers import Group,PixelLayer
def read(p):return json.loads(p.read_text(encoding='utf-8'))
O=R/'outputs/Level002_新版餐厅_全道具重绘';B=bundle_dir('level-restaurant');pf=B/'prefabs/chapters/Level002.prefab';manifest=read(O/'完整对象切图清单.json');assert len(manifest['items'])==84 and not manifest['issues'];report=read(R/'docs/generated/restaurant-import.json');assert report['sourceMode']=='user-resized-layered-psd','One-time migration only.'
data=read(pf);before=copy.deepcopy(data);cfg=read(R/'configs/levels/chapters/chapter-02.json');items={i['id']:i for i in cfg['items']};rows={r['id']:r for r in report['layers']};assets={a['assetKey']:a for a in report['assets']};oldassets=copy.deepcopy(assets);bindings={b['id']:b for b in data if b.get('role')=='item'};bgkey=next(k for k in assets if k.startswith('backgrounds/'));images={bgkey:Image.open(B/(assets[bgkey]['path']+'.png')).convert('RGBA')};assets[bgkey]['nativePsdLayer']=bgkey;changes=[]
for art in manifest['items']:
 row=rows[art['id']];binding=bindings[art['id']];node=data[binding['node']['__id__']];cs=[data[c['__id__']] for c in node['_components']];ui=next(c for c in cs if c['__type__']=='cc.UITransform');sprite=next(c for c in cs if c['__type__']=='cc.Sprite');old=assets.pop(row['assetKey']);im=Image.open(R/art['png']).convert('RGBA');scale=min(ui['_contentSize']['width']/im.width,ui['_contentSize']['height']/im.height);w,h=im.width*scale,im.height*scale;ui['_contentSize'].update(width=w,height=h);key=art['newAssetKey'];path=B/'textures'/(key+'.png');dirs(path.parent);im.save(path,optimize=True);frame=image_meta(path,im.size);m=read(Path(str(path)+'.meta'));m['userData']['fixAlphaTransparencyArtifacts']=True;m['subMetas']['f9941']['userData']['packable']=False;write(Path(str(path)+'.meta'),m);binding['assetKey']=key;sprite['_spriteFrame']['__uuid__']=frame;node['_name']=f'{art["index"]:03d}_{art["name"]}'
 cs,_=cv2.findContours(np.uint8(np.array(im.getchannel('A'))>90),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE);polys=[cv2.approxPolyDP(c,.5,True).reshape(-1,2) for c in cs if cv2.contourArea(c)>1];shape=[[round(float(v),7) for px,py in c for v in [px/im.width,py/im.height]] for c in polys if len(c)>=3];assert shape
 items[art['id']].update(assetKey=key,shape=shape);row.update(assetKey=key,name=node['_name'],nativePsdLayer=key,box=[node['_lpos']['x']+800-w/2,800-node['_lpos']['y']-h/2,w,h],uniformPixelToScene=scale,shape=shape,partial=False,artStatus='complete-redraw');assets[key]=dict(assetKey=key,path=path.relative_to(B).with_suffix('').as_posix(),spriteFrame=frame,nativePsdLayer=key,textureSize=list(im.size),instances=[art['id']]);images[key]=im;changes.append(dict(id=art['id'],oldAssetKey=old['assetKey'],newAssetKey=key,oldPNG=old['path']+'.png',newPNG=assets[key]['path']+'.png',oldFrame=old['spriteFrame'],newFrame=frame))
assert all(n.get('_lpos')==before[i].get('_lpos') and n.get('_children')==before[i].get('_children') and n.get('_lscale')==before[i].get('_lscale') for i,n in enumerate(data) if n.get('__type__')=='cc.Node')
psd=PSDImage.new('RGB',(1600,1600));masters=Group.new(psd,'80_完整重绘原生母版_隐藏');masters.visible=False
for key,im in images.items():PixelLayer.frompil(im,masters,name=key)
scene=Group.new(psd,'90_第二关完整道具_保留当前层级');PixelLayer.frompil(images[bgkey],scene,name='000_背景_未修改')
for row in report['layers']:
 im=images[row['assetKey']];x,y,w,h=row['box'];raster=im.resize((max(1,round(w)),max(1,round(h))),Image.Resampling.LANCZOS)
 if row['rotationDegrees']:raster=raster.rotate(row['rotationDegrees'],Image.Resampling.BICUBIC,expand=True)
 PixelLayer.frompil(raster,scene,name=row['name'],left=round(x+(w-raster.width)/2),top=round(y+(h-raster.height)/2))
for l in psd.descendants():l.name=l.name
source=O/'Level002_1600_全道具完整重绘.psd';psd.save(source);psd=PSDImage.open(source);psd.composite(ignore_preview=True).convert('RGB').save(O/'完整重绘场景拼回.png');psd[0].visible=True;ls={l.name:l for l in psd[0]}
for key,im in images.items():
 l=ls[key];raw=l.topil().convert('RGBA');raw.putalpha(l.composite(viewport=l.bbox,force=True).getchannel('A'));assert np.array_equal(np.array(im),np.array(raw)),key
 if key!=bgkey:raw.save(B/(assets[key]['path']+'.png'),optimize=True)
sourcepath=source.relative_to(R).as_posix();digest=hashlib.sha256(source.read_bytes()).hexdigest();data[data[0]['data']['__id__']]['__editorExtras__'].update(sourcePSD=sourcepath,sourceSHA256=digest,restaurantSpriteRevision='restaurant-redesign-complete-v3');write(pf,data);write(R/'configs/levels/chapters/chapter-02.json',cfg);write(B/'configs/chapter-02.json',cfg);si=read(B/'configs/scene-items.json');si['items']=cfg['items'];write(B/'configs/scene-items.json',si)
report.update(originalUserPSD=report['sourcePSD'],sourcePSD=sourcepath,sourceSHA256=digest,sourceMode='redesigned-restaurant-complete-atlases',assets=list(assets.values()),redrawnMasters=84,redrawnInstances=84,partialLayers=0,originalPixelsPasted=0,centersPreserved=True,siblingOrderPreserved=True);write(R/'docs/generated/restaurant-import.json',report)
policy=read(R/'configs/levels/restaurant-collection.json');policy.update(sourcePSD=sourcepath,partialArtworkCount=0);write(R/'configs/levels/restaurant-collection.json',policy);write(R/'configs/art/restaurant-sprite-revision.json',dict(version='restaurant-redesign-complete-v3',sourcePSD=sourcepath,sourceSHA256=digest,sourceMode=report['sourceMode'],redrawnMasters=84,partialOriginalSlicesAllowed=False))
campaign=R/'configs/campaigns/human-unclaimed-v2';ledger=read(campaign/'assets.json');oldpaths={(B/(a['path']+'.png')).relative_to(R).as_posix() for a in oldassets.values()};ledger['entries']=[e for e in ledger['entries'] if e.get('path') not in oldpaths]
for key,a in assets.items():ledger['entries'].append(dict(id='restaurant-'+uid(key)[:12],kind='restaurant-texture',name=key,path=(B/(a['path']+'.png')).relative_to(R).as_posix(),status='imported',required=True,reuseOf=None,reviewStatus='complete-redraw-reviewed',spriteFrame=a['spriteFrame'],sourcePsd=sourcepath))
write(campaign/'assets.json',ledger);folder=campaign/'levels/level-002';props=read(folder/'props.json');props['instances']=[dict(id=row['id'],assetKey=row['assetKey'],assetId='restaurant-'+uid(row['assetKey'])[:12],categoryKind=row['kind'],role='item',shape=row['shape']) for row in report['layers']]
for c in props['categories']:c.update(assetIds=['restaurant-'+uid(k)[:12] for k in assets if k.startswith('props/'+c['kind']+'/')],notes='全部84件完整重绘，保持原收集ID、分类、场景中心及节点层级。')
write(folder/'props.json',props);sc=read(folder/'scene.json');sc['sourcePsd']=sourcepath;write(folder/'scene.json',sc)
refs='\n'.join(p.read_text(encoding='utf-8',errors='replace') for ext in ['*.prefab','*.scene'] for p in (R/'assets').rglob(ext))
for change in changes:
 assert change['oldFrame'] not in refs;path=(B/change['oldPNG']).resolve();assert path.is_relative_to((B/'textures/props').resolve());path.unlink();Path(str(path)+'.meta').unlink()
report['textureBytes']=sum(p.stat().st_size for p in B.rglob('*.png'));write(R/'docs/generated/restaurant-import.json',report);write(O/'实际替换清单.json',dict(replaced=84,backgroundUnmodified=True,centersPreserved=True,siblingOrderPreserved=True,collectionIDsPreserved=True,changes=changes));print('Replaced all 84 props with complete artwork; background, centers, IDs and layer order preserved.',flush=True)
