"""Install complete new art while preserving authored centers and sibling order."""
from pathlib import Path
import json,math,hashlib,collections,shutil,copy
import numpy as np,cv2
R=Path(__file__).resolve().parents[1]
exec(compile((R/'tools/import-ui-psd.py').read_text(encoding='utf-8').split('\nPAGES=')[0],str(R/'tools/import-ui-psd.py'),'exec'))
from psd_tools.api.layers import Group,PixelLayer
O=R/'outputs/Level003_完整道具重绘';B=R/'assets/bundles/LevelPart/level-livestream';PF=B/'prefabs/chapters/Level003.prefab'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
manifest=read(O/'完整重绘切图清单.json');assert len(manifest['items'])==119 and not manifest['issues'],'Resolve all atlas and orientation issues before installing.'
report=read(R/'docs/generated/livestream-import.json');assert report.get('sourceMode')!='full-redraw-atlases','Already installed: do not apply the one-time migration twice.'
cfg=read(R/'configs/levels/chapters/chapter-03.json');data=read(PF);before=copy.deepcopy(data);binding={o['id']:o for o in data if o.get('role')=='item'};assets={a['assetKey']:a for a in report['assets']};oldassets=copy.deepcopy(assets);rows={r['id']:r for r in report['layers']};items={i['id']:i for i in cfg['items']};images={};framechanges={};replacements=[]
bgkey='backgrounds/直播客厅_背景';images[bgkey]=Image.open(B/(assets[bgkey]['path']+'.png')).convert('RGBA')
assets[bgkey]['nativePsdLayer']=bgkey
for art in manifest['items']:
 row=rows[art['id']];b=binding[art['id']];node=data[b['node']['__id__']];components=[data[c['__id__']] for c in node['_components']];ui=next(c for c in components if c['__type__']=='cc.UITransform');sprite=next(c for c in components if c['__type__']=='cc.Sprite');old=oldassets[row['assetKey']];im=Image.open(R/art['png']).convert('RGBA');w,h=ui['_contentSize']['width'],ui['_contentSize']['height'];angle=art['rotationCorrection'];a=math.radians(angle);rw=abs(im.width*math.cos(a))+abs(im.height*math.sin(a));rh=abs(im.width*math.sin(a))+abs(im.height*math.cos(a));scale=min(w/rw,h/rh);nw,nh=im.width*scale,im.height*scale
 newangle=node['_euler']['z']+angle;node['_euler']['z']=newangle;node['_lrot'].update(z=math.sin(math.radians(newangle)/2),w=math.cos(math.radians(newangle)/2));node['_name']=f'{art["index"]:03d}_{art["name"]}';ui['_contentSize'].update(width=nw,height=nh)
 key=art['assetKey'];png=B/'textures/props'/art['kind']/'full-redraw'/Path(art['png']).name;dirs(png.parent);im.save(png,optimize=True);frame=image_meta(png,im.size);m=read(Path(str(png)+'.meta'));m['userData']['fixAlphaTransparencyArtifacts']=True;m['subMetas']['f9941']['userData']['packable']=False;m['subMetas']['6c48a']['userData']['mipfilter']='linear';write(Path(str(png)+'.meta'),m);b['assetKey']=key;sprite['_spriteFrame']['__uuid__']=frame;framechanges[old['spriteFrame']]=frame
 mask=np.uint8(np.array(im.getchannel('A'))>90);cs,_=cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE);polys=[cv2.approxPolyDP(c,.6,True).reshape(-1,2) for c in cs if cv2.contourArea(c)>2];shape=[[round(float(v),6) for px,py in p for v in [px/im.width,py/im.height]] for p in polys if len(p)>=3];assert shape
 items[art['id']].update(assetKey=key,kind=art['kind'],shape=shape)
 row.update(assetKey=key,kind=art['kind'],nodeName=node['_name'],box=[node['_lpos']['x']+900-nw/2,900-node['_lpos']['y']-nh/2,nw,nh],rotationDegrees=newangle,shape=shape,partial=False,artStatus='complete-redraw',nativePsdLayer=key,uniformPixelToScene=scale)
 assets.pop(old['assetKey']);assets[key]=dict(assetKey=key,path=png.relative_to(B).with_suffix('').as_posix(),spriteFrame=frame,nativePsdLayer=key,textureSize=list(im.size),instances=[art['id']]);images[key]=im;replacements.append(dict(id=art['id'],oldAssetKey=old['assetKey'],newAssetKey=key,oldPNG=old['path']+'.png',newPNG=assets[key]['path']+'.png',oldFrame=old['spriteFrame'],newFrame=frame,centerPreserved=True))
root=data[data[0]['data']['__id__']];root['__editorExtras__'].update(spriteRevision=manifest['version']);assert all(n.get('_children')==before[i].get('_children') and n.get('_lpos')==before[i].get('_lpos') for i,n in enumerate(data) if n.get('__type__')=='cc.Node')
psd=PSDImage.new('RGB',(1800,1800),color=(8,15,24));masters=Group.new(psd,'80_完整重绘母版_隐藏');masters.visible=False
for key,im in images.items():PixelLayer.frompil(im,masters,name=key)
scene=Group.new(psd,'90_Level003_完整对象场景');PixelLayer.frompil(images[bgkey],scene,name='000_原背景_未修改')
for row in report['layers']:
 im=images[row['assetKey']];x,y,w,h=row['box'];raster=im.resize((max(1,round(w)),max(1,round(h))),Image.Resampling.LANCZOS)
 if row['rotationDegrees']:raster=raster.rotate(row['rotationDegrees'],Image.Resampling.BICUBIC,expand=True)
 PixelLayer.frompil(raster,scene,name=row['nodeName'],left=round(x+(w-raster.width)/2),top=round(y+(h-raster.height)/2))
