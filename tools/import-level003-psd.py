"""Export the user's actual 1800px PSD, preserving authored positions and order."""
from pathlib import Path
import json,math,hashlib,collections,shutil,csv
import cv2,numpy as np
R=Path(__file__).resolve().parents[1]
exec(compile((R/'tools/import-ui-psd.py').read_text(encoding='utf-8').split('\nPAGES=')[0],str(R/'tools/import-ui-psd.py'),'exec'))
O=R/'outputs/Level003_1800入库';O.mkdir(exist_ok=True)
SOURCE=R/'outputs/Level003_直播客厅_原图分层PSD/Level003_直播客厅_原图裁切分层.psd';B=R/'assets/bundles/LevelPart/level-livestream';PF=B/'prefabs/chapters/Level003.prefab'
assert not PF.exists(),'Level003 already exists. Preserve authored placement; do not overwrite it with the first-import tool.'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
psd=PSDImage.open(SOURCE);assert psd.size==(1800,1800),'Use the user-edited 1800px source PSD.'
hash_before=hashlib.sha256(SOURCE.read_bytes()).hexdigest();bg=next(l for l in psd if l.name.startswith('00_'));fg=next(g for g in psd if g.name.startswith('20_'));assert bg.bbox==(0,0,1800,1800)
for filename,path in [('chapter-03.json',R/'configs/levels/chapters/chapter-03.json'),('registry.json',R/'configs/levels/registry.json')]:
 if not (O/('接入前_'+filename)).exists():shutil.copyfile(path,O/('接入前_'+filename))
NAMES={'equipment':'摄影设备','lighting':'灯具','pet':'宠物用品','tool':'工具','paper':'纸质物品','misc':'杂物'}
def classify(index,name):
 if 67<=index<=76:return 'pet'
 if any(v in name for v in ['小票','单据','杂志','书本','信封','硬皮本','长尾夹','点单夹板']):return 'paper'
 if '灯' in name and '引出线' not in name or name in ['红色手电筒','蓝色发光棒']:return 'lighting'
 if any(v in name for v in ['电钻含','扳手','卷尺','胶带','挂扣','尖嘴钳','螺栓','齿轮','螺丝','套筒','订书机','手套','分格工具盒']):return 'tool'
 if any(v in name for v in ['摄影','航空箱','工具箱','脚架','云台','耳机','相机','麦克风','电脑','镜头','电源','电池','调音','快捷键','充电宝','存储卡','插线板','线缆','线圈']):return 'equipment'
 return 'misc'
def layer_image(l):
 im=l.topil().convert('RGBA');im.putalpha(l.composite(viewport=l.bbox,force=True).getchannel('A'));return im
assets={};images={};byhash={};rows=[]
def export(l,key,category):
 im=layer_image(l);assert im.size==l.size and im.getchannel('A').getbbox(),l.name
 digest=hashlib.sha256(im.tobytes()+str(im.size).encode()).hexdigest()
 if digest in byhash:return byhash[digest],im
 byhash[digest]=key;png=resolve_ui_asset(B/'textures'/category/(key.split('/')[-1]+'.png'));dirs(png.parent);save_runtime_image(im,png);frame=image_meta(png,im.size)
 m=read(Path(str(png)+'.meta'));m['userData']['fixAlphaTransparencyArtifacts']=True;m['subMetas']['f9941']['userData']['packable']=False;m['subMetas']['6c48a']['userData']['mipfilter']='linear';write(Path(str(png)+'.meta'),m)
 assets[key]=dict(assetKey=key,path=png.relative_to(B).with_suffix('').as_posix(),spriteFrame=frame,nativePsdLayer=l.name,textureSize=list(im.size),pixelSHA256=digest,instances=[]);images[key]=im;return key,im
bgkey,bgim=export(bg,'backgrounds/直播客厅_背景','backgrounds')
for group in fg:
 if not group.visible:continue
 for layer in group:
  if not layer.visible:continue
  assert layer.kind=='pixel' and layer.opacity==255,('unsupported layer state',layer.name)
  index=int(layer.name[:3]);name=layer.name[4:].split('__')[0];kind=classify(index,name);key,im=export(layer,f'props/{kind}/{index:03d}_{name}','props/'+kind)
  x,y,xr,yb=layer.bbox;mask=np.uint8(np.array(im.getchannel('A'))>90);cs,_=cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE);polys=[cv2.approxPolyDP(c,.6,True).reshape(-1,2) for c in cs if cv2.contourArea(c)>1]
  shape=[[round(float(v),6) for px,py in p for v in [px/im.width,py/im.height]] for p in polys if len(p)>=3];assert shape,layer.name
  row=dict(id=f'level003-{index:03d}',index=index,name=name,nodeName=layer.name,kind=kind,assetKey=key,sourceGroup=group.name,sourceLayer=layer.name,box=[x,y,xr-x,yb-y],rotationDegrees=0,shape=shape,partial='待补全' in layer.name)
  rows.append(row);assets[key]['instances'].append(row['id'])
