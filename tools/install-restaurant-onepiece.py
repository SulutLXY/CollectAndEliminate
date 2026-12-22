"""Import three unified chopstick holders for manual scene placement.

Do not merge collection IDs or adjust scene layering. The artist will place them.
"""
from pathlib import Path
import json,math,hashlib
import numpy as np,cv2
R=Path(__file__).resolve().parents[1]
exec(compile((R/'tools/import-ui-psd.py').read_text(encoding='utf-8').split('\nPAGES=')[0],str(R/'tools/import-ui-psd.py'),'exec'))
from psd_tools.api.layers import Group,PixelLayer
O=R/'outputs/Level002_完整性返修';B=R/'assets/bundles/LevelPart/level-restaurant'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
pf=B/'prefabs/chapters/Level002.prefab';data=read(pf);backup=read(O/'替换前快照/level-restaurant/prefabs/chapters/Level002.prefab');items=next(n for n in data if n.get('__type__')=='cc.Node' and n['_name']=='Items');prior=next(n for n in backup if n.get('__type__')=='cc.Node' and n['_name']=='Items');items['_children']=prior['_children'];write(pf,data)
report=read(R/'docs/generated/restaurant-import.json');assets={a['assetKey']:a for a in report['assets']};images={k:Image.open(B/(a['path']+'.png')).convert('RGBA') for k,a in assets.items()}
atlas=Image.open(O/'三组筷筒一体_完整补绘.png').convert('RGBA');newkeys=[]
for i,name in enumerate(['木筷圆筒_一体','纸套筷方筒_一体','纸套筷圆筒_一体']):
 cell=atlas.crop((round(i*atlas.width/3),0,round((i+1)*atlas.width/3),atlas.height));arr=np.array(cell);alpha=arr[:,:,3];n,labels,stats,_=cv2.connectedComponentsWithStats(np.uint8(alpha>90),8);main=1+np.argmax(stats[1:,cv2.CC_STAT_AREA]);mask=cv2.dilate(np.uint8(labels==main),np.ones((5,5),np.uint8));alpha[mask==0]=0;alpha[alpha<12]=0;arr[:,:,3]=alpha;arr[alpha==0]=0;im=Image.fromarray(arr);bb=im.getchannel('A').getbbox();assert bb and min(bb[0],bb[1],cell.width-bb[2],cell.height-bb[3])>3,(name,bb)
 im=im.crop(bb);im.thumbnail((506,506),Image.Resampling.LANCZOS);pad=Image.new('RGBA',(im.width+6,im.height+6));pad.alpha_composite(im,(3,3));im=pad
 key='props/cookware/onepiece/'+name;dest=B/'textures'/(key+'.png');dirs(dest.parent);im.save(dest,optimize=True);frame=image_meta(dest,im.size);m=read(Path(str(dest)+'.meta'));m['userData']['fixAlphaTransparencyArtifacts']=True;m['subMetas']['f9941']['userData']['packable']=False;write(Path(str(dest)+'.meta'),m)
 assets[key]=dict(assetKey=key,path=dest.relative_to(B).with_suffix('').as_posix(),spriteFrame=frame,textureSize=list(im.size),nativePsdLayer=key,instances=[],usage='ready-for-manual-placement');images[key]=im;newkeys.append(key);im.save(O/(name+'.png'))
rows={r['id']:r for r in report['layers']};ordered=[]
for c in items['_children']:
 node=data[c['__id__']];binding=next(data[k['__id__']] for k in node['_components'] if data[k['__id__']].get('role')=='item');ordered.append(rows[binding['id']])
