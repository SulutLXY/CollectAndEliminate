"""Replace Level002 with the user's resized layered PSD. No art regeneration."""
from pathlib import Path
import json,sys,hashlib,shutil,collections,re
import numpy as np,cv2
R=Path(__file__).resolve().parents[1]
exec(compile((R/'tools/import-ui-psd.py').read_text(encoding='utf-8').split('\nPAGES=')[0],str(R/'tools/import-ui-psd.py'),'exec'))
def read(p):return json.loads(p.read_text(encoding='utf-8'))
O=R/'outputs/Level002_新版餐厅_1600项目入库';O.mkdir(parents=True,exist_ok=True)
source=R/'outputs/Level002_新版餐厅_双图分层PSD/Level002_新版餐厅_原位切图.psd';digest=hashlib.sha256(source.read_bytes()).hexdigest();psd=PSDImage.open(source);assert psd.size==(1600,1600)
B=bundle_dir('level-restaurant');pf=B/'prefabs/chapters/Level002.prefab';old=read(R/'docs/generated/restaurant-import.json');assert old.get('sourceSHA256')!=digest,'This PSD revision is already installed.'
snapshot=O/'替换前快照';assert not snapshot.exists(),'Snapshot exists: review before running migration again.';snapshot.mkdir();shutil.copytree(B,snapshot/'level-restaurant')
for path in ['configs/levels/chapters/chapter-02.json','configs/levels/registry.json','configs/levels/restaurant-collection.json','configs/art/restaurant-sprite-revision.json','docs/generated/restaurant-import.json','configs/campaigns/human-unclaimed-v2/assets.json']:
 dest=snapshot/path;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(R/path,dest)
cp=R/'configs/campaigns/human-unclaimed-v2/levels/level-002';shutil.copytree(cp,snapshot/'production-level-002')
groups={'绿植杂物':'misc','调味用品':'condiment','包装纸箱':'package','餐具':'dish','清洁用品':'cleaning','厨具':'cookware','单据文具':'misc'};names={'misc':'杂物','condiment':'调味用品','package':'外卖包装','dish':'餐具','cleaning':'清洁用品','cookware':'厨具'}
base=next(l for l in psd if l.name.startswith('00_'));foreground=next(g for g in psd if g.name.startswith('20_'));source_rows={int(r['index']):r for r in read(source.parent/'图层坐标与切图清单.json')['rows']};assets={};rows=[];images={};bgkey='backgrounds/restaurant_v2_1600'
def export(layer,key):
 im=layer.topil().convert('RGBA');im.putalpha(layer.composite(viewport=layer.bbox,force=True).getchannel('A'));path=B/'textures'/(key+'.png');dirs(path.parent);im.save(path,optimize=True);frame=image_meta(path,im.size);m=read(Path(str(path)+'.meta'));m['userData']['fixAlphaTransparencyArtifacts']=True;m['subMetas']['f9941']['userData']['packable']=False;write(Path(str(path)+'.meta'),m);assets[key]=dict(assetKey=key,path=path.relative_to(B).with_suffix('').as_posix(),spriteFrame=frame,nativePsdLayer=layer.name,textureSize=list(im.size),instances=[]);images[key]=im;return im
bg=export(base,bgkey);assert bg.size==(1600,1600)
for group in foreground:
 assert group.name in groups,group.name
 for l in group:
  if l.is_group() or not l.visible:continue
  index=int(l.name[:3]);src=source_rows[index];kind=groups[group.name];key=f'props/{kind}/restaurant-v2/{index:03d}';im=export(l,key);assert max(im.size)<=512,('Unexpected oversized prop',l.name,im.size);x,y,xr,yb=l.bbox;w,h=im.size;assert (xr-x,yb-y)==im.size
  cs,_=cv2.findContours(np.uint8(np.array(im.getchannel('A'))>90),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE);polys=[cv2.approxPolyDP(c,.5,True).reshape(-1,2) for c in cs if cv2.contourArea(c)>1];shape=[[round(float(v),7) for px,py in c for v in [px/w,py/h]] for c in polys if len(c)>=3];assert shape,l.name
  ident=f'restaurant-v2-{index:03d}';assets[key]['instances'].append(ident);rows.append(dict(id=ident,index=index,name=l.name,displayName=src['name'],kind=kind,assetKey=key,box=[x,y,w,h],rotationDegrees=0,uniformPixelToScene=1,shape=shape,partial=src['partial'],nativePsdLayer=l.name))
