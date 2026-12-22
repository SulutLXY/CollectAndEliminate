"""Build completed shared masters, PSD and the new Level001 (install is explicit)."""
from pathlib import Path
import sys,json,math,copy,shutil,collections
import numpy as np,cv2
ROOT=Path(__file__).resolve().parents[1]
if '--install' in sys.argv and (ROOT/'configs/levels/warehouse-collection.json').exists() and json.loads((ROOT/'configs/levels/warehouse-collection.json').read_text(encoding='utf-8')).get('referenceLock'):
 raise SystemExit('This redesign builder is retired. Use rebuild-faithful-warehouse.py; preserve original poses and pixels.')
exec(compile((ROOT/'tools/import-ui-psd.py').read_text(encoding='utf-8').split('\nPAGES=')[0],str(ROOT/'tools/import-ui-psd.py'),'exec'))
from psd_tools.api.layers import Group,PixelLayer
SRC=ROOT/'outputs/新仓库_双图对照切图_20261217';OUT=ROOT/'outputs/新仓库_补全重建_20261218';B=ROOT/'assets/bundles/LevelPart/level-warehouse'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
data=read(SRC/'切图坐标与分类.json');raw={i+1:r for i,r in enumerate(data['layers'])};masters={};provenance={}
def clean(im):
 a=np.array(im.convert('RGBA'));n,labels,stats,_=cv2.connectedComponentsWithStats(np.uint8(a[:,:,3]>150))
 assert n>1;component=1+np.argmax(stats[1:,cv2.CC_STAT_AREA]);keep=cv2.dilate(np.uint8(labels==component),np.ones((3,3),np.uint8));a[keep==0]=0
 im=Image.fromarray(a);im=im.crop(im.getchannel('A').getbbox());im.thumbnail((384,384),Image.Resampling.LANCZOS);return im
def atlas(file,cols,rows,names):
 im=Image.open(OUT/'生成原图'/file).convert('RGBA')
 for i,name in enumerate(names):
  x,y=i%cols,i//cols;tile=im.crop((round(x*im.width/cols),round(y*im.height/rows),round((x+1)*im.width/cols),round((y+1)*im.height/rows)))
  masters['props/'+name]=clean(tile);provenance['props/'+name]={'type':'imagegen-completed','file':'生成原图/'+file,'cell':i}
atlas('cartons.png',3,2,['新封口纸箱','新扁长包裹','新竖纸箱','新空开口纸箱','新邮政花箱','新黄色封口箱'])
atlas('badges.png',3,2,['新绿绳工牌','新蓝绳灰工牌','新橙色挂扣工牌','新蓝色挂扣工牌','新紫绳工牌','新伸缩灰工牌'])
atlas('keys.png',2,2,['新棕套钥匙','新挂扣钥匙','新银色钥匙串','新橙带钥匙'])
atlas('misc.png',4,2,['新灰色包装盒','新气泡膜卷','新绿色绳圈','新蓝色胶带切割器','新红色胶带切割器','新绿色胶带切割器','新笔筒含笔','新米色胶带'])
def original(index,name):
 masters['props/'+name]=Image.open(SRC/raw[index]['path']).convert('RGBA');provenance['props/'+name]={'type':'complete-visible-source','file':raw[index]['path'],'sourceIndex':index}
for i,name in [(32,'新黄色记号笔'),(33,'新白色记号笔'),(34,'新粉色记号笔'),(35,'新红色记号笔'),(36,'新紫色记号笔'),(38,'新青色记号笔'),(39,'新绿色记号笔'),(49,'新深蓝手套'),(50,'新灰色防割手套'),(52,'新浅蓝手套'),(53,'新白色手套'),(55,'新黑红手套'),(56,'新黄色手套'),(57,'新蓝色手套'),(58,'新荧光手套'),(78,'新警示胶带'),(79,'新银色胶带')]:original(i,name)
atlas('markers.png',4,2,['新黄色记号笔','新白色记号笔','新粉色记号笔','新红色记号笔','新紫色记号笔','新青色记号笔','新绿色记号笔','新备用记号笔'])
masters.pop('props/新备用记号笔');provenance.pop('props/新备用记号笔')
atlas('gloves.png',4,2,['新深蓝手套','新灰色防割手套','新浅蓝手套','新白色手套','新黑红手套','新黄色手套','新蓝色手套','新荧光手套'])
atlas('tapes.png',3,1,['新米色胶带','新警示胶带','新银色胶带'])
background=Image.open(SRC/'参考图2_空置.png').convert('RGBA');masters['backgrounds/空房背景']=background;provenance['backgrounds/空房背景']={'type':'fixed-background','file':'参考图2_空置.png'}
mapping={}
def assign(ids,name):
 for i in ids:mapping[i]='props/'+name