assert len(rows)==119 and len({r['id'] for r in rows})==119
p=Prefab('Level003');p.data[p.data[p.root]['_components'][0]['__id__']]['_contentSize'].update(width=1800,height=1800);p.data[p.root]['__editorExtras__'].update(sourcePSD=SOURCE.relative_to(R).as_posix(),sourceSHA256=hash_before,sceneSize=[1800,1800],layoutAuthority='user-edited-psd')
groups={name:p.node(name,p.root,0,0,1800,1800) for name in ['Background','Furniture','Items','Hotspots','StoryAnchors','Effects']}
u=read(R/'assets/scripts/levels/ChapterBinding.ts.meta')['uuid'];h=u.replace('-','');chars='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/';typ=h[:5]+''.join(chars[int(h[i:i+3],16)>>6]+chars[int(h[i:i+3],16)&63] for i in range(5,32,3))
def sprite(name,parent,box,key,ident,role):
 x,y,w,h=box;p.sprite(name,parent,[x+375-900,y+834-900,w,h],assets[key]['spriteFrame']);n=p.data[parent]['_children'][-1]['__id__'];p.component(n,dict(__type__=typ,id=ident,role=role,assetKey=key));return n
sprite('直播客厅_背景',groups['Background'],[0,0,1800,1800],bgkey,'level003-background','background')
for row in rows:sprite(row['nodeName'],groups['Items'],row['box'],row['assetKey'],row['id'],'item')
dirs(PF.parent);p.save(PF)
items=[{k:r[k] for k in ['id','assetKey','kind','name','shape']} for r in rows];stock=dict(collections.Counter(r['kind'] for r in rows))
def batches(n):
 count=max(2,math.ceil(n/7));assert n>=count*3,(n,count);a,b=divmod(n,count);return [a+(i>=count-b) for i in range(count)]
