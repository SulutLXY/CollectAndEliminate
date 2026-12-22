"""Install 42 entirely redrawn props from four atlases into the authored scene."""
from pathlib import Path
import json,copy,math
R=Path(__file__).resolve().parents[1]
exec(compile((R/'tools/import-ui-psd.py').read_text(encoding='utf-8').split('\nPAGES=')[0],str(R/'tools/import-ui-psd.py'),'exec'))
from psd_tools.api.layers import Group,PixelLayer
O=R/'outputs/新仓库_四类整套重绘_20261218';BACK=O/'重绘前快照';B=R/'assets/bundles/LevelPart/level-warehouse'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
report=read(BACK/'warehouse-import.json');revision=read(BACK/'revision.json');manifest=read(O/'整套重绘切图清单.json');redraws={p['id']:p for p in manifest['items']};assert manifest['mode']=='full-redraw-atlas' and len(redraws)==42
data=read(BACK/'level-warehouse/prefabs/chapters/Level001.prefab');nodes={n['_name']:n for n in data if n.get('__type__')=='cc.Node'};assets={a['assetKey']:copy.deepcopy(a) for a in report['assets']};images={};moved={};frames={};changes=[]
external='\n'.join(p.read_text(encoding='utf-8',errors='replace') for p in (R/'assets').rglob('*') if p.is_file() and p.suffix in ['.prefab','.scene','.json','.ts'] and not p.is_relative_to(B))
for row in report['layers']:
 a=assets[row['assetKey']];redraw=redraws.get(row['id']);im=Image.open(R/redraw['png'] if redraw else BACK/'level-warehouse'/(a['path']+'.png')).convert('RGBA');images[row['assetKey']]=im
 if not redraw:continue
 old_path=a['path'];old_frame=a['spriteFrame'];assert old_frame.split('@')[0] not in external,('external reference to retired frame',row['name'])
 png=B/'textures/shared/props'/row['kind']/Path(redraw['png']).name;dirs(png.parent);im.save(png);frame=image_meta(png,im.size);a.update(path=png.relative_to(B).with_suffix('').as_posix(),spriteFrame=frame,textureSize=list(im.size))
 frames[old_frame]=frame;moved[(B/(old_path+'.png')).relative_to(R).as_posix()]=png.relative_to(R).as_posix()
 n=nodes[row['name']];x,y,w,h=redraw['box'];n['_lpos'].update(x=x+w/2-627,y=627-y-h/2);angle=redraw['angle'];n['_euler']['z']=angle;n['_lrot'].update(x=0,y=0,z=math.sin(math.radians(angle)/2),w=math.cos(math.radians(angle)/2))
 components=[data[c['__id__']] for c in n['_components']];next(c for c in components if c['__type__']=='cc.UITransform')['_contentSize'].update(width=w,height=h);next(c for c in components if c['__type__']=='cc.Sprite')['_sizeMode']=0
 changes.append(dict(id=row['id'],name=row['name'],kind=row['kind'],oldSpriteFrame=old_frame,newSpriteFrame=frame,oldPath=old_path,newPath=a['path'],pixelSize=list(im.size),sceneSize=[w,h],angle=angle,uniformPixelToScene=redraw['uniformPixelToScene'],originalPixelsPasted=0));row.update(box=redraw['box'],rotationDegrees=angle)
for c in data:
 if c.get('__type__')=='cc.Sprite' and c.get('_spriteFrame',{}).get('__uuid__') in frames:c['_spriteFrame']['__uuid__']=frames[c['_spriteFrame']['__uuid__']]
version=manifest['version'];data[data[0]['data']['__id__']]['__editorExtras__']['warehouseSpriteRevision']=version
psd=PSDImage.new('RGB',(1254,1254),color=(10,18,25));masters=Group.new(psd,'80_整套重绘共享母版_隐藏');masters.visible=False;scene=Group.new(psd,'90_Level001_四类整套重绘场景')
for key,im in images.items():
 PixelLayer.frompil(im,masters,name=revision['masters'][key]);dest=O/'母版PNG'/(assets[key]['path'].removeprefix('textures/shared/')+'.png');dest.parent.mkdir(parents=True,exist_ok=True);im.save(dest)
for row in report['layers']:
 im=images[row['assetKey']];x,y,w,h=row['box'];raster=im.resize((max(1,round(w)),max(1,round(h))),Image.Resampling.LANCZOS)
 if row['rotationDegrees']:raster=raster.rotate(row['rotationDegrees'],Image.Resampling.BICUBIC,expand=True)
 PixelLayer.frompil(raster,scene,name=row['name'],left=round(x+(w-raster.width)/2),top=round(y+(h-raster.height)/2))
for layer in psd.descendants():layer.name=layer.name
psdpath=O/'Level001_四类整套重绘.psd';psd.save(psdpath);PSDImage.open(psdpath).composite(ignore_preview=True).convert('RGB').save(O/'Level001_整套重绘拼回.png')
revision.pop('assetRepairManifest',None);revision.update(version=version,sourceMode='full-redraw-atlas',sourcePSD=psdpath.relative_to(R).as_posix(),redrawManifest=(O/'整套重绘切图清单.json').relative_to(R).as_posix(),sourcePixelLock=False,sourceVisiblePixelLock=False)
write(R/'configs/art/warehouse-sprite-revision.json',revision);write(B/'prefabs/chapters/Level001.prefab',data)
catalog=read(BACK/'catalog.json');catalog['assets']=[assets[a['assetKey']] for a in catalog['assets']];write(R/'configs/art/warehouse-shared-assets.json',catalog)
report.update(sourcePSD=revision['sourcePSD'],spriteRevision=version,assets=list(assets.values()));write(R/'docs/generated/warehouse-import.json',report)
policy=read(BACK/'policy.json');policy.update(outputFolder=O.relative_to(R).as_posix(),baselinePrefab=(O/'Level001_整套重绘布局基准.json').relative_to(R).as_posix(),artWorkflow='full-redraw-atlas');write(R/'configs/levels/warehouse-collection.json',policy);write(O/'Level001_整套重绘布局基准.json',data)
ledger=read(BACK/'ledger.json')
for e in ledger['entries']:
 if e['path'] in moved:e['path']=moved[e['path']];e['sourcePsd']=revision['sourcePSD']
 if e.get('spriteFrame') in frames:e['spriteFrame']=frames[e['spriteFrame']]
write(R/'configs/campaigns/human-unclaimed-v2/assets.json',ledger)
assert len(changes)==42
for old,new in moved.items():
 p=(R/old).resolve();assert p.is_relative_to((B/'textures/shared/props').resolve());p.unlink(missing_ok=True);Path(str(p)+'.meta').unlink(missing_ok=True)
write(O/'Level001_整套重绘替换账.json',dict(version=version,originalPixelsPasted=0,replacedSpriteFrames=changes,retiredRuntimeFiles=list(moved),freshFrames=len(set(frames.values())),collectibleCount=86))
print('Installed 42 fully repainted PNGs with fresh SpriteFrames; 4 categories, original scene centers, uniform proportions, original pen directions.')