assign([1,2,7,8,11,13,14,18,19,24,25,26,27,29,30],'新封口纸箱');assign([6],'新竖纸箱');assign([9,10,15,16,20,21,23],'新扁长包裹');assign([12,28],'新空开口纸箱');assign([22],'新邮政花箱');assign([3,17,31],'新黄色封口箱')
assign([4],'新灰色包装盒');assign([5,74,75,76,77,80],'新米色胶带');assign([78],'新警示胶带');assign([79],'新银色胶带')
for ids,name in [([32,37,45],'新黄色记号笔'),([33,44,46,48],'新白色记号笔'),([34,43],'新粉色记号笔'),([35,42],'新红色记号笔'),([36,41,47],'新紫色记号笔'),([38],'新青色记号笔'),([39,40],'新绿色记号笔'),([49],'新深蓝手套'),([50,51,54],'新灰色防割手套'),([52],'新浅蓝手套'),([53],'新白色手套'),([55],'新黑红手套'),([56,59],'新黄色手套'),([57],'新蓝色手套'),([58],'新荧光手套'),([60],'新绿绳工牌'),([61,65],'新蓝绳灰工牌'),([62],'新橙色挂扣工牌'),([63],'新蓝色挂扣工牌'),([64],'新紫绳工牌'),([66],'新伸缩灰工牌'),([67,70],'新棕套钥匙'),([68],'新挂扣钥匙'),([69,71],'新银色钥匙串'),([72,73],'新橙带钥匙'),([81],'新气泡膜卷'),([82],'新绿色绳圈'),([83],'新蓝色胶带切割器'),([84],'新红色胶带切割器'),([85],'新绿色胶带切割器'),([86],'新笔筒含笔')]:assign(ids,name)
assert set(mapping)==set(raw)
kind_map={'纸箱':'carton','杂物':'misc','记号笔':'marker','手套':'glove','工牌':'badge','钥匙':'key','胶带':'tape'}
master_kinds={mapping[i]:kind_map[r['category']] for i,r in raw.items()}
for key,im in masters.items():
 dest=OUT/'完整母版PNG'/(key+'.png');dest.parent.mkdir(parents=True,exist_ok=True);im.save(dest,optimize=True)
def pen_angle(im):
 ys,xs=np.where(np.array(im.getchannel('A'))>100);coords=np.stack([xs,ys]);values,vectors=np.linalg.eigh(np.cov(coords));v=vectors[:,np.argmax(values)];angle=math.degrees(math.atan2(v[1],v[0]));return (angle+90)%180-90
# Match the empty-reference worktop without scaling the scene or stretching props.
homography=cv2.getPerspectiveTransform(np.float32([[216,790],[631,647],[1022,815],[611,1042]]),np.float32([[300,826],[631,648],[959,820],[629,1035]]))
def on_worktop(i):return i in [18,19,20,21,22,23,42,43,44,45,46,54,55,56,57,65,66,70,71,72,77,78,79,83,84]
instances=[]
for i,r in raw.items():
 key=mapping[i];im=masters[key];cx=r['x']+r['width']/2;cy=r['y']+r['height']/2
 if on_worktop(i):cx,cy=cv2.perspectiveTransform(np.float32([[[cx,cy]]]),homography)[0,0].tolist()
 angle=0
 if r['category']=='记号笔':
  original_im=Image.open(SRC/r['path']).convert('RGBA');angle=pen_angle(im)-pen_angle(original_im);factor=math.hypot(r['width'],r['height'])/math.hypot(im.width,im.height)
 else:factor=min(r['width']/im.width,r['height']/im.height)
 w,h=im.width*factor,im.height*factor
 instances.append({'id':r['id'],'name':r['name'],'assetKey':key,'kind':kind_map[r['category']],'center':[cx,cy],'size':[w,h],'angle':angle,'sourceIndex':i})
