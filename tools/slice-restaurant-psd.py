"""Split Level002 native foreground; untouched paired background + furniture patches.
No runtime project assets are installed by this PSD authoring script.
"""
from pathlib import Path
import json,csv,runpy,math,sys,hashlib
import numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont,ImageFilter
R=Path(__file__).resolve().parents[1];sys.path.append(str(R/'.tmp/ui_psd_libs'))
from psd_tools import PSDImage
from psd_tools.api.layers import Group,PixelLayer
O=R/'outputs/Level002_打烊餐馆_双图分层PSD_20261218';S=Image.open(O/'参考图1_堆叠场景.png').convert('RGBA');BG=Image.open(O/'参考图2_空置底图.png').convert('RGBA');assert S.size==BG.size==(1254,1254)
plans=runpy.run_path(str(R/'tools/restaurant-layer-plan.py'))['PLANS'];source=np.array(S);items=[]
for i,p in enumerate(plans,1):
 pts=p['points'];x=max(0,math.floor(min(t[0] for t in pts))-2);y=max(0,math.floor(min(t[1] for t in pts))-2);xr=min(1254,math.ceil(max(t[0] for t in pts))+3);yb=min(1254,math.ceil(max(t[1] for t in pts))+3);w,h=xr-x,yb-y
 mask=Image.new('L',(w*4,h*4));d=ImageDraw.Draw(mask);scale=lambda points:[(round((px-x)*4),round((py-y)*4)) for px,py in points];d.polygon(scale(pts),fill=255)
 for hole in p['holes']:d.polygon(scale(hole),fill=0)
 alpha=np.array(mask.resize((w,h),Image.Resampling.LANCZOS));alpha[alpha<48]=0;rgb=source[y:yb,x:xr,:3].astype(float)
 if i==9:
  neutral=(rgb.max(axis=2)-rgb.min(axis=2))<np.maximum(rgb.max(axis=2),1)*.32;alpha*=np.uint8(neutral)
 if i in [10,16]:
  yy,xx=np.indices(alpha.shape);blue=(rgb[:,:,2]>rgb[:,:,0]+18)&(rgb[:,:,2]>rgb[:,:,1]+7);alpha[blue&(yy+y>715)]=0
 if i==4:
  yy,xx=np.indices(alpha.shape);alpha[(yy+y>318)&(rgb.min(axis=2)>100)]=0
 if i==62:
  yy,xx=np.indices(alpha.shape);alpha[yy+y>673]=0
 if p['mode']=='blue-mesh':
  blue=(rgb[:,:,2]>rgb[:,:,0]+15)&(rgb[:,:,2]>rgb[:,:,1]+7);near=cv2.dilate(np.uint8(blue),np.ones((3,3),np.uint8));keep=blue|((near>0)&(rgb.max(axis=2)<65));alpha*=np.uint8(keep)
 elif p['mode'] in ['wire-mesh','tool-mesh']:
  # Warm-lit steel cannot be chroma-keyed as neutral gray: that destroys its
  # mesh. Trace its continuous strands on a supersampled native-coordinate mask.
  grid=Image.new('L',(w*4,h*4));gd=ImageDraw.Draw(grid)
  def stroke(points,width=1.15):gd.line(scale(points),fill=255,width=round(width*4),joint='curve')
  if p['mode']=='wire-mesh':
   clip=Image.new('L',(w*4,h*4));ImageDraw.Draw(clip).ellipse(((704-x)*4,(802-y)*4,(780-x)*4,(845-y)*4),fill=255)
   top=Image.new('L',(w*4,h*4));td=ImageDraw.Draw(top)
   for gy in [808,813,818,823,828,833,838,842]:td.line(scale([(701,gy+5),(721,gy),(746,gy-2),(780,gy-4)]),fill=255,width=4)
   for gx in [711,718,725,732,739,746,753,760,767,774]:td.line(scale([(gx-7,800),(gx,817),(gx+6,846)]),fill=255,width=4)
   grid=Image.fromarray(np.minimum(np.array(top),np.array(clip)));gd=ImageDraw.Draw(grid)
   gd.ellipse(((704-x)*4,(802-y)*4,(780-x)*4,(845-y)*4),outline=255,width=7)
   for line in [[(709,835),(716,853),(729,867),(748,871),(764,864),(775,839)],[(713,843),(728,851),(746,855),(764,850),(774,841)],[(716,851),(730,859),(748,863),(764,857),(772,847)],[(722,861),(734,867),(750,870),(763,864)]]:stroke(line)
   for gx in [714,721,729,737,745,753,761,769]:stroke([(gx,841),(gx+1,853),(gx+2,866)])
  else:
   upper=np.array(mask);yy,xx=np.indices(upper.shape);upper[yy/4+y>=439]=0;grid=Image.fromarray(upper);gd=ImageDraw.Draw(grid)
   for line in [[(959,436),(1008,453),(1036,440)],[(960,439),(965,466),(1012,481),(1031,470),(1036,441)],[(965,446),(1011,461),(1034,449)],[(966,454),(1012,469),(1033,456)],[(966,462),(1012,477),(1031,465)]]:stroke(line,1.25)
   for gx in [964,971,979,987,995,1003,1011]:stroke([(gx,439+(gx-962)*.30),(gx+2,466+(gx-962)*.30)])
   for gx in [1016,1023,1030]:stroke([(gx,450-(gx-1010)*.45),(gx-3,477-(gx-1010)*.45)])
  mesh=np.array(grid.resize((w,h),Image.Resampling.LANCZOS));mesh[mesh<48]=0;alpha=np.minimum(alpha,mesh)
 im=S.crop((x,y,xr,yb));im.putalpha(Image.fromarray(alpha));items.append({**p,'id':f'restaurant-{i:03d}','index':i,'box':[x,y,w,h],'image':im})

