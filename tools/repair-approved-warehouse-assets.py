"""Reuse the three approved sheets; clean/complete badges without changing locked poses."""
from pathlib import Path
import sys,json,hashlib,copy,shutil,math
import numpy as np,cv2
ROOT=Path(__file__).resolve().parents[1]
if '--install' in sys.argv and any(k in json.loads((ROOT/'configs/art/warehouse-sprite-revision.json').read_text(encoding='utf-8')) for k in ['assetRepairManifest','redrawManifest']):
 raise SystemExit('v6 has reviewed native cutout repairs. Use install-warehouse-cutout-repairs.py; v5 installation would discard them.')
exec(compile((ROOT/'tools/import-ui-psd.py').read_text(encoding='utf-8').split('\nPAGES=')[0],str(ROOT/'tools/import-ui-psd.py'),'exec'))
from psd_tools.api.layers import Group,PixelLayer
from PIL import ImageDraw,ImageFont
OUT=ROOT/'outputs/新仓库_认可素材复用与修复_20261218';B=ROOT/'assets/bundles/LevelPart/level-warehouse';ART_VERSION='20261218-approved-mixed-v5'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
snapshot=OUT/'输入快照';snapshot.mkdir(exist_ok=True)
if not (snapshot/'资源账.json').exists():
 shutil.copy2(ROOT/'docs/generated/warehouse-import.json',snapshot/'资源账.json');shutil.copy2(B/'prefabs/chapters/Level001.prefab',snapshot/'预设.json')
 shutil.copytree(B/'textures',snapshot/'textures')
report=read(snapshot/'资源账.json');data=read(snapshot/'预设.json');asset_input={a['assetKey']:a for a in report['assets']};node_input={n['_name']:n for n in data if n.get('__type__')=='cc.Node'}
masters={};kind_by_key={};sources={};master_names={};instances=[];patch_records=[];protected=[]
def clean(im):
 a=np.array(im.convert('RGBA'));n,labels,stats,_=cv2.connectedComponentsWithStats(np.uint8(a[:,:,3]>100));assert n>1
 comp=1+np.argmax(stats[1:,cv2.CC_STAT_AREA]);keep=cv2.dilate(np.uint8(labels==comp),np.ones((3,3),np.uint8));a[(keep==0)|(a[:,:,3]<48)]=0
 im=Image.fromarray(a);return im.crop(im.getchannel('A').getbbox())
def atlas(file,cols,rows,names,kind):
 sheet=Image.open(OUT/file).convert('RGBA')
 for i,name in enumerate(names):
  x,y=i%cols,i//cols;crop=sheet.crop((round(x*sheet.width/cols),round(y*sheet.height/rows),round((x+1)*sheet.width/cols),round((y+1)*sheet.height/rows)))
  im=clean(crop);key='props/认可_'+name;masters[key]=im;kind_by_key[key]=kind;sources[key]={'type':'user-approved-sheet','file':file,'cell':i,'RGBRedrawn':False}
atlas('认可_纸箱.png',3,2,['封口纸箱','扁长包裹','竖纸箱','空开口纸箱','邮政花箱','黄色封口箱'],'carton')
atlas('认可_杂物.png',4,2,['灰色包装盒','气泡膜卷','绿色绳圈','蓝色胶带切割器','红色胶带切割器','绿色胶带切割器','笔筒含笔','杂物表内胶带'],'misc')
masters.pop('props/认可_杂物表内胶带');kind_by_key.pop('props/认可_杂物表内胶带');sources.pop('props/认可_杂物表内胶带')
atlas('认可_胶带.png',3,1,['米色胶带','警示胶带','银色胶带'],'tape')
mapping={}
def assign(ids,name):
 for i in ids:mapping[i]='props/认可_'+name