tiers={'carton':0,'misc':1,'glove':2,'badge':3,'key':4,'tape':5,'marker':6};instances.sort(key=lambda r:(tiers[r['kind']],r['sourceIndex']))
psd=PSDImage.new('RGB',(1254,1254),color=(10,18,25));mastergroup=Group.new(psd,'80_完整共享母版_隐藏');mastergroup.visible=False
master_names={}
for key,im in masters.items():master_names[key]='母版::'+key;PixelLayer.frompil(im,mastergroup,name=master_names[key])
scene=Group.new(psd,'90_补全后玩法场景_默认显示');PixelLayer.frompil(background,scene,name='空房背景_补绘');groups={}
for r in instances:
 kind=r['kind'];group=groups.setdefault(kind,Group.new(scene,kind)) if kind not in groups else groups[kind]
 im=masters[r['assetKey']].resize(tuple(max(1,round(v)) for v in r['size']),Image.Resampling.LANCZOS).rotate(r['angle'],Image.Resampling.BICUBIC,expand=True);cx,cy=r['center'];PixelLayer.frompil(im,group,name=r['name'],left=round(cx-im.width/2),top=round(cy-im.height/2))
for layer in psd.descendants():layer.name=layer.name
psdpath=OUT/'新仓库_Level001_完整母版与场景.psd';psd.save(psdpath);PSDImage.open(psdpath).composite(ignore_preview=True).convert('RGB').save(OUT/'补全重建场景预览.png')
write(OUT/'完整母版与实例.json',{'canvas':[1254,1254],'masters':[{ 'assetKey':key,'kind':master_kinds.get(key),'source':provenance[key],'size':list(im.size)} for key,im in masters.items()],'instances':instances})
if '--install' not in sys.argv:print('Built PSD and complete masters; add --install to replace Level001.');sys.exit(0)
# Concrete reviewable artwork has been built; install with backup of the prior bundle.
backup=OUT/'替换前备份';backup.mkdir(exist_ok=True)
if not (backup/'level-warehouse').exists():shutil.copytree(B,backup/'level-warehouse')
for rel in ['configs/art/warehouse-sprite-revision.json','configs/art/warehouse-shared-assets.json','configs/levels/warehouse-collection.json','configs/levels/chapters/chapter-01.json','docs/generated/warehouse-import.json','configs/campaigns/human-unclaimed-v2/assets.json']:
 dest=backup/rel
 if not dest.exists():dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(ROOT/rel,dest)
p=Prefab('Level001');p.data[p.data[p.root]['_components'][0]['__id__']]['_contentSize'].update(width=1254,height=1254)
roots={name:p.node(name,p.root,0,0,1254,1254) for name in ['Background','Items','Hotspots','StoryAnchors','Effects']}
script=ROOT/'assets/scripts/levels/ChapterBinding.ts';u=meta(script,'typescript','4.0.24');h=u.replace('-','');alphabet='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/';cls=h[:5]+''.join(alphabet[int(h[i:i+3],16)>>6]+alphabet[int(h[i:i+3],16)&63] for i in range(5,32,3))
assets=[]
for key,im in masters.items():
 kind=master_kinds.get(key);png=B/'textures/shared'/('props/'+kind+'/'+key.split('/')[-1]+'.png' if kind else key+'.png');dirs(png.parent);im.save(png,optimize=True);frame=image_meta(png,im.size)
 assets.append({'assetKey':key,'path':png.relative_to(B).with_suffix('').as_posix(),'spriteFrame':frame,'textureSize':list(im.size),'nativePsdLayer':master_names[key],'instances':[]})
