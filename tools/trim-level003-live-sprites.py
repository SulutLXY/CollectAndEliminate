"""Lossless alpha-border trim of current Level003 sprites, preserving geometry."""
from pathlib import Path
import json,sys,copy,math,hashlib,shutil
import numpy as np,cv2
R=Path(__file__).resolve().parents[1]
exec(compile((R/'tools/import-ui-psd.py').read_text(encoding='utf-8').split('\nPAGES=')[0],str(R/'tools/import-ui-psd.py'),'exec'))
from psd_tools.api.layers import Group,PixelLayer
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p):return p.relative_to(R).as_posix()
B=bundle_dir('level-livestream');PF=B/'prefabs/chapters/Level003.prefab';report=read(R/'docs/generated/livestream-import.json');assert report['sourceMode']=='prefab-authority-livingroom-clothes-v4','Review source mode before repeating trim.'
O=R/'outputs/Level003_当前素材紧边裁切';snapshot=O/'裁切前快照';O.mkdir(exist_ok=True);PROD=R/'configs/campaigns/human-unclaimed-v2/levels/level-003'
if not snapshot.exists():
 snapshot.mkdir();shutil.copytree(B,snapshot/'level-livestream')
 for f in ['docs/generated/livestream-import.json','configs/levels/chapters/chapter-03.json','configs/levels/livestream-collection.json','configs/art/livestream-sprite-revision.json','configs/campaigns/human-unclaimed-v2/assets.json']:
  dest=snapshot/f;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(R/f,dest)
 shutil.copytree(PROD,snapshot/'production-level-003')
else:
 assert sha(PF)==sha(snapshot/'level-livestream/prefabs/chapters/Level003.prefab'),'User prefab changed since staging'
 for p in (B/'textures').rglob('*.png'):assert sha(p)==sha(snapshot/'level-livestream'/p.relative_to(B)),'Textures changed since staging'
source=R/report['sourcePSD'];sourcehash=sha(source)
pf=read(PF);before=copy.deepcopy(pf);cfg=read(R/'configs/levels/chapters/chapter-03.json');defs={i['id']:i for i in cfg['items']};assets={a['assetKey']:copy.deepcopy(a) for a in report['assets']};images={k:Image.open(R/a['file']).convert('RGBA') for k,a in assets.items()};oldimages={k:im.copy() for k,im in images.items()};root=pf[pf[0]['data']['__id__']];rt=next(pf[c['__id__']] for c in root['_components'] if pf[c['__id__']]['__type__']=='cc.UITransform');W,H=[rt['_contentSize'][k] for k in ['width','height']];bindings={b['id']:b for b in pf if b.get('role')=='item'};crops={};changes=[]
# All external users of these frames must receive the same compensation. Stop
# before touching textures if a second scene uses them.
frames={a['spriteFrame'] for k,a in assets.items() if k.startswith('props/')}
for ext in ['*.prefab','*.scene']:
 for p in (R/'assets').rglob(ext):
  if p==PF:continue
  text=p.read_text(encoding='utf-8',errors='replace');assert not any(f in text for f in frames),('Shared texture requires another transform update',rel(p))
for key,a in assets.items():
 if not key.startswith('props/'):continue
 im=images[key];bb=im.getchannel('A').getbbox();assert bb,key;crop=[max(0,bb[0]-2),max(0,bb[1]-2),min(im.width,bb[2]+2),min(im.height,bb[3]+2)];crops[key]=crop;new=im.crop(crop);images[key]=new;dest=O/'透明PNG'/a['path'].removeprefix('textures/props/');dest=Path(str(dest)+'.png');dest.parent.mkdir(parents=True,exist_ok=True);new.save(dest,optimize=True);changes.append(dict(assetKey=key,file=a['file'],spriteFrame=a['spriteFrame'],oldSize=list(im.size),alphaBounds=list(bb),crop=crop,newSize=list(new.size),changed=new.size!=im.size,oldBytes=(R/a['file']).stat().st_size,exportPNG=rel(dest)));a.update(textureSize=list(new.size),exportPNG=rel(dest),alphaTrimCrop=crop,pixelSHA256=hashlib.sha256(new.tobytes()).hexdigest())