for l in psd.descendants():l.name=l.name
psdpath=O/'Level003_1800_完整道具重绘.psd';psd.save(psdpath);psd=PSDImage.open(psdpath);psd.composite(ignore_preview=True).convert('RGB').save(O/'Level003_完整重绘拼回.png');psd[0].visible=True;masterlayers={l.name:l for l in psd[0]}
for key in images:
 l=masterlayers[key];raw=l.topil().convert('RGBA');raw.putalpha(l.composite(viewport=l.bbox,force=True).getchannel('A'));assert np.array_equal(np.array(raw),np.array(images[key])),key
 if key!=bgkey:raw.save(B/(assets[key]['path']+'.png'),optimize=True)
data[data[0]['data']['__id__']]['__editorExtras__'].update(sourcePSD=psdpath.relative_to(R).as_posix(),sourceSHA256=hashlib.sha256(psdpath.read_bytes()).hexdigest());write(PF,data)
stock=dict(collections.Counter(i['kind'] for i in cfg['items']));names={'equipment':'摄影设备','lighting':'灯具','pet':'宠物用品','tool':'工具','paper':'纸质物品','misc':'生活杂物'};quantities={}
for k,n in stock.items():
 batches=max(2,math.ceil(n/7));a,b=divmod(n,batches);quantities[k]=[a+(i>=batches-b) for i in range(batches)]
cfg['orders']=[dict(id=f'livestream-{k}-{wave+1}',kind=k,required=q[wave]) for wave in range(max(map(len,quantities.values()))) for k,q in quantities.items() if wave<len(q)];cfg['story']['kindNames']=names;write(R/'configs/levels/chapters/chapter-03.json',cfg);write(B/'configs/chapter-03.json',cfg);si=read(B/'configs/scene-items.json');si.update(items=cfg['items'],stock=stock);write(B/'configs/scene-items.json',si)
policy=read(R/'configs/levels/livestream-collection.json');policy.update(orderQuantities=quantities,sourcePSD=psdpath.relative_to(R).as_posix(),partialArtworkMarked=False,artWorkflow='full-redraw-atlases');write(R/'configs/levels/livestream-collection.json',policy)
report.update(sourcePSD=psdpath.relative_to(R).as_posix(),originalUserPSD=report['sourcePSD'],sourceSHA256=hashlib.sha256(psdpath.read_bytes()).hexdigest(),sourceMode='full-redraw-atlases',assets=list(assets.values()),stock=stock,orders=cfg['orders'],partialLayers=0,redrawnInstances=119,originalPixelsPasted=0,sceneCentersPreserved=True,siblingOrderPreserved=True,textureResizeApplied=True)
ledger=read(R/'configs/campaigns/human-unclaimed-v2/assets.json');oldids={'livestream-'+uid(k)[:12] for k in oldassets if k!=bgkey};ledger['entries']=[e for e in ledger['entries'] if e['id'] not in oldids]
for key,a in assets.items():
 if key==bgkey:continue
 ledger['entries'].append(dict(id='livestream-'+uid(key)[:12],kind='livestream-texture',name=key,path=(B/(a['path']+'.png')).relative_to(R).as_posix(),status='imported',required=True,reuseOf=None,reviewStatus='complete-redraw-reviewed',spriteFrame=a['spriteFrame'],sourcePsd=report['sourcePSD']))
write(R/'configs/campaigns/human-unclaimed-v2/assets.json',ledger)
folder=R/'configs/campaigns/human-unclaimed-v2/levels/level-003';props=read(folder/'props.json');props['instances']=[dict(id=row['id'],assetKey=row['assetKey'],assetId='livestream-'+uid(row['assetKey'])[:12],categoryKind=row['kind'],role='item',shape=row['shape']) for row in report['layers']]
for c in props['categories']:
 kind=c['kind'];c.update(assetIds=['livestream-'+uid(k)[:12] for k in assets if k.startswith('props/'+kind+'/')],instanceCount=stock[kind],orderQuantity=stock[kind],notes='全部为完整重绘PNG；ID/场景中心和层级保留。')
write(folder/'props.json',props);sc=read(folder/'scene.json');sc['sourcePsd']=report['sourcePSD'];write(folder/'scene.json',sc);lv=read(folder/'level.json');lv['orderWaves']=[dict(id='staggered-schedule',orders=cfg['orders'])];write(folder/'level.json',lv)
write(R/'configs/art/livestream-sprite-revision.json',dict(version=manifest['version'],sourcePSD=report['sourcePSD'],sourceSHA256=report['sourceSHA256'],sourceMode='full-redraw-atlases',hiddenPartsRedrawn=True,redrawnMasters=119,originalPixelsPasted=0))
external='\n'.join(p.read_text(encoding='utf-8',errors='replace') for ext in ['*.prefab','*.scene'] for p in (R/'assets').rglob(ext))
for key,a in oldassets.items():
 if key==bgkey:continue
 assert a['spriteFrame'] not in external,('old frame still referenced',key);path=(B/(a['path']+'.png')).resolve();assert path.is_relative_to((B/'textures/props').resolve());path.unlink();Path(str(path)+'.meta').unlink()
report['textureBytes']=sum(p.stat().st_size for p in B.rglob('*.png'));write(R/'docs/generated/livestream-import.json',report);write(O/'实际替换与引用清单.json',dict(replaced=len(replacements),originalPixelsPasted=0,sceneCentersPreserved=True,siblingOrderPreserved=True,backgroundUnmodified=True,changes=replacements));print('Installed all 119 complete redrawn sprites; fresh frames, original centers and layer order, background unchanged.',flush=True)
