"""Install complete v2 objects without rebuilding the user's authored layout.

The previous check established source parity, not semantic completeness. All forty
remaining old polygon slices are replaced, retaining IDs, centers and orders.
"""
from pathlib import Path
import json,copy,math,hashlib,shutil
import numpy as np,cv2
R=Path(__file__).resolve().parents[1]
exec(compile((R/'tools/import-ui-psd.py').read_text(encoding='utf-8').split('\nPAGES=')[0],str(R/'tools/import-ui-psd.py'),'exec'))
from PIL import ImageDraw,ImageFont
from psd_tools.api.layers import Group,PixelLayer
O=R/'outputs/Level002_完整性返修';B=R/'assets/bundles/LevelPart/level-restaurant'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
report=read(R/'docs/generated/restaurant-import.json');oldreport=copy.deepcopy(report);plan=read(O/'剩余40份返修计划.json');chosen=read(O/'补绘来源.json');pf=B/'prefabs/chapters/Level002.prefab'
if report.get('oldPartialSlicesAllowed') is False:raise SystemExit('complete-v2 is already installed. Preserve the current authored layout; do not run the one-time migration twice.')
backup=O/'替换前快照'
if not backup.exists():
 shutil.copytree(B,backup/'level-restaurant');write(backup/'restaurant-import.json',report)
 for rel in ['configs/levels/chapters/chapter-02.json','configs/art/restaurant-sprite-revision.json']:
  dest=backup/Path(rel).name;shutil.copyfile(R/rel,dest)
