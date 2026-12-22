"""Install reviewed v7 silhouettes with fresh SpriteFrames and unchanged layout IDs."""
from pathlib import Path
import json,copy,sys,hashlib
R=Path(__file__).resolve().parents[1]
exec(compile((R/'tools/import-ui-psd.py').read_text(encoding='utf-8').split('\nPAGES=')[0],str(R/'tools/import-ui-psd.py'),'exec'))
from psd_tools.api.layers import Group,PixelLayer
O=R/'outputs/新仓库_预设净边修复_20261218';BACK=O/'替换前快照';B=R/'assets/bundles/LevelPart/level-warehouse'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
if read(R/'configs/art/warehouse-sprite-revision.json').get('sourceMode')=='full-redraw-atlas':
 raise SystemExit('Full redraw is authoritative. Use install-warehouse-full-redraw.py; original-pixel edge blending is retired.')
report=read(BACK/'warehouse-import.json');revision=read(BACK/'revision.json');manifest=read(O/'逐件修复清单.json');repairs={p['id']:p for p in manifest['items']};data=read(BACK/'level-warehouse/prefabs/chapters/Level001.prefab');nodes={n['_name']:n for n in data if n.get('__type__')=='cc.Node'}
images={};assets={a['assetKey']:copy.deepcopy(a) for a in report['assets']};moved={};frames={};changes=[]
external='\n'.join(p.read_text(encoding='utf-8',errors='replace') for p in (R/'assets').rglob('*') if p.is_file() and p.suffix in ['.prefab','.scene','.json','.ts'] and not p.is_relative_to(B))
for row in report['layers']:
 a=assets[row['assetKey']];repair=repairs.get(row['id']);im=Image.open(R/repair['png'] if repair else BACK/'level-warehouse'/(a['path']+'.png')).convert('RGBA');images[row['assetKey']]=im
 if not repair:continue
 old_path=a['path'];old_frame=a['spriteFrame'];assert old_frame.split('@')[0] not in external,('external old frame reference',row['name'])
 png=B/'textures/shared/props'/row['kind']/('净边_'+row['id'][-3:]+'_'+row['name']+'.png');dirs(png.parent);im.save(png);new_frame=image_meta(png,im.size)
 a.update(path=png.relative_to(B).with_suffix('').as_posix(),spriteFrame=new_frame,textureSize=list(im.size));moved[(B/(old_path+'.png')).relative_to(R).as_posix()]=png.relative_to(R).as_posix();frames[old_frame]=new_frame
 n=nodes[row['name']];x,y,w,h=repair['box'];oldbox=row['box'];n['_lpos'].update(x=x+w/2-627,y=627-y-h/2)
 ui=next(data[c['__id__']] for c in n['_components'] if data[c['__id__']]['__type__']=='cc.UITransform');ui['_contentSize'].update(width=w,height=h)
 changes.append(dict(id=row['id'],name=row['name'],oldBox=oldbox,newBox=repair['box'],oldSpriteFrame=old_frame,newSpriteFrame=new_frame,oldPath=old_path,newPath=a['path'],sourcePixelScale=1));row['box']=repair['box']
for obj in data:
 if obj.get('__type__')=='cc.Sprite' and obj.get('_spriteFrame',{}).get('__uuid__') in frames:obj['_spriteFrame']['__uuid__']=frames[obj['_spriteFrame']['__uuid__']]
version='20261218-clean-silhouette-v7';data[data[0]['data']['__id__']]['__editorExtras__']['warehouseSpriteRevision']=version
psd=PSDImage.new('RGB',(1254,1254),color=(10,18,25));master=Group.new(psd,'80_共享母版_隐藏');master.visible=False;scene=Group.new(psd,'90_Level001_轮廓净边')
for key,im in images.items():
 PixelLayer.frompil(im,master,name=revision['masters'][key]);dest=O/'母版PNG'/(assets[key]['path'].removeprefix('textures/shared/')+'.png');dest.parent.mkdir(parents=True,exist_ok=True);im.save(dest)
for row in report['layers']:
 im=images[row['assetKey']];x,y,w,h=row['box'];raster=im.resize((round(w),round(h)),Image.Resampling.LANCZOS)
 if row['rotationDegrees']:raster=raster.rotate(row['rotationDegrees'],Image.Resampling.BICUBIC,expand=True)
 PixelLayer.frompil(raster,scene,name=row['name'],left=round(x+(w-raster.width)/2),top=round(y+(h-raster.height)/2))
for l in psd.descendants():l.name=l.name
psdpath=O/'Level001_轮廓净边修订.psd';psd.save(psdpath);PSDImage.open(psdpath).composite(ignore_preview=True).convert('RGB').save(O/'Level001_净边场景.png')
revision.update(version=version,sourcePSD=psdpath.relative_to(R).as_posix(),assetRepairManifest=(O/'逐件修复清单.json').relative_to(R).as_posix(),sourceVisiblePixelLock=True,sourcePixelLock=False)
write(R/'configs/art/warehouse-sprite-revision.json',revision);write(B/'prefabs/chapters/Level001.prefab',data)
catalog=read(BACK/'configs/art/warehouse-shared-assets.json');catalog['assets']=[assets[a['assetKey']] for a in catalog['assets']];write(R/'configs/art/warehouse-shared-assets.json',catalog)
report.update(sourcePSD=revision['sourcePSD'],spriteRevision=version,assets=list(assets.values()));write(R/'docs/generated/warehouse-import.json',report)
policy=read(BACK/'configs/levels/warehouse-collection.json');policy.update(outputFolder=O.relative_to(R).as_posix(),baselinePrefab=(O/'Level001_布局基准.json').relative_to(R).as_posix());write(R/'configs/levels/warehouse-collection.json',policy);write(O/'Level001_布局基准.json',data)
ledger=read(BACK/'configs/campaigns/human-unclaimed-v2/assets.json')
for entry in ledger['entries']:
 if entry['path'] in moved:entry['path']=moved[entry['path']];entry['sourcePsd']=revision['sourcePSD']
write(R/'configs/campaigns/human-unclaimed-v2/assets.json',ledger)
# Old files are archived above. Remove only the 35 superseded runtime PNGs and
# their metas, within this bundle, after all bindings and aliases have migrated.
assert len(changes)==35
for old,new in moved.items():
 p=(R/old).resolve();assert p.is_relative_to((B/'textures/shared/props').resolve());p.unlink(missing_ok=True);Path(str(p)+'.meta').unlink(missing_ok=True)
write(O/'预设替换账.json',dict(version=version,replacedSpriteFrames=changes,retiredRuntimeFiles=list(moved),distinctNewFrames=len(set(frames.values())),collectibleCount=86,sceneSize=[1254,1254]))
print('Installed 35 fresh SpriteFrames in Level001; scene IDs, native world positions and category sharing preserved.')