assign([1,2,7,8,11,13,14,16,18,19,24,25,26,27,29,30],'封口纸箱');assign([6],'竖纸箱');assign([9,10,15,20,21,23],'扁长包裹');assign([12,28],'空开口纸箱');assign([22],'邮政花箱');assign([3,17,31],'黄色封口箱')
for ids,name in [([4],'灰色包装盒'),([5,74,75,76,77,80],'米色胶带'),([78],'警示胶带'),([79],'银色胶带'),([81],'气泡膜卷'),([82],'绿色绳圈'),([83],'蓝色胶带切割器'),([84],'红色胶带切割器'),([85],'绿色胶带切割器'),([86],'笔筒含笔')]:assign(ids,name)
layout=read(OUT/'工牌修复格位.json');badge_layout={r['name']:r for r in layout}
board=np.array(Image.open(OUT/'工牌待修复_原图姿态板.png').convert('RGBA'));generated=np.array(Image.open(OUT/'工牌局部修复输出.png').convert('RGBA').resize((1600,800),Image.Resampling.LANCZOS))
sift=cv2.SIFT_create(nfeatures=1500)
badge_checks=[]
for row in report['layers']:
 a=asset_input[row['assetKey']];im=Image.open(snapshot/(a['path']+'.png')).convert('RGBA');node=node_input[row['name']];w,h=row['box'][2:];cx=node['_lpos']['x']+627;cy=627-node['_lpos']['y'];key=row['assetKey'];kind=row['kind']
 if row['role']=='background':
  masters[key]=im;sources[key]={'type':'unchanged-existing-background'};continue
 index=int(row['id'].split('-')[-1]);before={'name':row['name'],'position':node['_lpos'],'size':[w,h],'rotation':node['_lrot'],'scale':node['_lscale'],'pngSHA256':hashlib.sha256((snapshot/(a['path']+'.png')).read_bytes()).hexdigest()}
 if index in mapping:
  key=mapping[index];im=masters[key];factor=min(w/im.width,h/im.height);nw,nh=im.width*factor,im.height*factor
  cy=cy+h/2-nh/2;w,h=nw,nh
 elif kind=='badge':
  badge_meta=badge_layout[row['name']];cell=badge_meta['cell'];cell_x=cell%4*400;cell_y=cell//4*400;src=board[cell_y:cell_y+400,cell_x:cell_x+400];gen=generated[cell_y:cell_y+400,cell_x:cell_x+400]
  k1,d1=sift.detectAndCompute(cv2.cvtColor(src[:,:,:3],cv2.COLOR_RGB2GRAY),None);k2,d2=sift.detectAndCompute(cv2.cvtColor(gen[:,:,:3],cv2.COLOR_RGB2GRAY),None)
  good=[]
  if d1 is not None and d2 is not None:
   matches=cv2.BFMatcher().knnMatch(d2,d1,k=2);good=[m for m,n in matches if m.distance<.78*n.distance]
  matrix=None
  if len(good)>=4:
   candidate,inliers=cv2.estimateAffinePartial2D(np.float32([k2[m.queryIdx].pt for m in good]),np.float32([k1[m.trainIdx].pt for m in good]),method=cv2.RANSAC,ransacReprojThreshold=4)
   if candidate is not None and inliers.sum()>=4:
    scale=math.hypot(candidate[0,0],candidate[1,0]);angle=math.degrees(math.atan2(candidate[1,0],candidate[0,0]))
    if .8<scale<1.2 and abs(angle)<7:matrix=candidate
  if matrix is None:matrix=np.array([[1.,0,0],[0,1.,0]])
  offset_x=badge_meta['offset'][0]-cell_x;offset_y=badge_meta['offset'][1]-cell_y
  remap=matrix.copy()/3;remap[0,2]+=-offset_x/3+4;remap[1,2]+=-offset_y/3+4
  candidate=cv2.warpAffine(gen,remap,(im.width+8,im.height+8),flags=cv2.INTER_LANCZOS4,borderMode=cv2.BORDER_CONSTANT)
  original=np.zeros_like(candidate);original[4:4+im.height,4:4+im.width]=np.array(im)
  mask=(original[:,:,3]>0)&(candidate[:,:,3]>100);candidate[mask,:3]=original[mask,:3];candidate[mask,3]=original[mask,3]
  candidate[candidate[:,:,3]<48]=0;result=Image.fromarray(candidate);bounds=result.getchannel('A').getbbox();assert bounds
  im=result.crop(bounds);x0=row['box'][0]-4+bounds[0];y0=row['box'][1]-4+bounds[1];w,h=im.size;cx=x0+w/2;cy=y0+h/2
  key='props/修复_'+row['name'];masters[key]=im;kind_by_key[key]=kind;sources[key]={'type':'source-badge-local-repair','cell':cell,'originalFaceRGBRetained':True,'newDesign':False}
  badge_checks.append({'name':row['name'],'registrationMatches':len(good),'matrix':matrix.tolist(),'protectedOriginalPixels':int(mask.sum())})
 else:
  if index==69:
   original_scene=Image.open(ROOT/'outputs/新仓库_双图对照切图_20261217/参考图1_堆满.png').convert('RGBA');mask=Image.new('L',(1254,1254));d=ImageDraw.Draw(mask)
   d.polygon([(436,425),(442,423),(448,425),(452,428),(454,434),(453,439),(449,443),(444,446),(438,447),(433,445),(430,441),(429,435),(430,430),(433,427)],fill=255)
   d.polygon([(436,430),(441,428),(446,429),(449,432),(449,436),(446,440),(441,442),(437,442),(434,439),(433,435),(434,432)],fill=0)
   d.polygon([(441,427),(440,422),(441,418),(443,414),(448,411),(455,410),(461,411),(466,413),(468,415),(465,416),(460,414),(455,413),(450,414),(446,416),(444,419),(444,424),(445,427)],fill=255)
   d.polygon([(443,442),(449,441),(455,442),(458,445),(460,448),(462,451),(463,456),(461,459),(460,461),(462,466),(465,470),(468,476),(471,480),(472,483),(470,486),(466,486),(463,481),(459,474),(456,468),(454,466),(451,467),(446,463),(442,461),(439,457),(439,451),(440,447)],fill=255)
   d.polygon([(433,442),(439,441),(442,443),(443,448),(440,452),(441,456),(440,459),(436,460),(436,464),(435,468),(432,473),(432,477),(429,481),(426,485),(422,485),(420,481),(422,476),(422,470),(425,463),(426,458),(425,456),(424,452),(425,448),(428,445)],fill=255)
   bounds=mask.getbbox();original_scene.putalpha(mask);im=original_scene.crop(bounds);w,h=im.size;cx=bounds[0]+w/2;cy=bounds[1]+h/2;patch_records.append({'id':row['id'],'repair':'native-alpha-cleanup-and-visible-brass-key-recovery','sourceBox':list(bounds),'RGBRedrawn':False})
  if index==71:
   original_scene=Image.open(ROOT/'outputs/新仓库_双图对照切图_20261217/参考图1_堆满.png').convert('RGBA');mask=Image.new('L',(1254,1254));d=ImageDraw.Draw(mask)
   d.polygon([(635,720),(640,718),(646,718),(651,721),(654,725),(655,730),(653,735),(650,738),(646,739),(644,737),(648,734),(650,730),(649,726),(646,723),(642,722),(638,724),(636,727),(634,727),(633,724)],fill=255)
   d.polygon([(657,729),(662,728),(670,729),(676,732),(680,734),(681,738),(678,741),(676,742),(680,745),(683,748),(684,752),(682,754),(678,754),(674,751),(668,748),(663,745),(660,744),(657,741)],fill=255)
   d.polygon([(649,726),(653,724),(657,726),(662,729),(665,733),(664,737),(661,740),(658,741),(660,745),(664,751),(667,757),(669,761),(667,764),(663,764),(659,762),(657,758),(653,752),(650,748),(647,745),(645,745),(641,741),(639,737),(640,732),(643,728)],fill=255)
   d.polygon([(628,726),(633,724),(640,725),(644,728),(648,730),(648,734),(645,738),(641,739),(639,742),(638,747),(635,749),(634,754),(633,757),(630,760),(626,759),(623,756),(624,751),(626,745),(626,741),(624,738),(622,736),(623,732),(625,729)],fill=255)
   bounds=mask.getbbox();original_scene.putalpha(mask);im=original_scene.crop(bounds);w,h=im.size;cx=bounds[0]+w/2;cy=bounds[1]+h/2
   patch_records.append({'id':row['id'],'repair':'native-alpha-cleanup','sourceBox':list(bounds),'RGBRedrawn':False})
  if index==70:
   pixels=np.array(im);band=np.zeros((1254,1254),np.uint8);cv2.ellipse(band,(447,674),(19,11),-10,0,360,255,4);cv2.ellipse(band,(433,681),(17,11),20,0,360,255,4)
   original_scene=np.array(Image.open(ROOT/'outputs/新仓库_双图对照切图_20261217/参考图1_堆满.png').convert('RGB'));x,y=map(round,row['box'][:2]);rgb=original_scene[y:y+im.height,x:x+im.width];hi=rgb.max(axis=2).astype(float);lo=rgb.min(axis=2).astype(float)
   metal=(hi-lo)<np.maximum(hi,1)*.28;extra=(band[y:y+im.height,x:x+im.width]>0)&metal&(pixels[:,:,3]==0)
   pixels[extra,:3]=rgb[extra];pixels[extra,3]=255;im=Image.fromarray(pixels);patch_records.append({'id':row['id'],'repair':'native-keyring-alpha','addedOriginalMetalPixels':int(extra.sum())})
  masters[key]=im;kind_by_key[key]=kind;sources[key]={'type':'locked-original-pose','sourcePath':a['path']+'.png','alphaRepaired':index in [69,70,71]};protected.append(before)
 instances.append({'id':row['id'],'name':row['name'],'assetKey':key,'kind':kind,'center':[cx,cy],'size':[w,h],'angle':node['_euler']['z'],'sourceIndex':index})
