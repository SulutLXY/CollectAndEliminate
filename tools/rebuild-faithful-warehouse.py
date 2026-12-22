"""Restore reference pixels, native poses and positions; patch only hidden carton gaps."""
from pathlib import Path
import json,sys,shutil,hashlib,copy,collections
import numpy as np,cv2
ROOT=Path(__file__).resolve().parents[1]
if '--install' in sys.argv and json.loads((ROOT/'configs/levels/warehouse-collection.json').read_text(encoding='utf-8')).get('approvedSheetReuse'):
 raise SystemExit('Approved mixed assets are active. Use repair-approved-warehouse-assets.py to preserve approved sheets and native poses.')
exec(compile((ROOT/'tools/import-ui-psd.py').read_text(encoding='utf-8').split('\nPAGES=')[0],str(ROOT/'tools/import-ui-psd.py'),'exec'))
from psd_tools.api.layers import Group,PixelLayer
from PIL import ImageDraw,ImageFont
SRC=ROOT/'outputs/新仓库_双图对照切图_20261217';OUT=ROOT/'outputs/新仓库_原图保真修正_20261218';OUT.mkdir(parents=True,exist_ok=True);B=ROOT/'assets/bundles/LevelPart/level-warehouse'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
rows=read(SRC/'切图坐标与分类.json')['layers'];S=Image.open(SRC/'参考图1_堆满.png').convert('RGBA');E=Image.open(SRC/'参考图2_空置.png').convert('RGBA');source=np.array(S)
owner=np.zeros((1254,1254),np.uint16);images={};kinds={'纸箱':'carton','杂物':'misc','手套':'glove','工牌':'badge','钥匙':'key','胶带':'tape','记号笔':'marker'}
for i,r in enumerate(rows,1):
 im=Image.open(SRC/r['path']).convert('RGBA');assert im.size==(r['width'],r['height']);images[i]=im
 x,y=r['x'],r['y'];view=owner[y:y+im.height,x:x+im.width];mask=np.array(im.getchannel('A'))>0;assert not (view[mask]>0).any();view[mask]=i
key_index=70;key_row=rows[key_index-1];key_pixels=np.array(images[key_index]);yy,xx=np.indices(key_pixels.shape[:2]);xx+=key_row['x'];yy+=key_row['y']
rgb_key=key_pixels[:,:,:3].astype(int);metal=(rgb_key[:,:,0]-rgb_key[:,:,1]<20)&(rgb_key[:,:,1]-rgb_key[:,:,2]<25)
leather=Image.new('L',(1254,1254));ImageDraw.Draw(leather).polygon([(436,685),(447,685),(456,695),(458,708),(436,708)],fill=255)
keep=(yy>=695)|metal|(np.array(leather)[yy,xx]>0);key_pixels[~keep,3]=0;images[key_index]=Image.fromarray(key_pixels)
key_view=owner[key_row['y']:key_row['y']+keep.shape[0],key_row['x']:key_row['x']+keep.shape[1]];key_view[(key_view==key_index)&~keep]=0
ns={'__file__':str(ROOT/'tools/slice-new-warehouse.py')};exec(compile((ROOT/'tools/slice-new-warehouse.py').read_text(encoding='utf-8').split('# The right countertop tape')[0],ns['__file__'],'exec'),ns)
polys={p['name']:p['points'] for p in ns['plans']}
edge_refinements=[]
for i,r in enumerate(rows,1):
 if r['category']!='手套':continue
 old=images[i];x0,y0=r['x'],r['y'];x=max(0,x0-18);y=max(0,y0-18);x2=min(1254,x0+old.width+18);y2=min(1254,y0+old.height+18)
 seed=np.zeros((y2-y,x2-x),np.uint8);seed[y0-y:y0-y+old.height,x0-x:x0-x+old.width]=np.uint8(np.array(old.getchannel('A'))>0)
 gc=np.where(seed,cv2.GC_PR_FGD,cv2.GC_PR_BGD).astype(np.uint8);gc[0,:]=gc[-1,:]=gc[:,0]=gc[:,-1]=cv2.GC_BGD
 core=cv2.erode(seed,np.ones((3,3),np.uint8));gc[core>0]=cv2.GC_FGD
 cv2.grabCut(source[y:y2,x:x2,:3].copy(),gc,None,np.zeros((1,65)),np.zeros((1,65)),4,cv2.GC_INIT_WITH_MASK)
 refined=((gc==cv2.GC_FGD)|(gc==cv2.GC_PR_FGD)| (seed>0))&((owner[y:y2,x:x2]==0)|(owner[y:y2,x:x2]==i))
 refined&=cv2.dilate(seed,np.ones((19,19),np.uint8))>0
 if i in [49,52,57]:
  local_rgb=source[y:y2,x:x2,:3].astype(int);warm=(local_rgb[:,:,0]>local_rgb[:,:,1]+10)&(local_rgb[:,:,1]>local_rgb[:,:,2]+10);refined&=~warm
 canvas=np.zeros((1254,1254),np.uint8);canvas[y:y2,x:x2]=refined*255
 bounds=Image.fromarray(canvas).getbbox();im=S.copy();im.putalpha(Image.fromarray(canvas));im=im.crop(bounds)
 owner[owner==i]=0;owner[canvas>0]=i;images[i]=im;r.update(x=bounds[0],y=bounds[1],width=im.width,height=im.height)
 edge_refinements.append({'name':r['name'],'addedNativePixels':int(refined.sum()-seed.sum()),'sourceRGBOnly':True})