# POS terminal is fixed in both references. It occludes the small paper bag;
# none of its dark blue panel may be exported as part of that bag.
fixed_pos=Image.new('L',(1254,1254));ImageDraw.Draw(fixed_pos).polygon([(376,456),(482,490),(485,535),(468,578),(445,589),(394,571)],fill=255)
for r in items:
 if r['index']!=20:continue
 x,y,w,h=r['box'];a=np.array(r['image'].getchannel('A'));a[np.array(fixed_pos)[y:y+h,x:x+w]>0]=0;r['image'].putalpha(Image.fromarray(a));r['occluded']=True

# Preserve the photograph's visible occlusion; do not turn the image of an
# overlying utensil into part of the pot/bowl that sits underneath it.
full_masks=[]
for r in items:
 m=np.zeros((1254,1254),np.uint8);x,y,w,h=r['box'];m[y:y+h,x:x+w]=np.array(r['image'].getchannel('A'));full_masks.append(m)
for i,r in enumerate(items):
 higher=np.zeros((1254,1254),np.uint8)
 for m in full_masks[i+1:]:higher=np.maximum(higher,m)
 x,y,w,h=r['box'];a=np.array(r['image'].getchannel('A'));over=higher[y:y+h,x:x+w];hidden=(a>0)&(over>180);removed=int(hidden.sum());a[over>180]=0
 # Keep lower antialiased edges under fractional cover to avoid a one-pixel gap.
 r['image'].putalpha(Image.fromarray(a));r['visibleOverlapPixelsRemoved']=removed;r['occluded']=r['occluded'] or removed>12
 dest=O/'道具切图PNG'/r['kind']/f"{r['index']:03d}_{r['name']}.png";dest.parent.mkdir(parents=True,exist_ok=True);r['image'].save(dest);r['png']=dest.relative_to(R).as_posix()
 mask_path=O/'切图蒙版'/r['kind']/f"{r['index']:03d}_{r['name']}_mask.png";mask_path.parent.mkdir(parents=True,exist_ok=True);r['image'].getchannel('A').save(mask_path)
 r['alphaMask']=mask_path.relative_to(R).as_posix();r['visiblePixels']=int(np.count_nonzero(a));assert r['visiblePixels']>8,(r['name'],'empty extraction')

font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',16)
groups=list(dict.fromkeys(p['kind'] for p in plans))
for kind in groups:
 group=[p for p in items if p['kind']==kind];sheet=Image.new('RGB',(1400,math.ceil(len(group)/5)*240),(245,245,245));d=ImageDraw.Draw(sheet)
 for j,r in enumerate(group):
  im=r['image'].copy();im.thumbnail((252,195),Image.Resampling.LANCZOS);x=j%5*280;y=j//5*240;sheet.paste(im,(x+(280-im.width)//2,y+(202-im.height)//2),im);d.text((x+5,y+211),f"{r['index']:03d} {r['name']}"[:20],font=font,fill=(25,25,25))
 sheet.save(O/(kind+'_切图检查.jpg'),quality=95)