for ident,b in bindings.items():
 key=b['assetKey'];L,T,_,_=crops[key];old=oldimages[key];new=images[key];n=pf[b['node']['__id__']];assert not n['_children'];ui=next(pf[c['__id__']] for c in n['_components'] if pf[c['__id__']]['__type__']=='cc.UITransform');w,h=[ui['_contentSize'][k] for k in ['width','height']];ax,ay=[ui['_anchorPoint'][k] for k in ['x','y']];dx=(L+ax*new.width-ax*old.width)*w/old.width;dy=((1-ay)*old.height-T-(1-ay)*new.height)*h/old.height;a=math.radians(n['_euler']['z']);sx,sy=n['_lscale']['x'],n['_lscale']['y'];n['_lpos']['x']+=math.cos(a)*sx*dx-math.sin(a)*sy*dy;n['_lpos']['y']+=math.sin(a)*sx*dx+math.cos(a)*sy*dy;ui['_contentSize'].update(width=w*new.width/old.width,height=h*new.height/old.height)
 contours,_=cv2.findContours(np.uint8(np.array(new.getchannel('A'))>90),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE);polys=[cv2.approxPolyDP(c,.5,True).reshape(-1,2) for c in contours if cv2.contourArea(c)>1];shape=[[round(float(v),7) for x,y in c for v in [x/new.width,y/new.height]] for c in polys if len(c)>=3];assert shape,ident;defs[ident]['shape']=shape
def inventory(data,ims):
 out=[]
 def walk(i,parent,active=True):
  n=data[i];active=active and n.get('_active',True);cs=[data[c['__id__']] for c in n['_components']];a=math.radians(n['_euler']['z']);c,s=math.cos(a),math.sin(a);sx,sy=n['_lscale']['x'],n['_lscale']['y'];pos=n['_lpos'];matrix=parent@np.array([[c*sx,-s*sy,pos['x']],[s*sx,c*sy,pos['y']],[0,0,1.]]);b=next((v for v in cs if v.get('role') in ['item','background']),None)
  if b:
   ui=next(v for v in cs if v['__type__']=='cc.UITransform');w,h=[ui['_contentSize'][k] for k in ['width','height']];ax,ay=[ui['_anchorPoint'][k] for k in ['x','y']];im=ims[b['assetKey']];m=np.array([[1,0,W/2],[0,-1,H/2],[0,0,1.]])@matrix@np.array([[w/im.width,0,-ax*w],[0,-h/im.height,(1-ay)*h],[0,0,1.]]);corners=m@np.array([[0,im.width,im.width,0],[0,0,im.height,im.height],[1,1,1,1]]);out.append(dict(id=b['id'],role=b['role'],assetKey=b['assetKey'],nodeName=n['_name'],nodeIndex=i,active=active,matrix=m.tolist(),box=[float(corners[0].min()),float(corners[1].min()),float(np.ptp(corners[0])),float(np.ptp(corners[1]))],size=[w,h],scale=n['_lscale']))
  for ch in n['_children']:walk(ch['__id__'],matrix,active)
 walk(data[0]['data']['__id__'],np.eye(3));return out
oldrows=inventory(before,oldimages);live=inventory(pf,images);oldbyid={r['id']:r for r in oldrows};maxerror=0
for r in live:
 old=oldbyid[r['id']];crop=crops.get(r['assetKey'],[0,0]);translation=np.array([[1,0,crop[0]],[0,1,crop[1]],[0,0,1.]]);error=float(np.abs(np.array(old['matrix'])@translation-np.array(r['matrix'])).max());maxerror=max(maxerror,error);assert error<1e-8,(r['id'],error)
for i,n in enumerate(pf):
 if n.get('__type__')=='cc.Node':assert n['_children']==before[i]['_children'] and n['_lscale']==before[i]['_lscale'] and n['_lrot']==before[i]['_lrot'] and n['_euler']==before[i]['_euler']
def render(rows,ims):
 canvas=Image.new('RGBA',(W,H))
 for r in rows:
  if r['active']:
   m=np.linalg.inv(np.array(r['matrix']));canvas.alpha_composite(ims[r['assetKey']].transform((W,H),Image.Transform.AFFINE,tuple(m[:2,:].ravel()),Image.Resampling.BICUBIC))
 return canvas
prior=render(oldrows,oldimages);current=render(live,images);diff=np.abs(np.array(prior).astype(int)-np.array(current).astype(int));assert diff.mean()<.1,(diff.mean(),diff.max());prior.convert('RGB').save(O/'裁切前_当前预设.png');current.convert('RGB').save(O/'裁切后_当前预设.png')
psd=PSDImage.new('RGB',(W,H));hi=Group.new(psd,'80_高清母版_未改变_隐藏');hi.visible=False
for key,a in assets.items():
 if key.startswith('props/'):PixelLayer.frompil(Image.open(R/a.get('masterPNG',a['file'])).convert('RGBA'),hi,name=key)
runtime=Group.new(psd,'81_紧边项目PNG母版_隐藏');runtime.visible=False
for key,im in images.items():PixelLayer.frompil(im,runtime,name=key)
scene=Group.new(psd,'90_当前场景_裁切偏移已补偿')
for r in live:
 if r['active']:
  m=np.linalg.inv(np.array(r['matrix']));raster=images[r['assetKey']].transform((W,H),Image.Transform.AFFINE,tuple(m[:2,:].ravel()),Image.Resampling.BICUBIC);bb=raster.getchannel('A').getbbox()
  if bb:PixelLayer.frompil(raster.crop(bb),scene,name=r['nodeName'],left=bb[0],top=bb[1])