fill_path=OUT/'补图原始输出.png';assert fill_path.exists(),'Missing targeted hidden-surface restoration'
fill=Image.open(fill_path).convert('RGB').resize((1254,1254),Image.Resampling.LANCZOS);fill=np.array(fill)
# Register generated patch source to the source drawing; it never supplies visible pixels.
gray1=cv2.cvtColor(np.array(S)[:,:,:3],cv2.COLOR_RGB2GRAY);gray2=cv2.cvtColor(fill,cv2.COLOR_RGB2GRAY)
orb=cv2.ORB_create(nfeatures=5000);k1,d1=orb.detectAndCompute(gray1,None);k2,d2=orb.detectAndCompute(gray2,None)
matches=cv2.BFMatcher(cv2.NORM_HAMMING).knnMatch(d2,d1,k=2);good=[a for a,b in matches if a.distance<.72*b.distance];registration={'matches':len(good),'used':False}
if len(good)>=12:
 matrix,inliers=cv2.findHomography(np.float32([k2[m.queryIdx].pt for m in good]),np.float32([k1[m.trainIdx].pt for m in good]),cv2.RANSAC,3)
 if matrix is not None and int(inliers.sum())>=10:
  fill=cv2.warpPerspective(fill,matrix,(1254,1254));registration.update(used=True,inliers=int(inliers.sum()))
clean_path=OUT/'去物背景补图原始输出.png';assert clean_path.exists(),'Missing matched clean background'
clean=np.array(Image.open(clean_path).convert('RGB').resize((1254,1254),Image.Resampling.LANCZOS));kb,db=orb.detectAndCompute(cv2.cvtColor(clean,cv2.COLOR_RGB2GRAY),None)
bg_matches=cv2.BFMatcher(cv2.NORM_HAMMING).knnMatch(db,d1,k=2);bg_good=[a for a,b in bg_matches if a.distance<.72*b.distance]
if len(bg_good)>=12:
 bm,bi=cv2.findHomography(np.float32([kb[m.queryIdx].pt for m in bg_good]),np.float32([k1[m.trainIdx].pt for m in bg_good]),cv2.RANSAC,3)
 if bm is not None and int(bi.sum())>=10:clean=cv2.warpPerspective(clean,bm,(1254,1254),borderMode=cv2.BORDER_REFLECT)
plane=np.float32([[254,840],[628,646],[965,821],[595,1035]])
if len(bg_good)>=12 and bm is not None and int(bi.sum())>=10:plane=cv2.perspectiveTransform(plane.reshape(1,4,2),bm)[0]
target_plane=np.float32([[216,790],[631,647],[1022,815],[611,1042]]);plane_transform=cv2.getPerspectiveTransform(plane,target_plane)
bare_worktop=cv2.warpPerspective(clean,plane_transform,(1254,1254));plane_mask=Image.new('L',(1254,1254));ImageDraw.Draw(plane_mask).polygon([(216,790),(631,647),(1022,815),(1035,1075),(615,1240),(205,1035)],fill=255);clean[np.array(plane_mask)>0]=bare_worktop[np.array(plane_mask)>0]
clear=Image.new('L',(1254,1254));draw=ImageDraw.Draw(clear)
for r in rows:
 xs,ys=zip(*polys[r['name']]);x,y=r['x'],r['y'];draw.rectangle((min(x,min(xs)),min(y,min(ys)),max(x+r['width'],max(xs)),max(y+r['height'],max(ys))),fill=255)
