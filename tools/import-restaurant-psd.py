"""Build the approved Level002 scene, shared PSD masters, runtime PNGs and bindings.

Scene placement belongs to the prefab. Rebuilding an existing layout is explicit.
The original approved 1254px PSD is retained; the production PSD is 1600px.
"""
from pathlib import Path
import json, math, shutil, collections, hashlib, sys
import numpy as np, cv2
R=Path(__file__).resolve().parents[1]
exec(compile((R/'tools/import-ui-psd.py').read_text(encoding='utf-8').split('\nPAGES=')[0],str(R/'tools/import-ui-psd.py'),'exec'))
from psd_tools.api.layers import Group, PixelLayer
revision_path=R/'configs/art/restaurant-sprite-revision.json'
if revision_path.exists() and json.loads(revision_path.read_text(encoding='utf-8')).get('partialOriginalSlicesAllowed') is False:
 raise SystemExit('Legacy importer disabled: Level002 now uses complete-v2 independent objects. Export from the current PSD; do not restore old partial slices.')
O=R/'outputs/Level002_打烊餐馆_1600场景入库_20261218'
B=R/'assets/bundles/LevelPart/level-restaurant'
def read(p): return json.loads(p.read_text(encoding='utf-8'))
plan=read(O/'补绘格位与复用规划.json'); provenance=read(O/'补绘来源.json')
source=R/plan['sourcePSD']; old=source.parent
rows=read(old/'图层坐标与切图清单.json')['items']; byindex={r['index']:r for r in rows}
aliases={int(k):v for k,v in plan['aliases'].items()}; retired={int(k):v for k,v in plan['retired'].items()}
kinds={'餐具':'dish','包装':'package','厨具':'cookware','清洁用品':'cleaning','调味用品':'condiment','单据文具':'document'}
names={'dish':'餐具','package':'外卖包装','cookware':'厨具','cleaning':'清洁用品','condiment':'调味用品','document':'单据杂物'}
factor=1600/1254; pf=B/'prefabs/chapters/Level002.prefab'
assert not pf.exists() or '--rebuild-layout' in sys.argv,'Layout already exists. Use --rebuild-layout only when replacing authored placement.'
backup=O/'接入前快照';backup.mkdir(exist_ok=True)
for name,p in [('chapter-02.json',R/'configs/levels/chapters/chapter-02.json'),('registry.json',R/'configs/levels/registry.json')]:
 if not (backup/name).exists():shutil.copyfile(p,backup/name)
campaign=R/'configs/campaigns/human-unclaimed-v2'; cp=campaign/'levels/level-002'
for p in cp.glob('*.json'):
 if not (backup/('production-'+p.name)).exists():shutil.copyfile(p,backup/('production-'+p.name))

def cleaned(im,generated=False):
 arr=np.array(im.convert('RGBA')); a=arr[:,:,3].copy()
 # Preserve generated RGB and true alpha. Remove isolated stray edge pixels only.
 n,labels,stats,_=cv2.connectedComponentsWithStats(np.uint8(a>80),8)
 keep=np.zeros(a.shape,np.uint8)
 for label in range(1,n):
  if stats[label,cv2.CC_STAT_AREA]>=max(6,stats[1:,cv2.CC_STAT_AREA].max()*.0015):keep[labels==label]=1
 reach=cv2.dilate(keep,np.ones((5,5),np.uint8));a[reach==0]=0;a[a<12]=0;arr[:,:,3]=a
 out=Image.fromarray(arr);box=out.getchannel('A').getbbox();assert box
 if generated:
  out=out.crop(box);pad=Image.new('RGBA',(out.width+6,out.height+6));pad.alpha_composite(out,(3,3));out=pad
 return out

