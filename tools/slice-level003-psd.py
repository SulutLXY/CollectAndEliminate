"""Native source-pixel cutouts on the user's unchanged reference-2 background."""
from pathlib import Path
import sys,runpy,json,math,csv,hashlib
import numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[1];sys.path.append(str(R/'.tmp/ui_psd_libs'))
from psd_tools import PSDImage
from psd_tools.api.layers import Group,PixelLayer
O=R/'outputs/Level003_直播客厅_原图分层PSD';S=Image.open(O/'参考图1_堆叠.png').convert('RGB');BG=Image.open(O/'参考图2_背景_原样.png').convert('RGB');assert S.size==BG.size==(1254,1254)
plans=runpy.run_path(str(R/'tools/level003-cut-plan.py'))['PLANS'];source=np.array(S);rows=[]
# Combine the complete visible cup and chopsticks into one logical cutout.
cup=next(p for p in plans if p['name']=='泡面杯含筷子');cup['extraStrokes']=[p for p in plans if p['name'] in ['泡面木筷','泡面木筷二']];plans=[p for p in plans if p['name'] not in ['泡面木筷','泡面木筷二']]
# The transparent storage tubs sit behind the cup, not over its chopsticks.
cup=next(p for p in plans if p['name']=='泡面杯含筷子');plans.remove(cup);plans.insert(next(i for i,p in enumerate(plans) if p['name']=='右侧下层透明盒')+1,cup)
for index,p in enumerate(plans,1):
 allpoints=p['points']+[pt for stroke in p.get('extraStrokes',[]) for pt in stroke['points']];margin=math.ceil(p.get('width',1)/2)+3
 x=max(0,math.floor(min(v[0] for v in allpoints))-margin);y=max(0,math.floor(min(v[1] for v in allpoints))-margin);xr=min(S.width,math.ceil(max(v[0] for v in allpoints))+margin);yb=min(S.height,math.ceil(max(v[1] for v in allpoints))+margin);w,h=xr-x,yb-y
 mask=Image.new('L',(w*4,h*4));d=ImageDraw.Draw(mask);xy=lambda points:[(round((px-x)*4),round((py-y)*4)) for px,py in points]
 if p.get('strokes'):d.line(xy(p['points']),fill=255,width=round(p['width']*4),joint='curve')
 else:d.polygon(xy(p['points']),fill=255)
 for hole in p['holes']:d.polygon(xy(hole),fill=0)
 for stroke in p.get('extraStrokes',[]):d.line(xy(stroke['points']),fill=255,width=round(stroke['width']*4),joint='curve')
 alpha=np.array(mask.resize((w,h),Image.Resampling.LANCZOS));alpha[alpha<40]=0
 if any(word in p['name'] for word in ['小票','单据','杂志']):
  rgb=source[y:yb,x:xr].astype(float);paper=(rgb[:,:,0]+rgb[:,:,1]>.0+145)&(rgb[:,:,0]>rgb[:,:,2]*.6)&(alpha>0)
  # Fill internal ink/QR regions while excluding the dark countertop wedges.
  outline=np.zeros((h,w),np.uint8);cs,_=cv2.findContours(np.uint8(paper),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
  for c in cs:
   if cv2.contourArea(c)>12:cv2.drawContours(outline,[c],-1,255,-1)
  near=cv2.dilate(outline,np.ones((3,3),np.uint8));alpha[near==0]=0
  if '杂志' in p['name']:
   yy,xx=np.indices(alpha.shape);alpha[(np.abs(xx+x-542)<3)&(yy+y<605)]=0;p['partial']=True
 if p['name'] in ['红色镂空玩具球','红色镂空收纳筐']:
  rgb=source[y:yb,x:xr].astype(float);red=(rgb[:,:,0]>rgb[:,:,1]*1.16)&(rgb[:,:,0]>rgb[:,:,2]*1.1)&(rgb[:,:,0]>25);near=cv2.dilate(np.uint8(red),np.ones((3,3),np.uint8));keep=red|((near>0)&(rgb.max(axis=2)<55));alpha*=np.uint8(keep)
 if p['name'] in ['左侧螺栓组','右侧螺栓组','地毯上细小螺丝','两把开口扳手','长金属扳手']:
  rgb=source[y:yb,x:xr].astype(float);luma=rgb.max(axis=2);warm=(rgb[:,:,0]>=rgb[:,:,2]*.78)&(rgb[:,:,1]>=rgb[:,:,2]*.88)&(luma>35);keep=cv2.dilate(np.uint8(warm),np.ones((2,2),np.uint8));alpha*=keep
 rows.append(dict(index=index,id=f'level003-{index:03d}',name=p['name'],group=p['group'],box=[x,y,w,h],partial=p['partial'],alpha=alpha))
# Remove overlying-object pixels from lower slices. These are explicitly labelled
# partial cutouts, not passed off as completed independent object artwork.
full=[]
for r in rows:
 a=np.zeros((1254,1254),np.uint8);x,y,w,h=r['box'];a[y:y+h,x:x+w]=r['alpha'];full.append(a)
for i,r in enumerate(rows):
 cover=np.zeros((1254,1254),np.uint8)
 for a in full[i+1:]:cover=np.maximum(cover,a)
 x,y,w,h=r['box'];alpha=r.pop('alpha');hidden=cover[y:y+h,x:x+w]>200;n=int(np.count_nonzero((alpha>0)&hidden));alpha[hidden]=0;r['occludedPixelsExcluded']=n;r['partial']=r['partial'] or n>10
 assert np.count_nonzero(alpha)>4,(r['name'],'empty cutout')
 im=S.crop((x,y,x+w,y+h)).convert('RGBA');im.putalpha(Image.fromarray(alpha));png=O/'透明PNG'/r['group']/f'{r["index"]:03d}_{r["name"]}.png';png.parent.mkdir(parents=True,exist_ok=True);im.save(png);r['png']=png.relative_to(R).as_posix();r['image']=im
 # RGB remains the exact photographed source, including antialiased boundary RGB.
 ar=np.array(im);on=ar[:,:,3]>0;assert np.array_equal(ar[:,:,:3][on],source[y:y+h,x:x+w][on]);r['visiblePixels']=int(on.sum())
# Re-running after changing logical grouping must not leave obsolete duplicate PNGs.
expected={(R/r['png']).resolve() for r in rows};export_root=(O/'透明PNG').resolve()
for png in export_root.rglob('*.png'):
 if png.resolve() not in expected:
  assert png.resolve().is_relative_to(export_root);png.unlink()
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',15)
for group in dict.fromkeys(r['group'] for r in rows):
 rr=[r for r in rows if r['group']==group];board=Image.new('RGB',(1500,math.ceil(len(rr)/5)*240),(229,233,237));d=ImageDraw.Draw(board)
 for k,r in enumerate(rr):
  im=r['image'].copy();s=min(260/im.width,190/im.height);im=im.resize((max(1,round(im.width*s)),max(1,round(im.height*s))),Image.Resampling.LANCZOS);x=k%5*300;y=k//5*240;board.paste(im,(x+(300-im.width)//2,y+(198-im.height)//2),im);d.text((x+5,y+204),f'{r["index"]:03d} '+r['name'][:15],font=font,fill=(20,20,20));d.text((x+5,y+222),'原图可见部分｜待补全' if r['partial'] else '原图裁切',font=font,fill=(145,60,40) if r['partial'] else (60,75,85))
 board.save(O/(group+'_切图检查.png'))
psd=PSDImage.new('RGB',(1254,1254),color=(0,0,0));base=PixelLayer.frompil(BG,psd,name='00_背景图2_原样完整保留_禁止修改')
foreground=Group.new(psd,'20_图1新增物件_原尺寸原位置');groups={}
for r in rows:
 group=groups.get(r['group'])
 if group is None:group=Group.new(foreground,r['group']);groups[r['group']]=group
 PixelLayer.frompil(r['image'],group,name=f'{r["index"]:03d}_{r["name"]}'+('__可见部分_待补全' if r['partial'] else ''),left=r['box'][0],top=r['box'][1])
reference=Group.new(psd,'99_原始堆叠图对照_默认隐藏');reference.visible=False;PixelLayer.frompil(S,reference,name='参考图1_原始堆叠图_不作切片')
for l in psd.descendants():l.name=l.name
path=O/'Level003_直播客厅_原图裁切分层.psd';psd.save(path);opened=PSDImage.open(path);opened.composite(ignore_preview=True).convert('RGB').save(O/'PSD默认拼合预览.png')
for group in opened:
 if group.name.startswith(('20_','99_')):group.visible=False
empty=opened.composite(ignore_preview=True).convert('RGB');assert np.array_equal(np.array(empty),np.array(BG)),'background pixels changed';empty.save(O/'关闭物件后的背景_校验.png')
manifest=dict(canvas=[1254,1254],sourceForeground='参考图1_堆叠.png',background='参考图2_背景_原样.png',sourceCoordinateMode='native-no-resize',backgroundUnmodified=True,hiddenPartsReconstructed=False,rows=[{k:v for k,v in r.items() if k!='image'} for r in rows]);(O/'图层坐标与切图清单.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
with (O/'图层坐标清单.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f);w.writerow(['ID','名称','分类','X','Y','宽','高','仅可见部分待补全','PNG'])
 for r in rows:w.writerow([r['id'],r['name'],r['group'],*r['box'],r['partial'],r['png']])
partials=[r for r in rows if r['partial']];(O/'原图遮挡待补全清单.md').write_text('以下仅为原图可见部分，未重绘不可见表面，不能作为完整独立对象使用：\n\n'+'\n'.join(f'- {r["index"]:03d} {r["name"]}' for r in partials)+'\n',encoding='utf-8')
(O/'交付说明.md').write_text('第三关直播客厅：原图裁切PSD\n\n背景使用参考图2，保持1254×1254原始尺寸与像素，不补绘、不调色、不缩放。\n参考图1中新增物件按原位置导出透明PNG，并拼入PSD。两图共有的家具、电视、手机脚架等不另切。\n原图被遮挡的部分没有生成或重绘，图层名称明确标记“可见部分_待补全”，清单单独列出。\n部分工具以一组作为切图对象；泡面和筷子合为一个对象。\n本次仅交付PSD和PNG，不修改第三关运行资产、预设或剧情配置。\n',encoding='utf-8')
check=dict(passed=True,canvas=[1254,1254],layers=len(rows),partialLayers=len(partials),backgroundRGBExactlyMatchesReference2=True,foregroundVisibleRGBExactlyMatchesReference1=True,foregroundResized=False,backgroundSHA256=hashlib.sha256((O/'参考图2_背景_原样.png').read_bytes()).hexdigest(),psd=path.relative_to(R).as_posix());(O/'原图裁切校验.json').write_text(json.dumps(check,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps(check,ensure_ascii=True),flush=True)
