"""Author redesigned Level002 PSD only; never mutate runtime bundles."""
from pathlib import Path
import sys,json,runpy,math,csv,hashlib,shutil
import numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[1];sys.path.append(str(R/'.tmp/ui_psd_libs'))
from psd_tools import PSDImage
from psd_tools.api.layers import Group,PixelLayer
O=R/'outputs/Level002_新版餐厅_双图分层PSD';O.mkdir(parents=True,exist_ok=True)
for name,src in [('参考图1_新版堆叠.png','codex-clipboard-68b03828-0050-4b8e-ac7d-db0c23da7f11.png'),('参考图2_新版背景_原样.png','codex-clipboard-f79cb576-7992-4f72-af41-32cbfc6c5463.png')]:
 if not (O/name).exists():shutil.copy2(Path('C:/Users/EDY/AppData/Local/Temp')/src,O/name)
S=Image.open(O/'参考图1_新版堆叠.png').convert('RGB');BG=Image.open(O/'参考图2_新版背景_原样.png').convert('RGB');assert S.size==BG.size==(1254,1254);source=np.array(S);rows=[];full=[]
plans=runpy.run_path(str(R/'tools/restaurant-v2-cut-plan.py'))['PLANS']
for i,p in enumerate(plans,1):
 mask=Image.new('L',(5016,5016));d=ImageDraw.Draw(mask);xy=lambda pts:[(round(x*4),round(y*4)) for x,y in pts];d.polygon(xy(p['points']),fill=255)
 for polygon in p.get('extraPolygons',[]):d.polygon(xy(polygon),fill=255)
 for hole in p['holes']:d.polygon(xy(hole),fill=0)
 a=np.array(mask.resize(S.size,Image.Resampling.LANCZOS));a[a<40]=0
 if i!=1:
  # Refine hand-authored outline bands against local image colors. Definite
  # foreground seeds exclude pixels already present in the paired background.
  bb=Image.fromarray(a).getbbox();x,y,xr,yb=bb;x=max(0,x-6);y=max(0,y-6);xr=min(1254,xr+6);yb=min(1254,yb+6)
  prior=a[y:yb,x:xr]>100;rgb=source[y:yb,x:xr];bg=np.array(BG)[y:yb,x:xr];diff=np.max(np.abs(rgb.astype(int)-bg.astype(int)),axis=2);dist=cv2.distanceTransform(np.uint8(prior),cv2.DIST_L2,3)
  if prior.sum()>120 and min(prior.shape)>10:
   gc=np.full(prior.shape,cv2.GC_PR_BGD,np.uint8);gc[prior]=cv2.GC_PR_FGD;outside=cv2.dilate(np.uint8(prior),np.ones((5,5),np.uint8))==0;gc[outside]=cv2.GC_BGD;gc[(dist>2)&(diff>28)]=cv2.GC_FGD;gc[0,:]=gc[-1,:]=cv2.GC_BGD;gc[:,0]=gc[:,-1]=cv2.GC_BGD
   if np.any(gc==cv2.GC_FGD):
    cv2.grabCut(rgb[:,:,::-1].copy(),gc,None,np.zeros((1,65)),np.zeros((1,65)),3,cv2.GC_INIT_WITH_MASK);keep=np.uint8((gc==cv2.GC_FGD)|(gc==cv2.GC_PR_FGD));keep=cv2.GaussianBlur(keep.astype(float),(3,3),.45);band=np.uint8(np.clip(keep*255,0,255));band[band<40]=0;a[y:yb,x:xr]=band
 if i==1:
  # Leaf gaps must stay transparent. Pot is solid; only foliage uses hue.
  rgb=source.astype(float);green=(rgb[:,:,1]>rgb[:,:,0]*.95)&(rgb[:,:,1]>rgb[:,:,2]*1.25);green=cv2.dilate(np.uint8(green),np.ones((3,3),np.uint8));pot=np.zeros(a.shape,np.uint8);cv2.fillPoly(pot,[np.array([[576,73],[591,65],[619,72],[628,86],[621,105],[610,113],[582,109]],np.int32)],1);a[(green==0)&(pot==0)]=0
 full.append(a);rows.append(dict(index=i,id=f'restaurant-v2-{i:03d}',name=p['name'],kind=p['kind'],partial=p['partial']))