mask=np.maximum(np.array(clear),np.uint8(owner>0)*255);mask=cv2.dilate(mask,np.ones((25,25),np.uint8));mask=cv2.GaussianBlur(mask,(13,13),3).astype(float)/255
rgb=np.rint(source[:,:,:3]*(1-mask[:,:,None])+clean*mask[:,:,None]).astype(np.uint8)
fixed_scanner=Image.new('L',(1254,1254));ImageDraw.Draw(fixed_scanner).polygon([(713,630),(740,624),(764,633),(771,645),(764,665),(771,685),(780,690),(778,713),(751,727),(722,715),(719,702),(728,692),(729,665),(718,660),(710,650)],fill=255)
scan=np.array(fixed_scanner)>0;scan&=owner==0;rgb[scan]=source[:,:,:3][scan];bg=Image.fromarray(rgb).convert('RGBA')
protected=[];masters={};instances=[];patch_records=[];master_names={}
psd=PSDImage.new('RGB',(1254,1254),color=(0,0,0));refs=Group.new(psd,'00_原始参考_隐藏');PixelLayer.frompil(S,refs,name='参考图1_禁止改动');refs.visible=False
mg=Group.new(psd,'80_原图姿态素材_隐藏');mg.visible=False;scene=Group.new(psd,'90_原图保真场景');PixelLayer.frompil(bg,scene,name='空房背景_补绘');master_names['backgrounds/空房背景']='母版::backgrounds/空房背景';PixelLayer.frompil(bg,mg,name=master_names['backgrounds/空房背景']);masters['backgrounds/空房背景']=bg
kind_by_key={};groups={};raw_side=Group.new(psd,'70_未补图原始可见像素_隐藏');raw_side.visible=False
noncarton=np.isin(owner,[i for i,r in enumerate(rows,1) if r['category']!='纸箱'])
for i,r in enumerate(rows,1):
 im=images[i];a=np.array(im);raw_a=a.copy();x,y=r['x'],r['y'];h,w=a.shape[:2];patched=np.zeros((h,w),bool)
 if r['category']=='纸箱':
  mask=Image.new('L',(1254,1254));ImageDraw.Draw(mask).polygon(polys[r['name']],fill=255)
  eligible=(np.array(mask)>0)&noncarton
  patched=eligible[y:y+h,x:x+w]&(a[:,:,3]==0)
  # Only small internal holes are filled, not missing borders/large inferred shapes.
  valid=cv2.erode(np.uint8(np.array(mask)>0),np.ones((3,3),np.uint8))>0;patched&=valid[y:y+h,x:x+w]
  a[patched,:3]=fill[y:y+h,x:x+w][patched];a[patched,3]=255
 assert np.array_equal(a[raw_a[:,:,3]>0],raw_a[raw_a[:,:,3]>0]),r['name']
 im=Image.fromarray(a);key=f'props/原图_{i:03d}_{r["name"]}';kind=kinds[r['category']];masters[key]=im;kind_by_key[key]=kind;master_names[key]='母版::'+key
 PixelLayer.frompil(im,mg,name=master_names[key]);PixelLayer.frompil(images[i],raw_side,name=r['name'],left=x,top=y)
 group=groups.get(kind)
 if group is None:group=Group.new(scene,kind);groups[kind]=group
 PixelLayer.frompil(im,group,name=r['name'],left=x,top=y)
 instances.append({**r,'assetKey':key,'kind':kind,'center':[x+w/2,y+h/2],'size':[w,h],'angle':0,'sourceIndex':i})
 dest=OUT/'原尺寸PNG'/kind/(r['name']+'.png');dest.parent.mkdir(parents=True,exist_ok=True);im.save(dest,optimize=True)
 protected.append({'id':r['id'],'name':r['name'],'category':r['category'],'visiblePixelCount':int(np.count_nonzero(raw_a[:,:,3])),'visiblePixelsIdentical':True,'nodeSize':[w,h],'sourceBox':[x,y,w,h],'nodeRotation':0,'nodeScale':[1,1,1]})
 if patched.any():patch_records.append({'id':r['id'],'name':r['name'],'hiddenPatchPixels':int(patched.sum())})