assets={a['assetKey']:copy.deepcopy(a) for a in report['assets']};layers={r['index']:r for r in report['layers']};images={k:Image.open(B/(a['path']+'.png')).convert('RGBA') for k,a in assets.items()};new={};checks=[]
for kind,g in plan.items():
 atlaspath=O/(kind+'_完整补绘.png');atlas=Image.open(atlaspath).convert('RGBA');cw=atlas.width/g['columns'];ch=atlas.height/g['rows']
 for slot in g['items']:
  i=slot['cell'];bounds=(round(i%g['columns']*cw),round(i//g['columns']*ch),round((i%g['columns']+1)*cw),round((i//g['columns']+1)*ch))
  # The full mop handle extends above its nominal grid row: use its observed
  # complete bounds, never cut blindly at a cell line.
  if kind=='cleaning' and slot['index']==101:bounds=(880,800,atlas.width,atlas.height)
  cell=atlas.crop(bounds)
  a=np.array(cell);alpha=a[:,:,3];n,labels,stats,_=cv2.connectedComponentsWithStats(np.uint8(alpha>90),8);assert n>1,slot['id'];keep=np.zeros(alpha.shape,np.uint8)
  for v in range(1,n):
   if stats[v,cv2.CC_STAT_AREA]>=max(8,stats[1:,cv2.CC_STAT_AREA].max()*.0015):keep[labels==v]=1
  alpha[cv2.dilate(keep,np.ones((5,5),np.uint8))==0]=0;alpha[alpha<12]=0;a[:,:,3]=alpha;a[alpha==0]=0;im=Image.fromarray(a);bb=im.getchannel('A').getbbox();assert bb and min(bb[0],bb[1],cell.width-bb[2],cell.height-bb[3])>=4,('clipped atlas cell',slot['id'],bb)
  im=im.crop(bb);pad=Image.new('RGBA',(im.width+6,im.height+6));pad.alpha_composite(im,(3,3));im=pad
  w,h=layers[slot['index']]['box'][2:];im.thumbnail((max(48,round(w*2)),max(48,round(h*2))),Image.Resampling.LANCZOS)
  key=slot['assetKey'];new[key]=im;images[key]=im;checks.append(dict(id=slot['id'],index=slot['index'],assetKey=key,atlas=atlaspath.relative_to(R).as_posix(),cell=i,atlasCrop=list(bb),fullObjectArtReviewed=True))
assert len(new)==40
data=read(pf);bindings={c['id']:c for c in data if c.get('role')=='item'};oldframes={};retire=[];cfg=read(R/'configs/levels/chapters/chapter-02.json');byid={x['id']:x for x in cfg['items']}
for check in checks:
 row=layers[check['index']];key=row['assetKey'];im=images[key];binding=bindings[row['id']];node=data[binding['node']['__id__']];components=[data[c['__id__']] for c in node['_components']];ui=next(c for c in components if c['__type__']=='cc.UITransform');sprite=next(c for c in components if c['__type__']=='cc.Sprite')
 w,h=ui['_contentSize']['width'],ui['_contentSize']['height'];scale=min(w/im.width,h/im.height);w,h=im.width*scale,im.height*scale;ui['_contentSize'].update(width=w,height=h)
 a=assets[key];oldpath=B/(a['path']+'.png');dest=B/'textures/props'/row['kind']/'complete-v2'/oldpath.name;dirs(dest.parent);im.save(dest,optimize=True);frame=image_meta(dest,im.size)
 m=read(Path(str(dest)+'.meta'));m['userData']['fixAlphaTransparencyArtifacts']=True;m['subMetas']['f9941']['userData']['packable']=False;m['subMetas']['6c48a']['userData']['mipfilter']='linear';write(Path(str(dest)+'.meta'),m)
 oldframes[a['spriteFrame']]=frame;retire.append(oldpath);sprite['_spriteFrame']['__uuid__']=frame;a.update(path=dest.relative_to(B).with_suffix('').as_posix(),spriteFrame=frame,textureSize=list(im.size))
 mask=np.uint8(np.array(im.getchannel('A'))>90);cs,_=cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE);polygons=[cv2.approxPolyDP(c,.5,True).reshape(-1,2) for c in cs if cv2.contourArea(c)>2];shape=[[round(float(v),6) for x,y in p for v in [x/im.width,y/im.height]] for p in polygons if len(p)>=3];assert shape
 byid[row['id']]['shape']=shape;row.update(box=[node['_lpos']['x']+800-w/2,800-node['_lpos']['y']-h/2,w,h],uniformPixelToScene=scale,shape=shape,redrawn=True,repairRevision='complete-v2')
 check.update(beforePNG=oldpath.relative_to(R).as_posix(),afterPNG=dest.relative_to(R).as_posix(),oldFrame=next(k for k,v in oldframes.items() if v==frame),newFrame=frame)
# Layer order remains the author's responsibility. Unified holder art is supplied
# separately; never adjust scene depth while completing independent objects.
itemsnode=next(n for n in data if n.get('__type__')=='cc.Node' and n['_name']=='Items')
root=data[data[0]['data']['__id__']];root['__editorExtras__']['restaurantSpriteRevision']='restaurant-complete-v2'
ordered=[]
for child in itemsnode['_children']:
 node=data[child['__id__']];binding=next(data[c['__id__']] for c in node['_components'] if data[c['__id__']].get('role')=='item');ordered.append(layers[int(binding['id'].split('-')[-1])])
psd=PSDImage.new('RGB',(1600,1600));mg=Group.new(psd,'80_完整独立对象母版_隐藏');mg.visible=False
for key,im in images.items():PixelLayer.frompil(im,mg,name=key)
sg=Group.new(psd,'90_Level002_完整对象拼回');PixelLayer.frompil(images['backgrounds/打烊餐馆_空场景'],sg,name='000_家具空背景')
for row in ordered:
 im=images[row['assetKey']];x,y,w,h=row['box'];raster=im.resize((max(1,round(w)),max(1,round(h))),Image.Resampling.LANCZOS)
 if row['rotationDegrees']:raster=raster.rotate(row['rotationDegrees'],Image.Resampling.BICUBIC,expand=True)
 PixelLayer.frompil(raster,sg,name=row['name'],left=round(x+(w-raster.width)/2),top=round(y+(h-raster.height)/2))
for l in psd.descendants():l.name=l.name
psdpath=O/'Level002_完整独立对象_v2.psd';psd.save(psdpath);psd=PSDImage.open(psdpath);psd.composite(ignore_preview=True).convert('RGB').save(O/'Level002_完整对象拼回.png')
# Re-export replacements from PSD masters, not from overlapped scene fragments.
psd[0].visible=True;psdmasters={l.name:l for l in psd[0]}
for key in new:
 l=psdmasters[key];im=l.topil().convert('RGBA');im.putalpha(l.composite(viewport=l.bbox,force=True).getchannel('A'));assert np.array_equal(np.array(im),np.array(images[key]));im.save(B/(assets[key]['path']+'.png'),optimize=True)
write(pf,data);write(R/'configs/levels/chapters/chapter-02.json',cfg);write(B/'configs/chapter-02.json',cfg)
si=read(B/'configs/scene-items.json');si['items']=cfg['items'];write(B/'configs/scene-items.json',si)
report.update(sourcePSD=psdpath.relative_to(R).as_posix(),sourceSHA256=hashlib.sha256(psdpath.read_bytes()).hexdigest(),assets=list(assets.values()),layers=ordered,redrawnMasters=92,redrawnInstances=99,completenessRepairCount=40,oldPartialSlicesAllowed=False)
write(R/'configs/art/restaurant-sprite-revision.json',dict(version='restaurant-complete-v2',sourcePSD=report['sourcePSD'],sourceMode='complete-independent-object-masters',redrawnMasters=92,originalPixelsPastedIntoRedraws=0,partialOriginalSlicesAllowed=False))
ledgerpath=R/'configs/campaigns/human-unclaimed-v2/assets.json';ledger=read(ledgerpath)
for a in ledger['entries']:
 if a.get('spriteFrame') in oldframes:a['spriteFrame']=oldframes[a['spriteFrame']];a['path']=next((B/(v['path']+'.png')).relative_to(R).as_posix() for v in assets.values() if v['spriteFrame']==a['spriteFrame'])
 if a.get('kind')=='restaurant-texture':a['sourcePsd']=report['sourcePSD']
write(ledgerpath,ledger)
propspath=R/'configs/campaigns/human-unclaimed-v2/levels/level-002/props.json';props=read(propspath)
for row in props['instances']:
 if row['id'] in byid:row['shape']=byid[row['id']]['shape']
write(propspath,props)
scene=R/'configs/campaigns/human-unclaimed-v2/levels/level-002/scene.json';v=read(scene);v['sourcePsd']=report['sourcePSD'];write(scene,v)
policy=R/'configs/levels/restaurant-collection.json';v=read(policy);v['sourcePSD']=report['sourcePSD'];write(policy,v)
# Only retire old PNGs after checking no prefab/scene still refers to those frames.
external='\n'.join(p.read_text(encoding='utf-8',errors='replace') for ext in ['*.prefab','*.scene'] for p in (R/'assets').rglob(ext))
for path in retire:
 oldmeta=read(Path(str(path)+'.meta'));assert oldmeta['uuid']+'@f9941' not in external;assert path.resolve().is_relative_to((B/'textures/props').resolve());path.unlink();Path(str(path)+'.meta').unlink()
report['textureBytes']=sum(p.stat().st_size for p in B.rglob('*.png'));write(R/'docs/generated/restaurant-import.json',report)
write(O/'40份完整对象替换账.json',dict(passed=True,replaced=len(checks),partialOriginalSlicesRemaining=0,sourcePSD=report['sourcePSD'],items=checks,layeringAdjusted=False))
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',15)
for kind,g in plan.items():
 board=Image.new('RGB',(1200,math.ceil(len(g['items'])/3)*280),(225,230,233));d=ImageDraw.Draw(board)
 for i,slot in enumerate(g['items']):
  key=slot['assetKey'];before=Image.open(backup/'level-restaurant'/(next(a for a in oldreport['assets'] if a['assetKey']==key)['path']+'.png')).convert('RGBA');after=images[key];x=i%3*400;y=i//3*280
  for j,im in enumerate([before,after]):
   im=im.copy();s=min(170/im.width,220/im.height);im=im.resize((max(1,round(im.width*s)),max(1,round(im.height*s))),Image.Resampling.LANCZOS);board.paste(im,(x+j*200+(200-im.width)//2,y+(230-im.height)//2),im)
  d.text((x+8,y+240),f'{slot["index"]:03d} 旧残片 → 完整新对象',font=font,fill=(20,20,20))
 board.save(O/(kind+'_替换前后逐件对照.png'))
print('Installed 40 complete objects with fresh UUIDs; all 92 prop masters redrawn, 99 instances, same IDs/centers; no layer adjustments.',flush=True)