manifest={k:v for k,v in dict(canvas=[1254,1254],background='参考图2_空置底图.png',placement='reference1-native-coordinate',originalPropPixelsResized=False,items=[{k:v for k,v in r.items() if k!='image'} for r in items]).items()}
(O/'图层坐标与切图清单.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
with (O/'道具图层清单.csv').open('w',encoding='utf-8-sig',newline='') as f:
 writer=csv.writer(f);writer.writerow(['ID','图层名称','分类','X','Y','宽','高','被遮挡待补齐','PNG','蒙版'])
 for r in items:writer.writerow([r['id'],r['name'],r['kind'],*r['box'],r['occluded'],r['png'],r['alphaMask']])

if '--psd' not in sys.argv:print('Staged native foreground slices:',len(items),'; inspect white-background sheets before PSD assembly.');raise SystemExit(0)
aligned=Image.open(O/'家具对齐补图_选用.png').convert('RGBA');assert aligned.size==(1254,1254)
psd=PSDImage.new('RGB',(1254,1254),color=(7,11,18));base=PixelLayer.frompil(BG,psd,name='00_参考图2_原始底图_完整保留')
patch_group=Group.new(psd,'05_家具对齐补层_可整体隐藏')
# Replacing only a furniture polygon leaves the old reference-2 stools/table
# shadows visible around it. A broad, softly joined lower-scene repair removes
# those ghosts without a hard polygon edge across the tiled floor.
yy=np.arange(1254)[:,None];floor_alpha=np.repeat(np.uint8(np.clip((yy-350)/80,0,1)*255),1254,axis=1);floor_patch=aligned.copy();floor_patch.putalpha(Image.fromarray(floor_alpha));PixelLayer.frompil(floor_patch,patch_group,name='地面衔接与旧家具残影清除');floor_patch.save(O/'地面衔接与旧家具残影清除.png')
patches=[
 ('收银台与前景餐桌凳子_对齐',[(250,491),(360,433),(465,447),(558,493),(723,602),(733,693),(958,769),(955,1125),(829,1199),(355,1207),(330,1044),(330,860),(265,770),(253,583)]),
 ('料理台与水槽柜面_对齐',[(503,431),(537,399),(690,403),(789,401),(892,424),(963,446),(1143,475),(1206,521),(1213,707),(1193,760),(946,808),(917,801),(912,648),(704,578)]),
 ('挂墙厨具衔接_去除重影',[(1026,254),(1248,282),(1248,465),(1026,432)]),
 ]
for name,points in patches:
 m=Image.new('L',(1254,1254));ImageDraw.Draw(m).polygon(points,fill=255);m=m.filter(ImageFilter.GaussianBlur(3));patch=aligned.copy();patch.putalpha(m);bbox=m.getbbox();im=patch.crop(bbox);PixelLayer.frompil(im,patch_group,name=name,left=bbox[0],top=bbox[1]);im.save(O/(name+'.png'))
prop_group=Group.new(psd,'20_图1原位道具_分门别类');category_groups={}
for r in items:
 group=category_groups.get(r['kind'])
 if group is None:group=Group.new(prop_group,r['kind']);category_groups[r['kind']]=group
 layer=PixelLayer.frompil(r['image'],group,name=f"{r['index']:03d}_{r['name']}"+('_可见部_有遮挡' if r['occluded'] else ''),left=r['box'][0],top=r['box'][1])
reference=Group.new(psd,'99_原图对照_默认隐藏');reference.visible=False;PixelLayer.frompil(S,reference,name='参考图1_原始堆叠场景');PixelLayer.frompil(BG,reference,name='参考图2_原始空置底图')
for layer in psd.descendants():layer.name=layer.name
path=O/'Level002_打烊餐馆_原位拆分与家具对齐.psd';psd.save(path);PSDImage.open(path).composite(ignore_preview=True).convert('RGB').save(O/'PSD默认拼合预览.png')
source_checks=[]
for r in items:
 x,y,w,h=r['box'];im=np.array(r['image']);mask=im[:,:,3]>0;assert np.array_equal(im[:,:,:3][mask],source[y:y+h,x:x+w,:3][mask]);source_checks.append(dict(id=r['id'],sourcePixels=int(mask.sum()),nativePosition=r['box'],sourceRGBUnchanged=True))
check=dict(passed=True,propCount=len(items),sourceCoordinateChecks=source_checks,reference2RGBExactlyRetained=np.array_equal(np.array(base.topil().convert('RGBA'))[:,:,:3],np.array(BG)[:,:,:3]),furnitureAlignmentSeparateLayers=True,sourcePropsRedrawn=False,occludedFragmentsExplicitlyMarked=True,psd=str(path.relative_to(R)))
(O/'PSD分层与原位校验.json').write_text(json.dumps(check,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print('PSD saved:',path,'props',len(items))