asset_map={a['assetKey']:a for a in assets}
def sprite(r,parent):
 cx,cy=r['center'];w,h=r['size'];p.sprite(r['name'],parent,[cx-w/2+375-627,cy-h/2+834-627,w,h],asset_map[r['assetKey']]['spriteFrame']);n=p.data[parent]['_children'][-1]['__id__'];p.component(n,{'__type__':cls,'id':r['id'],'assetKey':r['assetKey'],'role':r['role']});rad=math.radians(r.get('angle',0))/2;p.data[n]['_lrot'].update(z=math.sin(rad),w=math.cos(rad));p.data[n]['_euler']['z']=r.get('angle',0)
sprite({'id':'new-warehouse-background','name':'空房背景_补绘','assetKey':'backgrounds/空房背景','center':[627,627],'size':[1254,1254],'role':'background'},roots['Background'])
for r in instances:sprite({**r,'role':'item'},roots['Items'])
p.data[p.root]['__editorExtras__']['warehouseSpriteRevision']='20261218-complete-v3';p.save(B/'prefabs/chapters/Level001.prefab')
write(ROOT/'configs/art/warehouse-sprite-revision.json',{'version':'20261218-complete-v3','sourcePSD':psdpath.relative_to(ROOT).as_posix(),'masters':master_names,'instances':{},'uniformScaleOnly':True})
write(ROOT/'configs/art/warehouse-shared-assets.json',{'version':1,'assets':assets})
write(ROOT/'docs/generated/warehouse-import.json',{'sourcePSD':psdpath.relative_to(ROOT).as_posix(),'assets':assets,'scenePrefab':'assets/bundles/LevelPart/level-warehouse/prefabs/chapters/Level001.prefab'})
policy=read(ROOT/'configs/levels/warehouse-collection.json')
for c in policy['categories']:c['styles']=[key.split('/')[-1] for key,kind in master_kinds.items() if kind==c['kind']]
policy['orderQuantities']={'badge':[3,4],'glove':[5,6],'tape':[4,4],'carton':[6,6,6,6,5],'misc':[3,4],'key':[3,4],'marker':[6,6,5]};policy['orderSequence']=['badge','glove','carton','marker','tape','misc','carton','key','badge','marker','carton','glove','tape','carton','misc','marker','carton','key'];policy['outputFolder']=OUT.relative_to(ROOT).as_posix();policy['baselinePrefab']=(OUT/'Level001_重建布局基准.json').relative_to(ROOT).as_posix();write(ROOT/'configs/levels/warehouse-collection.json',policy);write(OUT/'Level001_重建布局基准.json',p.data)
ledgerpath=ROOT/'configs/campaigns/human-unclaimed-v2/assets.json';ledger=read(ledgerpath);ledger['entries']=[a for a in ledger['entries'] if a['kind']!='warehouse-texture']
aliases={'工牌':'新蓝绳灰工牌','手套':'新深蓝手套','纸箱':'新封口纸箱','胶带':'新米色胶带','记号笔':'新白色记号笔','宿舍钥匙':'新挂扣钥匙'}
for a in ledger['entries']:
 target=aliases.get(a.get('name')) if a.get('reuseOf','') and str(a.get('reuseOf','')).startswith('warehouse-') else None
 if a['id']=='story-carton':target='新封口纸箱'
 if a['id']=='scene-0af86ca9a56b':target='空房背景'
 if target:
  key=('backgrounds/' if target=='空房背景' else 'props/')+target;entry=asset_map[key];a.update(path=(B/(entry['path']+'.png')).relative_to(ROOT).as_posix(),reuseOf='warehouse-'+uid(key)[:12],sourcePsd=psdpath.relative_to(ROOT).as_posix())
write(ledgerpath,ledger)
active_paths={str((B/(a['path']+'.png')).resolve()) for a in assets}
external='\n'.join(q.read_text(encoding='utf-8',errors='replace') for q in (ROOT/'assets').rglob('*') if q.is_file() and q.suffix in ['.json','.prefab','.scene'] and not q.is_relative_to(B))
for png in (B/'textures').rglob('*.png'):
 if str(png.resolve()) in active_paths:continue
 mp=Path(str(png)+'.meta');ident=read(mp)['uuid']
 assert ident not in external,('obsolete texture still externally referenced',png)
 assert png.resolve().is_relative_to(B.resolve());png.unlink();mp.unlink()
print('Installed new warehouse:',len(instances),'instances,',len(assets),'shared textures')