for l in psd.descendants():l.name=l.name
newsource=O/'Level003_2000_紧边裁切与当前场景.psd';psd.save(newsource);assert sha(source)==sourcehash;psd=PSDImage.open(newsource);psd[1].visible=True;layers={l.name:l for l in psd[1]}
for key,im in images.items():
 l=layers[key];raw=l.topil().convert('RGBA');raw.putalpha(l.composite(viewport=l.bbox,force=True).getchannel('A'));assert np.array_equal(np.array(raw),np.array(im)),key
# Apply only after exact pixels, transforms and scene reconstruction passed.
assert sha(PF)==sha(snapshot/'level-livestream/prefabs/chapters/Level003.prefab'),'Prefab edited during staging'
for key,crop in crops.items():
 path=R/assets[key]['file'];im=images[key];im.save(path,optimize=True);mp=Path(str(path)+'.meta');meta=read(mp);sf=meta['subMetas']['f9941']['userData'];sf.update(width=im.width,height=im.height,rawWidth=im.width,rawHeight=im.height,trimX=0,trimY=0,offsetX=0,offsetY=0);write(mp,meta)
write(PF,pf);write(R/'configs/levels/chapters/chapter-03.json',cfg);write(B/'configs/chapter-03.json',cfg);si=read(B/'configs/scene-items.json');si['items']=cfg['items'];write(B/'configs/scene-items.json',si)
rowsbyid={r['id']:r for r in report['layers']}
for r in live:
 if r['role']!='item':continue
 row=rowsbyid[r['id']];row.update(box=r['box'],authoredSize=r['size'],nodeScale=r['scale'],shape=defs[r['id']]['shape'],alphaTrimCrop=crops[r['assetKey']],pixelToSceneMatrix=r['matrix'])
report.update(sourceMode='prefab-authority-tight-alpha-v5',previousTrimSourcePSD=rel(source),previousTrimSourceSHA256=sourcehash,sourcePSD=rel(newsource),sourceSHA256=sha(newsource),authorityPrefabSHA256=sha(PF),assets=list(assets.values()),outputDirectory=rel(O),textureBytes=sum((R/a['file']).stat().st_size for a in assets.values()),sceneCentersPreserved=False,visibleArtworkPlacementPreserved=True,alphaPaddingCropped=True,trimPaddingPixels=2);write(R/'docs/generated/livestream-import.json',report)
rev=read(R/'configs/art/livestream-sprite-revision.json');rev.update(version=report['sourceMode'],sourceMode=report['sourceMode'],sourcePSD=rel(newsource),sourceSHA256=report['sourceSHA256'],alphaPaddingCropped=True,visibleArtworkPlacementPreserved=True);write(R/'configs/art/livestream-sprite-revision.json',rev);policy=read(R/'configs/levels/livestream-collection.json');policy.update(sourcePSD=rel(newsource),sourceSHA256=report['sourceSHA256'],authorityPrefabSHA256=sha(PF));write(R/'configs/levels/livestream-collection.json',policy)
props=read(PROD/'props.json')
for row in props['instances']:row['shape']=defs[row['id']]['shape']
write(PROD/'props.json',props);sc=read(PROD/'scene.json');sc['sourcePsd']=rel(newsource);write(PROD/'scene.json',sc);ledger=read(R/'configs/campaigns/human-unclaimed-v2/assets.json');files={a['file'] for a in assets.values()}
for e in ledger['entries']:
 if e.get('path') in files:e['sourcePsd']=rel(newsource)
write(R/'configs/campaigns/human-unclaimed-v2/assets.json',ledger)
result=dict(passed=True,sceneSize=[W,H],inspectedProps=len(crops),trimmedProps=sum(c['changed'] for c in changes),safePaddingPixels=2,oldPixelArea=sum(c['oldSize'][0]*c['oldSize'][1] for c in changes),newPixelArea=sum(c['newSize'][0]*c['newSize'][1] for c in changes),visiblePixelCoordinatesMaxError=maxerror,scenePixelMeanError=float(diff.mean()),scenePixelMaxError=int(diff.max()),backgroundByteParity=True,originalPSDUnmodified=True,spriteUUIDsPreserved=True,nodeRotationScaleHierarchyPreserved=True,ordersUnmodified=True,changes=changes,liveRows=live,snapshot=rel(snapshot));write(O/'裁切与位置补偿校验.json',result);print(json.dumps({k:v for k,v in result.items() if k not in ['changes','liveRows']},ensure_ascii=True),flush=True)