redraws={}
for kind,g in plan['groups'].items():
 local_atlas=O/(kind+'_补全重绘合集.png')
 atlas_source=local_atlas if local_atlas.exists() else Path(provenance[kind]['path'])
 atlas=Image.open(atlas_source).convert('RGBA');assert atlas.getchannel('A').getextrema()[0]==0
 if atlas_source.resolve()!=local_atlas.resolve():shutil.copyfile(atlas_source,local_atlas)
 cw,ch=atlas.width/g['columns'],atlas.height/g['rows']
 for slot in g['slots']:
  i=slot['cell'];box=(round(i%4*cw),round(i//4*ch),round((i%4+1)*cw),round((i//4+1)*ch))
  im=cleaned(atlas.crop(box),True)
  # Native artwork is kept in the source atlas; runtime masters need at most two
  # texture pixels per scene pixel. Keep the resizing uniform, never squash axes.
  _,_,bw,bh=slot['sourceBox'];target=(max(24,round(bw*factor*2)),max(24,round(bh*factor*2)))
  if slot['index']==31:target=(80,180) # Joined grinder includes its glass chamber.
  im.thumbnail((min(512,target[0]),min(512,target[1])),Image.Resampling.LANCZOS)
  redraws[slot['index']]=im
assert len(redraws)==52
psd0=PSDImage.open(source)
native={int(l.name[:3]):l for l in psd0.descendants() if not l.is_group() and l.name[:3].isdigit()}
for group in psd0:
 if group.name.startswith(('20_','99_')):group.visible=False
background=psd0.composite(ignore_preview=True).convert('RGBA').resize((1600,1600),Image.Resampling.LANCZOS)
background=background.convert('RGB').quantize(colors=256,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE).convert('RGBA')
for group in psd0:
 if group.name.startswith('20_'):group.visible=True
masters={'backgrounds/打烊餐馆_空场景':background}; placements=[]
for r in rows:
 idx=r['index']
 if idx in retired:continue
 mother=aliases.get(idx,idx);kind=kinds[r['kind']];key=f'props/{kind}/{mother:03d}_{byindex[mother]["name"]}'
 if key not in masters:
  layer=native[mother];masters[key]=redraws.get(mother)
  if masters[key] is None:masters[key]=cleaned(layer.composite(viewport=layer.bbox,force=True))
 im=masters[key];x,y,w,h=r['box']
 if idx in (31,72):
  other=byindex[35 if idx==31 else 73]['box'];xr=max(x+w,other[0]+other[2]);yb=max(y+h,other[1]+other[3]);x=min(x,other[0]);y=min(y,other[1]);w=xr-x;h=yb-y
 cx,cy=(x+w/2)*factor,(y+h/2)*factor;angle=0
 if mother==88:
  target={48:21.1,78:43.2,88:44.3,96:26.6}[idx]
  yy,xx=np.where(np.array(im.getchannel('A'))>90);v=np.linalg.eigh(np.cov(np.stack([xx,yy])))[1][:,-1];actual=math.degrees(math.atan2(v[1],v[0]))%180
  angle=actual-target
  a=math.radians(angle);rw=abs(im.width*math.cos(a))+abs(im.height*math.sin(a));rh=abs(im.width*math.sin(a))+abs(im.height*math.cos(a));scale=min(w*factor/rw,h*factor/rh)
 elif mother in redraws:scale=min(w*factor/im.width,h*factor/im.height)
 else:scale=factor
 sw,sh=im.width*scale,im.height*scale
 placements.append(dict(id=r['id'],index=idx,name=f'{idx:03d}_{r["name"]}',displayName=r['name'],kind=kind,assetKey=key,motherIndex=mother,sourceBox=r['box'],box=[cx-sw/2,cy-sh/2,sw,sh],rotationDegrees=angle,uniformPixelToScene=scale,redrawn=mother in redraws))

# Keep hidden full-resolution reusable masters in the production PSD. Export these,
# rather than the transformed/overlapped visible layer fragments, into the engine.
psd=PSDImage.new('RGB',(1600,1600),color=(7,11,18));mg=Group.new(psd,'80_入库共享母版_隐藏');mg.visible=False
for key,im in masters.items():PixelLayer.frompil(im,mg,name=key)
sg=Group.new(psd,'90_Level002_1600场景拼图')
PixelLayer.frompil(background,sg,name='000_空场景_家具对齐已合成')
for r in placements:
 im=masters[r['assetKey']];x,y,w,h=r['box'];raster=im.resize((max(1,round(w)),max(1,round(h))),Image.Resampling.LANCZOS)
 if r['rotationDegrees']:raster=raster.rotate(r['rotationDegrees'],Image.Resampling.BICUBIC,expand=True)
 PixelLayer.frompil(raster,sg,name=r['name'],left=round(x+(w-raster.width)/2),top=round(y+(h-raster.height)/2))
for l in psd.descendants():l.name=l.name
production_psd=O/'Level002_打烊餐馆_1600入库拼图.psd';psd.save(production_psd)
psd=PSDImage.open(production_psd);psd.composite(ignore_preview=True).convert('RGB').save(O/'Level002_1600场景拼图.png')
psd[0].visible=True
master_layers={l.name:l for l in psd[0]};assets={}
for key in masters:
 l=master_layers[key];im=l.composite(viewport=l.bbox,force=True).convert('RGBA');masters[key]=im
 png=B/'textures'/(key+'.png');dirs(png.parent)
 if key.startswith('backgrounds/'):
  im.convert('RGB').quantize(colors=256,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE).save(png,optimize=True)
 else:im.save(png,optimize=True)
 frame=image_meta(png,im.size)
 m=read(Path(str(png)+'.meta'));m['userData']['fixAlphaTransparencyArtifacts']=True;m['subMetas']['f9941']['userData']['packable']=False;m['subMetas']['6c48a']['userData']['mipfilter']='linear';write(Path(str(png)+'.meta'),m)
 assets[key]=dict(assetKey=key,path=png.relative_to(B).with_suffix('').as_posix(),spriteFrame=frame,textureSize=list(im.size),nativePsdLayer=key,instances=[])
 dest=O/'入库母版PNG'/(key+'.png');dest.parent.mkdir(parents=True,exist_ok=True);im.save(dest)

def binding(p,n,ident,role,key):
 u=json.loads((R/'assets/scripts/levels/ChapterBinding.ts.meta').read_text())['uuid'];h=u.replace('-','');chars='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/'
 typ=h[:5]+''.join(chars[int(h[i:i+3],16)>>6]+chars[int(h[i:i+3],16)&63] for i in range(5,32,3))
 p.component(n,{'__type__':typ,'id':ident,'role':role,'assetKey':key})
def sprite(p,name,parent,box,key):
 x,y,w,h=box;p.sprite(name,parent,[x+375-800,y+834-800,w,h],assets[key]['spriteFrame']);return p.data[parent]['_children'][-1]['__id__']
p=Prefab('Level002');p.data[p.data[p.root]['_components'][0]['__id__']]['_contentSize'].update(width=1600,height=1600)
p.data[p.root]['__editorExtras__'].update(restaurantSpriteRevision='20261218-restaurant-1600-v1',sourcePSD=production_psd.relative_to(R).as_posix())
groups={g:p.node(g,p.root,0,0,1600,1600) for g in ['Background','Furniture','Items','Hotspots','StoryAnchors','Effects']}
bgkey='backgrounds/打烊餐馆_空场景';n=sprite(p,'打烊餐馆_空场景',groups['Background'],[0,0,1600,1600],bgkey);binding(p,n,'restaurant-background','background',bgkey)
items=[]
for r in placements:
 n=sprite(p,r['name'],groups['Items'],r['box'],r['assetKey']);a=r['rotationDegrees'];p.data[n]['_euler']['z']=a;p.data[n]['_lrot'].update(z=math.sin(math.radians(a)/2),w=math.cos(math.radians(a)/2));binding(p,n,r['id'],'item',r['assetKey'])
 im=masters[r['assetKey']];mask=np.uint8(np.array(im.getchannel('A'))>90)
 if r['motherIndex']==88:
  pad=max(1,math.ceil(3/r['uniformPixelToScene']));mask=cv2.dilate(mask,np.ones((pad*2+1,pad*2+1),np.uint8));r['hitPaddingScenePixels']=3
 contours,_=cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
 polygons=[cv2.approxPolyDP(c,.65,True).reshape(-1,2) for c in contours if cv2.contourArea(c)>2]
 shape=[[round(float(v),6) for x,y in c for v in [x/im.width,y/im.height]] for c in polygons if len(c)>=3];assert shape,r['id']
 r['shape']=shape;items.append({k:v for k,v in dict(id=r['id'],assetKey=r['assetKey'],kind=r['kind'],name=r['displayName'],shape=shape).items()});assets[r['assetKey']]['instances'].append(r['id'])
dirs(pf.parent);p.save(pf)
stock=dict(collections.Counter(i['kind'] for i in items));quantities={k:([6,6,6,7] if v==25 else [6,6,6] if v==18 else [5,5,6] if v==16 else [5,5] if v==10 else [5,5,5]) for k,v in stock.items()}
assert all(sum(quantities[k])==v for k,v in stock.items()),stock
orders=[dict(id=f'restaurant-{k}-{wave+1}',kind=k,required=quantities[k][wave]) for wave in range(4) for k in ['dish','cookware','package','cleaning','condiment','document'] if wave<len(quantities[k])]
cfg=read(R/'configs/levels/chapters/chapter-02.json');cfg.update(items=items,orders=orders,storyManagedBy='restaurant-scene-v1',storyStatus='scene-integration-dialogue-pending-script')
# The previous office story remains in the snapshot. The campaign outline already
# specifies a restaurant; avoid showing office/cat dialogue against this new scene.
cfg['story']=dict(id=2,title='打烊以后的面馆',room='打烊的社区面馆',atmosphere='深夜打烊，门外蓝光',furniture=[],client='面馆老板',remark='餐具、厨具、外卖包装分开搬；同类分批交付。',chain=None,phaseComplete=False,kindNames=names,essentialId=None,essentialName=None,intro=[dict(speaker='牛头',text='第二张搬家单，打烊的面馆。照着两张工单分批搬，餐具和厨具要分开放。',portrait='bull-head:recite'),dict(speaker='马面',text='拖动画面看看四周。暂时用不上的会进暂存栏，别一口气全端走。',portrait='horse-face:scratch_head')],awakening=[],ending=[dict(speaker='牛头',text='清点完毕，搬运单已签收。收工，准备下一张委托。',portrait='bull-head:stamp')],specials=[],relicId=None,provisionalInventory=False)
write(R/'configs/levels/chapters/chapter-02.json',cfg)
registry=read(R/'configs/levels/registry.json');entry=next(e for e in registry['levels'] if e['id']=='chapter-02');entry.update(title=cfg['story']['title'],relicId=None,scene={'bundle':'level-restaurant','path':'prefabs/chapters/Level002'},config={'bundle':'level-restaurant','path':'configs/chapter-02'},designSize=[1600,1600],scenePresentation='native-pan');write(R/'configs/levels/registry.json',registry)
policy=dict(version=1,sceneSize=[1600,1600],sourceSize=[1254,1254],sourceCoordinateFactor=factor,rootScale=[1,1,1],orderBatchSize={'min':3,'max':7},orderQuantities=quantities,categories=[{'kind':k,'name':names[k]} for k in stock],aliases=aliases,mergedInstances=retired,sourcePSD=production_psd.relative_to(R).as_posix(),originalPSD=source.relative_to(R).as_posix(),layoutAuthority='scene-prefab')
write(R/'configs/levels/restaurant-collection.json',policy)
dirs(B/'configs');write(B/'configs/scene-items.json',dict(version=1,id='restaurant-level-002',items=items,stock=stock));meta(B/'configs/scene-items.json','json','1.0.0')
write(R/'configs/art/restaurant-sprite-revision.json',dict(version='20261218-restaurant-1600-v1',sourcePSD=production_psd.relative_to(R).as_posix(),sourceMode='approved-psd-with-completed-masters',redrawnMasters=len(redraws),originalPixelsPastedIntoRedraws=0))
report=dict(sourcePSD=production_psd.relative_to(R).as_posix(),sourceSHA256=hashlib.sha256(production_psd.read_bytes()).hexdigest(),originalPSD=source.relative_to(R).as_posix(),bundle='level-restaurant',scenePrefab=pf.relative_to(R).as_posix(),designSize=[1600,1600],sceneScale=[1,1,1],collectibleInstances=len(items),sharedStyles=len(assets),redrawnMasters=len(redraws),redrawnInstances=sum(r['redrawn'] for r in placements),stock=stock,assets=list(assets.values()),layers=placements,orders=orders,textureBytes=sum(p.stat().st_size for p in B.rglob('*.png')))
write(R/'docs/generated/restaurant-import.json',report)
ledger=read(campaign/'assets.json');entries={e['id']:e for e in ledger['entries']}
for key,a in assets.items():
 ident='restaurant-'+uid(key)[:12];entries[ident]=dict(id=ident,kind='restaurant-texture',name=key,path=(B/(a['path']+'.png')).relative_to(R).as_posix(),status='imported',required=True,reuseOf=None,reviewStatus='assembled',spriteFrame=a['spriteFrame'],sourcePsd=report['sourcePSD'])
entries['level-002-scene-prefab'].update(path=pf.relative_to(R).as_posix(),status='imported',reviewStatus='assembled')
write(campaign/'assets.json',dict(version=1,entries=list(entries.values())))
scene=read(cp/'scene.json');scene.update(designSize=[1600,1600],designSizeStatus='confirmed',sourcePsd=report['sourcePSD'],backgroundAssetId='restaurant-'+uid(bgkey)[:12],variantAssetIds=[],layoutAuthority='scene-prefab');write(cp/'scene.json',scene)
props=read(cp/'props.json');props.update(categories=[dict(id='restaurant-category-'+k,kind=k,name=names[k],assetIds=['restaurant-'+uid(key)[:12] for key in assets if key.startswith('props/'+k+'/')],variants=[],instanceCount=stock[k],orderQuantity=stock[k],matchingPolicy='primary-kind',layoutStatus='assembled',notes='同款共用PNG；按实际库存分批错开交付。') for k in stock],instances=[dict(id=r['id'],assetKey=r['assetKey'],assetId='restaurant-'+uid(r['assetKey'])[:12],categoryKind=r['kind'],role='item',shape=r['shape']) for r in placements]);write(cp/'props.json',props)
level=read(cp/'level.json');level.update(status='scene-assembled',runtimeEnabled=False,runtimePreviewEnabled=True,runtimeBinding={'registryId':'chapter-02','bundle':'level-restaurant','scene':'prefabs/chapters/Level002','scenePresentation':'native-pan'},orderWaves=[dict(id='staggered-schedule',orders=orders)],trayCapacity=7);level['completion'].update(type='all-orders',requiredCategories=[c['id'] for c in props['categories']],collectibleCount=len(items));level['production'].update(scene='assembled',props='configured');write(cp/'level.json',level)
(O/'入库说明.md').write_text('第二关：打烊以后的面馆\n\n1600×1600；根节点与道具节点均为1倍缩放，原1254坐标统一换算一次。\nPSD保留原稿，新增1600入库版；运行PNG从隐藏共享母版导出。家具为背景，不参与收集。\n99个收集实例，6类；52份母版补绘，7处共享复用，2组同物件碎片合并。\n剧情暂接搬运说明，100关大纲的面馆正式剧本/遗物/视频仍待制作，不播放旧办公室剧情。\n编辑摆放：assets/bundles/LevelPart/level-restaurant/prefabs/chapters/Level002.prefab\n功能UI：assets/bundles/ui-gameplay/prefabs/gameplay/GameplayPage.prefab\n配置：configs/levels/chapters/chapter-02.json\n补绘由内置image_gen完成，提示词/来源见补绘来源.json。\n',encoding='utf-8')
print('Level002 installed:',len(items),'collectibles;',len(assets),'shared textures;',len(redraws),'redrawn masters; stock',stock,flush=True)