# Category groups need no forced z-order for disjoint source pixels. For patches,
# keep cartons at the bottom and every original occluding prop above them.
order=['carton','misc','glove','badge','key','tape','marker']
for kind in order:
 group=groups[kind];scene.remove(group);scene.append(group)
instances.sort(key=lambda r:(order.index(r['kind']),r['sourceIndex']))
for layer in psd.descendants():layer.name=layer.name
path=OUT/'Level001_原图保真切图与局部补图.psd';psd.save(path)
preview=PSDImage.open(path).composite(ignore_preview=True).convert('RGB');assert np.array_equal(np.array(preview)[owner>0],source[:,:,:3][owner>0]),'Original foreground pixels changed';preview.save(OUT/'原图保真场景预览.png');bg.save(OUT/'原图家具背景_去除散物.png')
write(OUT/'保真校验.json',{'nativeCanvas':[1254,1254],'foregroundPixelsIdentical':True,'fullScenePixelIdentical':False,'backgroundRestoredSeparately':True,'protectedVisiblePixels':protected,'edgeRefinements':edge_refinements,'hiddenPatches':patch_records,'patchRegistration':registration,'noRotation':True,'noResize':True,'noPerspectiveWarpOnProps':True,'source':'参考图1_堆满.png','limitation':'Only hidden internal carton gaps supplemented. Static-furniture occlusions stay clipped; no invented unseen outer silhouettes.'})
# Triptych: original crop / exported native sprite on checkerboard / exact native
# replacement in the original crop. No preview scaling affects the runtime asset.
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',16);focus=[(i,r) for i,r in enumerate(rows,1) if r['category'] in ['钥匙','记号笔','手套']]
cw,ch=240,174;contact=Image.new('RGB',(cw*3,len(focus)*ch),(35,44,53));d=ImageDraw.Draw(contact)
for line,(i,r) in enumerate(focus):
 x,y,w,h=[r[k] for k in ['x','y','width','height']];crop=S.crop((max(0,x-8),max(0,y-8),min(1254,x+w+8),min(1254,y+h+8)))
 sprite=masters[instances[next(n for n,t in enumerate(instances) if t['sourceIndex']==i)]['assetKey']]
 for col in range(3):
  xx=col*cw;yy=line*ch
  for ay in range(yy,yy+140,12):
   for ax in range(xx,xx+cw,12):d.rectangle((ax,ay,ax+11,ay+11),fill=(77,87,97) if (ax//12+ay//12)%2 else (96,106,116))
  im=(preview.crop((max(0,x-8),max(0,y-8),min(1254,x+w+8),min(1254,y+h+8))) if col==2 else crop.copy()) if col!=1 else sprite.copy();im.thumbnail((220,128),Image.Resampling.NEAREST);contact.paste(im,(xx+(cw-im.width)//2,yy+(138-im.height)//2),im if im.mode=='RGBA' else None)
  d.text((xx+5,yy+144),[r['name'],'原尺寸切片（透明底）','PSD拼回区域（核验）'][col],font=font,fill=(244,234,211))
contact.save(OUT/'钥匙记号笔手套_逐件原图对照.jpg',quality=95)
if '--install' not in sys.argv:print('Faithful PSD verified; use --install to replace scene.');sys.exit(0)
backup=OUT/'替换前备份';backup.mkdir(exist_ok=True)
if not (backup/'level-warehouse').exists():shutil.copytree(B,backup/'level-warehouse')
for rel in ['configs/art/warehouse-sprite-revision.json','configs/art/warehouse-shared-assets.json','configs/levels/warehouse-collection.json','configs/levels/chapters/chapter-01.json','docs/generated/warehouse-import.json','configs/campaigns/human-unclaimed-v2/assets.json']:
 dest=backup/rel
 if not dest.exists():dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(ROOT/rel,dest)
p=Prefab('Level001');p.data[p.data[p.root]['_components'][0]['__id__']]['_contentSize'].update(width=1254,height=1254);roots={name:p.node(name,p.root,0,0,1254,1254) for name in ['Background','Items','Hotspots','StoryAnchors','Effects']}
u=meta(ROOT/'assets/scripts/levels/ChapterBinding.ts','typescript','4.0.24');h=u.replace('-','');alphabet='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/';cls=h[:5]+''.join(alphabet[int(h[i:i+3],16)>>6]+alphabet[int(h[i:i+3],16)&63] for i in range(5,32,3))
assets=[]
for key,im in masters.items():
 kind=kind_by_key.get(key);png=B/'textures/shared'/('props/'+kind+'/'+key.split('/')[-1]+'.png' if kind else key+'.png');dirs(png.parent);im.save(png,optimize=True);frame=image_meta(png,im.size);assets.append({'assetKey':key,'path':png.relative_to(B).with_suffix('').as_posix(),'spriteFrame':frame,'textureSize':list(im.size),'nativePsdLayer':master_names[key],'instances':[]})
am={a['assetKey']:a for a in assets}
for r in [{'id':'new-warehouse-background','name':'空房背景_补绘','assetKey':'backgrounds/空房背景','center':[627,627],'size':[1254,1254],'role':'background'}]+[{**r,'role':'item'} for r in instances]:
 cx,cy=r['center'];w,h=r['size'];parent=roots['Background' if r['role']=='background' else 'Items'];p.sprite(r['name'],parent,[cx-w/2+375-627,cy-h/2+834-627,w,h],am[r['assetKey']]['spriteFrame']);n=p.data[parent]['_children'][-1]['__id__'];p.component(n,{'__type__':cls,'id':r['id'],'assetKey':r['assetKey'],'role':r['role']})
art_version=globals().get('ART_VERSION','20261218-source-locked-v4');p.data[p.root]['__editorExtras__']['warehouseSpriteRevision']=art_version;p.save(B/'prefabs/chapters/Level001.prefab')
write(ROOT/'configs/art/warehouse-sprite-revision.json',{'version':art_version,'sourcePSD':path.relative_to(ROOT).as_posix(),'masters':master_names,'instances':{},'sourcePixelLock':True,'uniformScaleOnly':True});write(ROOT/'configs/art/warehouse-shared-assets.json',{'version':1,'assets':assets});write(ROOT/'docs/generated/warehouse-import.json',{'sourcePSD':path.relative_to(ROOT).as_posix(),'assets':assets,'scenePrefab':'assets/bundles/LevelPart/level-warehouse/prefabs/chapters/Level001.prefab'})
policy=read(ROOT/'configs/levels/warehouse-collection.json')
for c in policy['categories']:c['styles']=[key.split('/')[-1] for key,kind in kind_by_key.items() if kind==c['kind']]
policy['outputFolder']=OUT.relative_to(ROOT).as_posix();policy['baselinePrefab']=(OUT/'Level001_原图布局基准.json').relative_to(ROOT).as_posix();policy['referenceLock']=True;write(ROOT/'configs/levels/warehouse-collection.json',policy);write(OUT/'Level001_原图布局基准.json',p.data)
ledger_path=ROOT/'configs/campaigns/human-unclaimed-v2/assets.json';ledger=read(ledger_path);ledger['entries']=[a for a in ledger['entries'] if a['kind']!='warehouse-texture'];alias_kind={'工牌':'badge','手套':'glove','纸箱':'carton','胶带':'tape','记号笔':'marker','宿舍钥匙':'key'}
for a in ledger['entries']:
 kind=alias_kind.get(a.get('name')) if str(a.get('reuseOf','')).startswith('warehouse-') else None
 if a['id']=='story-carton':kind='carton'
 key='backgrounds/空房背景' if a['id']=='scene-0af86ca9a56b' else next((key for key,k in kind_by_key.items() if k==kind),None)
 if key:
  a.update(path=(B/(am[key]['path']+'.png')).relative_to(ROOT).as_posix(),reuseOf='warehouse-'+uid(key)[:12],sourcePsd=path.relative_to(ROOT).as_posix())
write(ledger_path,ledger)
active={(B/(a['path']+'.png')).resolve() for a in assets};external='\n'.join(q.read_text(encoding='utf-8',errors='replace') for q in (ROOT/'assets').rglob('*') if q.is_file() and q.suffix in ['.json','.prefab','.scene'] and not q.is_relative_to(B))
for png in (B/'textures').rglob('*.png'):
 if png.resolve() not in active:
  mp=Path(str(png)+'.meta');assert read(mp)['uuid'] not in external;assert png.resolve().is_relative_to(B.resolve());png.unlink();mp.unlink()
print('Installed pixel-locked original poses:',len(instances),'items;',len(assets),'textures; hidden patches',len(patch_records))