assert len(protected)==35
psd=PSDImage.new('RGB',(1254,1254),color=(10,18,25));mg=Group.new(psd,'80_认可共享母版与保真姿态_隐藏');mg.visible=False;scene=Group.new(psd,'90_认可素材复用与修复场景');groups={}
for key,im in masters.items():
 master_names[key]='母版::'+key;PixelLayer.frompil(im,mg,name=master_names[key]);dest=OUT/'母版PNG'/(key+'.png');dest.parent.mkdir(parents=True,exist_ok=True);im.save(dest,optimize=True)
bg=masters['backgrounds/空房背景'];PixelLayer.frompil(bg,scene,name='空房背景_补绘')
for r in instances:
 kind=r['kind'];group=groups.get(kind)
 if group is None:group=Group.new(scene,kind);groups[kind]=group
 im=masters[r['assetKey']];w,h=r['size'];raster=im.resize((round(w),round(h)),Image.Resampling.LANCZOS)
 if r['angle']:raster=raster.rotate(r['angle'],Image.Resampling.BICUBIC,expand=True)
 cx,cy=r['center'];PixelLayer.frompil(raster,group,name=r['name'],left=round(cx-raster.width/2),top=round(cy-raster.height/2))
for layer in psd.descendants():layer.name=layer.name
path=OUT/'Level001_认可素材复用与定点修复.psd';psd.save(path);PSDImage.open(path).composite(ignore_preview=True).convert('RGB').save(OUT/'修复后场景预览.png')
write(OUT/'本轮修复与保留清单.json',{'approvedSets':['认可_纸箱.png','认可_杂物.png','认可_胶带.png'],'protectedOriginalPoses':protected,'badgeRepairs':badge_checks,'nativePixelRepairs':patch_records,'sources':sources,'instances':instances})
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',15);cols=6;cw,ch=210,170;items=[(k,im) for k,im in masters.items() if k.startswith('props/')];sheet=Image.new('RGB',(cols*cw,math.ceil(len(items)/cols)*ch),(40,49,58));draw=ImageDraw.Draw(sheet)
for i,(key,im) in enumerate(items):
 x=i%cols*cw;y=i//cols*ch
 for yy in range(y,y+132,12):
  for xx in range(x,x+cw,12):draw.rectangle((xx,yy,xx+11,yy+11),fill=(78,88,98) if (xx//12+yy//12)%2 else (95,105,115))
 thumb=im.copy();thumb.thumbnail((190,124),Image.Resampling.LANCZOS);sheet.paste(thumb,(x+(cw-thumb.width)//2,y+(132-thumb.height)//2),thumb);draw.text((x+4,y+141),key.split('/')[-1].replace('原图_','')[:16],font=font,fill=(242,236,218))
sheet.save(OUT/'素材保留复用及修复总览.jpg',quality=95)
if '--install' not in sys.argv:print('Staged approved reuse and badge repairs:',len(instances),'items;',len(masters),'textures.');sys.exit(0)
# Reuse the installer only; the source-first asset building path is not executed.
tail=(ROOT/'tools/rebuild-faithful-warehouse.py').read_text(encoding='utf-8').split("backup=OUT/'替换前备份'",1)[1]
exec(compile("backup=OUT/'替换前备份'"+tail,str(ROOT/'tools/rebuild-faithful-warehouse.py'),'exec'))
policy=read(ROOT/'configs/levels/warehouse-collection.json');policy['approvedSheetReuse']=True;policy['approvedSheets']=log_files=['认可_纸箱.png','认可_杂物.png','认可_胶带.png'];write(ROOT/'configs/levels/warehouse-collection.json',policy)