assert len(rows)==84
def binding(p,n,ident,role,key):
 u=read(R/'assets/scripts/levels/ChapterBinding.ts.meta')['uuid'];h=u.replace('-','');chars='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/';typ=h[:5]+''.join(chars[int(h[i:i+3],16)>>6]+chars[int(h[i:i+3],16)&63] for i in range(5,32,3));p.component(n,{'__type__':typ,'id':ident,'role':role,'assetKey':key})
p=Prefab('Level002');p.data[p.data[p.root]['_components'][0]['__id__']]['_contentSize'].update(width=1600,height=1600);p.data[p.root]['__editorExtras__'].update(sourcePSD=source.relative_to(R).as_posix(),sourceSHA256=digest,restaurantSpriteRevision='restaurant-redesign-1600-v1')
roots={n:p.node(n,p.root,0,0,1600,1600) for n in ['Background','Furniture','Items','Hotspots','StoryAnchors','Effects']}
def sprite(name,parent,box,key,ident,role):
 x,y,w,h=box;p.sprite(name,parent,[x+375-800,y+834-800,w,h],assets[key]['spriteFrame']);n=p.data[parent]['_children'][-1]['__id__'];binding(p,n,ident,role,key)
sprite('新版餐厅背景',roots['Background'],[0,0,1600,1600],bgkey,'restaurant-background','background')
for row in rows:sprite(row['name'],roots['Items'],row['box'],row['assetKey'],row['id'],'item')
p.save(pf)
cfg=read(R/'configs/levels/chapters/chapter-02.json');cfg['items']=[dict(id=r['id'],name=r['displayName'],kind=r['kind'],assetKey=r['assetKey'],shape=r['shape']) for r in rows];stock=dict(collections.Counter(r['kind'] for r in rows));q={}
for k,n in stock.items():
 count=max(2,(n+6)//7);a,b=divmod(n,count);q[k]=[a+(j>=count-b) for j in range(count)];assert min(q[k])>=3
cfg['orders']=[dict(id=f'restaurant-{k}-{wave+1}',kind=k,required=values[wave]) for wave in range(max(map(len,q.values()))) for k,values in q.items() if wave<len(values)];cfg['story']['kindNames']=names;cfg['story']['remark']='餐具、厨具、外卖包装与清洁用品分开搬；散件归为杂物，同类分批交付。';cfg['storyManagedBy']='restaurant-redesign-v2';write(R/'configs/levels/chapters/chapter-02.json',cfg);write(B/'configs/chapter-02.json',cfg);write(B/'configs/scene-items.json',dict(version=2,id='restaurant-level-002',items=cfg['items'],stock=stock))
write(R/'configs/levels/restaurant-collection.json',dict(version=2,sceneSize=[1600,1600],sourceSize=[1600,1600],sourceCoordinateFactor=1,rootScale=[1,1,1],orderBatchSize={'min':3,'max':7},orderQuantities=q,categories=[dict(kind=k,name=names[k]) for k in stock],aliases={},mergedInstances={},sourcePSD=source.relative_to(R).as_posix(),layoutAuthority='scene-prefab',partialArtworkCount=sum(r['partial'] for r in rows)))
revision=dict(version='restaurant-redesign-1600-v1',sourcePSD=source.relative_to(R).as_posix(),sourceSHA256=digest,sourceMode='user-resized-layered-psd',redrawnMasters=0,partialOriginalSlicesAllowed=True,partialArtworkCount=sum(r['partial'] for r in rows));write(R/'configs/art/restaurant-sprite-revision.json',revision)
report=dict(sourcePSD=source.relative_to(R).as_posix(),sourceSHA256=digest,sourceMode=revision['sourceMode'],bundle='level-restaurant',scenePrefab=pf.relative_to(R).as_posix(),designSize=[1600,1600],sceneScale=[1,1,1],collectibleInstances=len(rows),sharedStyles=len(assets),redrawnMasters=0,redrawnInstances=0,partialLayers=sum(r['partial'] for r in rows),stock=stock,assets=list(assets.values()),layers=rows,orders=cfg['orders']);write(R/'docs/generated/restaurant-import.json',report)
campaign=R/'configs/campaigns/human-unclaimed-v2';ledger=read(campaign/'assets.json');oldpaths={resolve_ui_asset(B/(a['path']+'.png')).relative_to(R).as_posix() for a in old['assets']};ledger['entries']=[e for e in ledger['entries'] if e.get('path') not in oldpaths]
for key,a in assets.items():ledger['entries'].append(dict(id='restaurant-'+uid(key)[:12],kind='restaurant-texture',name=key,path=(B/(a['path']+'.png')).relative_to(R).as_posix(),status='imported',required=True,reuseOf=None,reviewStatus='partial-artwork' if any(row['assetKey']==key and row['partial'] for row in rows) else 'assembled',spriteFrame=a['spriteFrame'],sourcePsd=report['sourcePSD']))
write(campaign/'assets.json',ledger);sc=read(cp/'scene.json');sc.update(designSize=[1600,1600],sourcePsd=report['sourcePSD'],backgroundAssetId='restaurant-'+uid(bgkey)[:12],layoutAuthority='scene-prefab');write(cp/'scene.json',sc)
props=read(cp/'props.json');props.update(categories=[dict(id='restaurant-category-'+k,kind=k,name=names[k],assetIds=['restaurant-'+uid(key)[:12] for key in assets if key.startswith('props/'+k+'/')],variants=[],instanceCount=stock[k],orderQuantity=stock[k],matchingPolicy='primary-kind',layoutStatus='assembled',notes='用户1600PSD原位切图；标记为partial的对象仍需后续补绘。') for k in stock],instances=[dict(id=row['id'],assetKey=row['assetKey'],assetId='restaurant-'+uid(row['assetKey'])[:12],categoryKind=row['kind'],role='item',shape=row['shape']) for row in rows]);write(cp/'props.json',props);lv=read(cp/'level.json');lv['orderWaves']=[dict(id='staggered-schedule',orders=cfg['orders'])];lv['completion'].update(requiredCategories=[c['id'] for c in props['categories']],collectibleCount=len(rows));lv['production'].update(scene='assembled',props='configured');write(cp/'level.json',lv)
# Old bundle PNGs are removed only after checking all other scene/prefab references.
refs='\n'.join(f.read_text(encoding='utf-8',errors='replace') for ext in ['*.prefab','*.scene'] for f in (R/'assets').rglob(ext));retained=[]
for a in old['assets']:
 oldpath=resolve_ui_asset(B/(a['path']+'.png'));assert oldpath.resolve().is_relative_to((B/'textures').resolve())
 if a['spriteFrame'] in refs:retained.append(a['assetKey']);continue
 if oldpath.exists():oldpath.unlink()
 mp=Path(str(oldpath)+'.meta')
 if mp.exists():mp.unlink()
assert not retained,('Old textures still referenced',retained)
report['textureBytes']=sum(f.stat().st_size for f in B.rglob('*.png'));write(R/'docs/generated/restaurant-import.json',report);psd.composite(ignore_preview=True).convert('RGB').save(O/'1600_PSD原稿拼合.png')
print('Installed redesigned Level002:',len(rows),'props;',len(assets),'PNG; stock',stock,flush=True)