psd=PSDImage.new('RGB',(1600,1600));mg=Group.new(psd,'80_完整母版_含三组一体筷筒_隐藏');mg.visible=False
for key,im in images.items():PixelLayer.frompil(im,mg,name=key)
scene=Group.new(psd,'90_场景_层级保留原排布_待用户调整');PixelLayer.frompil(images['backgrounds/打烊餐馆_空场景'],scene,name='000_空场景')
for row in ordered:
 im=images[row['assetKey']];x,y,w,h=row['box'];raster=im.resize((max(1,round(w)),max(1,round(h))),Image.Resampling.LANCZOS)
 if row['rotationDegrees']:raster=raster.rotate(row['rotationDegrees'],Image.Resampling.BICUBIC,expand=True)
 PixelLayer.frompil(raster,scene,name=row['name'],left=round(x+(w-raster.width)/2),top=round(y+(h-raster.height)/2))
for l in psd.descendants():l.name=l.name
psdpath=O/'Level002_完整对象与一体筷筒.psd';psd.save(psdpath)
one=PSDImage.new('RGB',(1600,600));group=Group.new(one,'三组完整筷筒_每组一个图层');board=Image.new('RGBA',(1600,600))
for i,key in enumerate(newkeys):
 im=images[key];x=round(i*1600/3+(1600/3-im.width)/2);y=(600-im.height)//2;PixelLayer.frompil(im,group,name=key.split('/')[-1],left=x,top=y);board.alpha_composite(im,(x,y))
for l in one.descendants():l.name=l.name
one.save(O/'三组筷筒一体_独立图层.psd');board.save(O/'三组筷筒一体_透明预览.png')
report.update(sourcePSD=psdpath.relative_to(R).as_posix(),sourceSHA256=hashlib.sha256(psdpath.read_bytes()).hexdigest(),assets=list(assets.values()),layers=ordered,sharedStyles=len(assets),redrawnMasters=95,manualPlacementAssets=newkeys,sceneLayersAdjusted=False,textureBytes=sum(p.stat().st_size for p in B.rglob('*.png')));write(R/'docs/generated/restaurant-import.json',report)
v=read(R/'configs/art/restaurant-sprite-revision.json');v.update(sourcePSD=report['sourcePSD'],redrawnMasters=95,version='restaurant-complete-v2-onepiece');write(R/'configs/art/restaurant-sprite-revision.json',v)
write(R/'configs/art/restaurant-onepiece-props.json',dict(sourcePSD=report['sourcePSD'],assets=[assets[k] for k in newkeys],placement='manual',collectionConfigChanged=False,layeringChanged=False))
v=read(R/'configs/levels/restaurant-collection.json');v['sourcePSD']=report['sourcePSD'];write(R/'configs/levels/restaurant-collection.json',v)
sceneconfig=R/'configs/campaigns/human-unclaimed-v2/levels/level-002/scene.json';v=read(sceneconfig);v['sourcePsd']=report['sourcePSD'];write(sceneconfig,v)
ledger=read(R/'configs/campaigns/human-unclaimed-v2/assets.json')
for a in ledger['entries']:
 if a.get('kind')=='restaurant-texture':a['sourcePsd']=report['sourcePSD']
for key in newkeys:
 a=assets[key];ledger['entries'].append(dict(id='restaurant-'+uid(key)[:12],kind='restaurant-texture',name=key,path=(B/(a['path']+'.png')).relative_to(R).as_posix(),status='imported',required=False,reuseOf=None,reviewStatus='ready-for-manual-placement',spriteFrame=a['spriteFrame'],sourcePsd=report['sourcePSD']))
write(R/'configs/campaigns/human-unclaimed-v2/assets.json',ledger)
(O/'本次返修说明.md').write_text('已补绘并替换40份旧残片，保留99个收集ID和18张工单。\n按用户要求，已撤回3组筷筒的层级调整。\n另绘制三组“筷子+筒”一体完整PNG并入库，放在textures/props/cookware/onepiece；它们暂不自动替换场景节点、不改收集数量，留给用户自行摆放。\nPSD包含这三组完整独立母版；另有三组筷筒一体_独立图层.psd便于直接取用。\n补绘采用内置image_gen，来源与提示词见补绘来源.json和一体筷筒补绘来源.json。\n',encoding='utf-8')
print('Three complete one-piece holders imported for manual placement. Original scene child order restored; collection configuration untouched.')