quantities={k:batches(n) for k,n in stock.items()};orders=[dict(id=f'livestream-{kind}-{i+1}',kind=kind,required=counts[i]) for i in range(max(map(len,quantities.values()))) for kind,counts in quantities.items() if i<len(counts)]
cfg=read(R/'configs/levels/chapters/chapter-03.json');cfg.update(items=items,orders=orders,storyManagedBy='livestream-scene-v1',storyStatus='scene-integration-placeholder')
cfg['story']=dict(id=3,title='凶宅直播间：身后有人',room='凶宅公寓客厅',atmosphere='深夜直播间',furniture=[],client='直播间委托人',remark='摄影设备、灯具与杂物分开装箱，同类物件分批交付。',chain=None,phaseComplete=False,kindNames=NAMES,essentialId=None,essentialName=None,intro=[dict(speaker='牛头',text='第三张搬家单，直播间的客厅。摄影设备、灯具和杂物分开装，按眼前的工单来。',portrait='bull-head:recite'),dict(speaker='马面',text='拖动画面检查四周，被挡住的先放一放，暂存栏只有七格。',portrait='horse-face:scratch_head')],awakening=[],ending=[dict(speaker='牛头',text='物件清点完毕，搬运单已签收。',portrait='bull-head:stamp')],specials=[],relicId=None,provisionalInventory=False)
write(R/'configs/levels/chapters/chapter-03.json',cfg);dirs(B/'configs');write(B/'configs/chapter-03.json',cfg);meta(B/'configs/chapter-03.json','json','1.0.0');write(B/'configs/scene-items.json',dict(version=1,id='livestream-level-003',stock=stock,items=items));meta(B/'configs/scene-items.json','json','1.0.0')
registry=read(R/'configs/levels/registry.json');entry=next(e for e in registry['levels'] if e['id']=='chapter-03');entry.update(title=cfg['story']['title'],scene={'bundle':'level-livestream','path':'prefabs/chapters/Level003'},config={'bundle':'level-livestream','path':'configs/chapter-03'},designSize=[1800,1800],scenePresentation='native-pan');write(R/'configs/levels/registry.json',registry)
report=dict(sourcePSD=SOURCE.relative_to(R).as_posix(),sourceSHA256=hash_before,bundle='level-livestream',scenePrefab=PF.relative_to(R).as_posix(),designSize=[1800,1800],sceneScale=[1,1,1],backgroundUnmodified=True,textureResizeApplied=False,collectibleInstances=len(rows),sharedStyles=len(assets),stock=stock,assets=list(assets.values()),layers=rows,orders=orders,partialLayers=sum(r['partial'] for r in rows),textureBytes=sum(f.stat().st_size for f in B.rglob('*.png')));write(R/'docs/generated/livestream-import.json',report)
write(R/'configs/art/livestream-sprite-revision.json',dict(version='user-1800-psd-v1',sourcePSD=report['sourcePSD'],sourceSHA256=hash_before,sourceMode='native-user-psd',hiddenPartsRedrawn=False))
write(R/'configs/levels/livestream-collection.json',dict(version=1,sourcePSD=report['sourcePSD'],sceneSize=[1800,1800],rootScale=[1,1,1],orderBatchSize={'min':3,'max':7},orderQuantities=quantities,layoutAuthority='scene-prefab',partialArtworkMarked=True))
production=R/'configs/campaigns/human-unclaimed-v2';folder=production/'levels/level-003';ledger=read(production/'assets.json');entries={a['id']:a for a in ledger['entries']}
for key,a in assets.items():
 ident='livestream-'+uid(key)[:12];entries[ident]=dict(id=ident,kind='livestream-texture',name=key,path=(B/(a['path']+'.png')).relative_to(R).as_posix(),status='imported',required=True,reuseOf=None,reviewStatus='source-cutout-partial-review-required' if any(r['assetKey']==key and r['partial'] for r in rows) else 'assembled',spriteFrame=a['spriteFrame'],sourcePsd=report['sourcePSD'])
entries['level-003-scene-prefab'].update(path=report['scenePrefab'],status='imported',reviewStatus='assembled');write(production/'assets.json',dict(version=1,entries=list(entries.values())))
scene=read(folder/'scene.json');scene.update(designSize=[1800,1800],designSizeStatus='confirmed',sourcePsd=report['sourcePSD'],backgroundAssetId='livestream-'+uid(bgkey)[:12],variantAssetIds=[]);write(folder/'scene.json',scene)
props=read(folder/'props.json');props.update(categories=[dict(id='livestream-category-'+k,kind=k,name=NAMES[k],assetIds=['livestream-'+uid(key)[:12] for key in assets if key.startswith('props/'+k+'/')],variants=[],instanceCount=n,orderQuantity=n,matchingPolicy='primary-kind',layoutStatus='assembled',notes='直接采用用户1800 PSD可见图层；原有遮挡待补全标记保留。') for k,n in stock.items()],instances=[dict(id=r['id'],assetKey=r['assetKey'],assetId='livestream-'+uid(r['assetKey'])[:12],categoryKind=r['kind'],role='item',shape=r['shape']) for r in rows]);write(folder/'props.json',props)
level=read(folder/'level.json');level.update(status='scene-assembled',runtimePreviewEnabled=True,runtimeBinding={'registryId':'chapter-03','bundle':'level-livestream','scene':'prefabs/chapters/Level003','scenePresentation':'native-pan'},orderWaves=[dict(id='staggered-schedule',orders=orders)],trayCapacity=7);level['completion'].update(type='all-orders',requiredCategories=[c['id'] for c in props['categories']],collectibleCount=len(items));level['production'].update(scene='assembled',props='configured');write(folder/'level.json',level)
assert hash_before==hashlib.sha256(SOURCE.read_bytes()).hexdigest(),'User PSD modified!'
with (O/'1800图层与资源清单.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f);w.writerow(['实例ID','PSD图层','分类','X','Y','宽','高','待补全','PNG']);[w.writerow([r['id'],r['sourceLayer'],NAMES[r['kind']],*r['box'],r['partial'],'assets/bundles/LevelPart/level-livestream/'+assets[r['assetKey']]['path']+'.png']) for r in rows]
print('Imported Level003 native 1800 PSD:',len(rows),'items;',len(assets),'PNGs; stock',stock,flush=True)