coverage=np.zeros((1254,1254),np.uint8)
for i,r in enumerate(rows):
 a=full[i].copy();higher=np.maximum.reduce(full[i+1:]) if i+1<len(full) else np.zeros_like(a);removed=int(np.count_nonzero((a>0)&(higher>200)));a[higher>200]=0;r['partial']=r['partial'] or removed>12;bb=Image.fromarray(a).getbbox();assert bb,r['name'];x,y,xr,yb=bb;im=S.crop(bb).convert('RGBA');im.putalpha(Image.fromarray(a[y:yb,x:xr]));dest=O/'道具PNG'/r['kind']/f'{i+1:03d}_{r["name"]}.png';dest.parent.mkdir(parents=True,exist_ok=True);im.save(dest);r.update(box=[x,y,xr-x,yb-y],png=dest.relative_to(R).as_posix(),visiblePixels=int(np.count_nonzero(a)),overlapExcludedPixels=removed,image=im);coverage=np.maximum(coverage,a)
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',15)
for kind in dict.fromkeys(r['kind'] for r in rows):
 rr=[r for r in rows if r['kind']==kind];board=Image.new('RGB',(1400,math.ceil(len(rr)/5)*230),(235,238,242));d=ImageDraw.Draw(board)
 for j,r in enumerate(rr):
  im=r['image'].copy();im.thumbnail((258,184));x=j%5*280;y=j//5*230;board.paste(im,(x+(280-im.width)//2,y+(190-im.height)//2),im);d.text((x+5,y+192),f'{r["index"]:03d} {r["name"]}',font=font,fill=(20,30,40));d.text((x+5,y+211),'可见部分·待补全' if r['partial'] else '原图切片',font=font,fill=(140,65,45) if r['partial'] else (60,75,85))
 board.save(O/(kind+'_切图检查.png'))
p=PSDImage.new('RGB',S.size,color=(0,0,0));PixelLayer.frompil(BG,p,name='00_新版背景图2_原像素保留')
fg=Group.new(p,'20_新增物件_原尺寸原位置');groups={}
for r in rows:
 if r['kind'] not in groups:groups[r['kind']]=Group.new(fg,r['kind'])
 PixelLayer.frompil(r['image'],groups[r['kind']],name=f'{r["index"]:03d}_{r["name"]}'+('__可见部分_待补绘' if r['partial'] else ''),left=r['box'][0],top=r['box'][1])
reference=Group.new(p,'99_原图对照_默认隐藏');reference.visible=False;PixelLayer.frompil(S,reference,name='图1_新版堆叠图_仅供对照')
for l in p.descendants():l.name=l.name
path=O/'Level002_新版餐厅_原位切图.psd';p.save(path);opened=PSDImage.open(path);opened.composite(ignore_preview=True).convert('RGB').save(O/'PSD拼合预览.png')
for g in opened:
 if g.name.startswith(('20_','99_')):g.visible=False
assert np.array_equal(np.array(opened.composite(ignore_preview=True).convert('RGB')),np.array(BG))
for r in rows:
 x,y,w,h=r['box'];a=np.array(r['image']);on=a[:,:,3]>0;assert np.array_equal(a[:,:,:3][on],source[y:y+h,x:x+w][on])
manifest=dict(canvas=list(S.size),backgroundUnmodified=True,foregroundResized=False,foregroundRGBUnchanged=True,hiddenPartsReconstructed=False,sourceForeground='参考图1_新版堆叠.png',sourceBackground='参考图2_新版背景_原样.png',rows=[{k:v for k,v in r.items() if k!='image'} for r in rows]);(O/'图层坐标与切图清单.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
with (O/'图层坐标清单.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f);w.writerow(['ID','名称','分类','X','Y','宽','高','待补绘','PNG'])
 for r in rows:w.writerow([r['id'],r['name'],r['kind'],*r['box'],r['partial'],r['png']])
partial=[r for r in rows if r['partial']];(O/'遮挡待补绘清单.md').write_text('以下保留原图可见部分，未生成隐藏表面；不能当作完整独立道具使用。\n\n'+'\n'.join(f'- {r["index"]:03d} {r["name"]}' for r in partial)+'\n',encoding='utf-8')
(O/'交付说明.md').write_text(f'新版第二关餐厅切图\n\n原始尺寸1254×1254，不缩放。背景图2原像素保留。新增物件{len(rows)}层，按七类归纳，图层原位、PNG透明。被遮挡或与他物重叠的图层在名称与清单中标明待补绘。本次没有重绘、补全隐藏表面，也没有替换项目运行资产和预设。\n货架固定碗叠、调味盒、煮面炉、固定收银屏与打印机、固定调料和墙面厨具留在背景中。\nPSD附带默认隐藏的堆叠原图对照组。分类PNG和坐标CSV/JSON同时交付。\n',encoding='utf-8')
check=dict(passed=True,canvas=list(S.size),propLayers=len(rows),partialLayers=len(partial),categories={k:sum(r['kind']==k for r in rows) for k in groups},backgroundRGBExactlyRetained=True,foregroundVisibleRGBUnchanged=True,foregroundResized=False,projectRuntimeModified=False,psd=path.relative_to(R).as_posix(),sourceHashes={n:hashlib.sha256((O/n).read_bytes()).hexdigest() for n in ['参考图1_新版堆叠.png','参考图2_新版背景_原样.png']});(O/'PSD切图校验.json').write_text(json.dumps(check,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
diff=np.max(np.abs(source.astype(int)-np.array(BG).astype(int)),axis=2)>35;overlay=source.copy();overlay[(coverage>0)]=overlay[(coverage>0)]*.4+np.array([30,200,70])*.6;overlay[diff&(coverage==0)]=overlay[diff&(coverage==0)]*.5+np.array([230,20,30])*.5;Image.fromarray(overlay).save(O/'内部核对_绿色已切红色差异.png');print(json.dumps(check,ensure_ascii=True),flush=True)
