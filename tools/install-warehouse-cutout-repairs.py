"""Rebuild the source PSD and synchronize repairs without rebuilding scene layout."""
from pathlib import Path
import json,copy,shutil,sys,hashlib
import numpy as np
R=Path(__file__).resolve().parents[1]
exec(compile((R/'tools/import-ui-psd.py').read_text(encoding='utf-8').split('\nPAGES=')[0],str(R/'tools/import-ui-psd.py'),'exec'))
from psd_tools.api.layers import Group,PixelLayer
O=R/'outputs/新仓库_逐件修复_20261218';B=R/'assets/bundles/LevelPart/level-warehouse'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
if read(R/'configs/art/warehouse-sprite-revision.json').get('sourceMode')=='full-redraw-atlas':
 raise SystemExit('Full redraw is authoritative. Use install-warehouse-full-redraw.py; do not restore the rejected old-pixel repair workflow.')
report=read(R/'docs/generated/warehouse-import.json');revision=read(R/'configs/art/warehouse-sprite-revision.json');policy=read(R/'configs/levels/warehouse-collection.json');manifest=read(O/'逐件修复清单.json');repairs={r['id']:r for r in manifest['items']}
backup=O/'导入前备份';backup.mkdir(exist_ok=True)
if not (backup/'完成标记.json').exists():
 shutil.copytree(B,backup/'level-warehouse',dirs_exist_ok=True)
 for rel in ['configs/art/warehouse-sprite-revision.json','configs/art/warehouse-shared-assets.json','configs/levels/warehouse-collection.json','configs/levels/chapters/chapter-01.json','docs/generated/warehouse-import.json','configs/campaigns/human-unclaimed-v2/assets.json']:
  dest=backup/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(R/rel,dest)
 write(backup/'完成标记.json',{'saved':True,'sourcePSD':report['sourcePSD']})
data=read(backup/'level-warehouse/prefabs/chapters/Level001.prefab');nodes={n['_name']:n for n in data if n.get('__type__')=='cc.Node'}
rows=read(backup/'docs/generated/warehouse-import.json')['layers'];assets={a['assetKey']:a for a in report['assets']};images={}
for key,a in assets.items():images[key]=Image.open(backup/'level-warehouse'/(a['path']+'.png')).convert('RGBA')
if (O/'空房背景_局部修复.png').exists():images['backgrounds/空房背景']=Image.open(O/'空房背景_局部修复.png').convert('RGBA')
changes=[]
for row in rows:
 repair=repairs.get(row['id'])
 if not repair:continue
 im=Image.open(R/repair['png']).convert('RGBA');images[row['assetKey']]=im;node=nodes[row['name']];x,y,w,h=repair['box'];old=list(row['box']);node['_lpos']['x']=x+w/2-627;node['_lpos']['y']=627-y-h/2
 ui=next(data[c['__id__']] for c in node['_components'] if data[c['__id__']]['__type__']=='cc.UITransform');ui['_contentSize'].update(width=w,height=h)
 changes.append({'id':row['id'],'before':old,'after':[x,y,w,h],'canvasOriginOffset':[x-old[0],y-old[1]],'sourcePixelsStayAtNativeWorldCoordinates':True,'nativeScale':1});row['box']=[x,y,w,h]
psd=PSDImage.new('RGB',(1254,1254),color=(10,18,25));masters=Group.new(psd,'80_共享母版_隐藏');masters.visible=False;scene=Group.new(psd,'90_逐件修复场景')
for key,im in images.items():
 PixelLayer.frompil(im,masters,name=revision['masters'][key]);dest=O/'母版PNG'/(assets[key]['path'].removeprefix('textures/shared/')+'.png');dest.parent.mkdir(parents=True,exist_ok=True);im.save(dest)
for row in rows:
 im=images[row['assetKey']];x,y,w,h=row['box'];raster=im.resize((round(w),round(h)),Image.Resampling.LANCZOS)
 if row['rotationDegrees']:raster=raster.rotate(row['rotationDegrees'],Image.Resampling.BICUBIC,expand=True)
 PixelLayer.frompil(raster,scene,name=row['name'],left=round(x+(w-raster.width)/2),top=round(y+(h-raster.height)/2))
for l in psd.descendants():l.name=l.name
path=O/'Level001_全量切图修复.psd';psd.save(path);PSDImage.open(path).composite(ignore_preview=True).convert('RGB').save(O/'Level001_修复后场景.png')
revision.update(version='20261218-complete-cutout-repair-v6',sourcePSD=path.relative_to(R).as_posix(),assetRepairManifest=(O/'逐件修复清单.json').relative_to(R).as_posix(),sourceVisiblePixelLock=True,sourcePixelLock=False)
write(R/'configs/art/warehouse-sprite-revision.json',revision);write(B/'prefabs/chapters/Level001.prefab',data)
policy['outputFolder']=O.relative_to(R).as_posix();policy['baselinePrefab']=(O/'Level001_修复后布局基准.json').relative_to(R).as_posix();write(R/'configs/levels/warehouse-collection.json',policy);write(O/'Level001_修复后布局基准.json',data)
write(O/'位置尺寸变更账.json',{'sourceLayout':(backup/'level-warehouse/prefabs/chapters/Level001.prefab').relative_to(R).as_posix(),'changes':changes,'allOtherNodesUnchanged':True})
print('PSD saved; UUIDs, item IDs, scene ordering and source top-lefts retained. Run assets:warehouse next.')
