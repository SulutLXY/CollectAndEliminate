"""Stage per-item native cutout repairs; no runtime mutation here."""
from pathlib import Path
import json,runpy,math
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[1];O=R/'outputs/新仓库_逐件修复_20261218';B=R/'assets/bundles/LevelPart/level-warehouse'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
defs=runpy.run_path(str(R/'tools/warehouse-repair-outlines.py'));baseline=O/'导入前备份';report=read(baseline/'docs/generated/warehouse-import.json' if baseline.exists() else R/'docs/generated/warehouse-import.json');assets={a['assetKey']:a for a in report['assets']}
INPUT_B=baseline/'level-warehouse' if baseline.exists() else B
source=Image.open(R/'outputs/新仓库_双图对照切图_20261217/参考图1_堆满.png').convert('RGBA');results=[]
def polygon(size,points):
 m=Image.new('L',(size[0]*4,size[1]*4));ImageDraw.Draw(m).polygon([(round(x*4),round(y*4)) for x,y in points],fill=255);return np.array(m.resize(size,Image.Resampling.LANCZOS))
def main_component(alpha):
 n,labels,stats,_=cv2.connectedComponentsWithStats(np.uint8(alpha>130));keep=1+np.argmax(stats[1:,cv2.CC_STAT_AREA]);return np.uint8(labels==keep)*255

# Register the edited clean outline to the native image, only using a similarity
# transform on the candidate. Original pixels are never transformed.
registration=[];candidates={}
for kind in ['key','glove']:
 layout=read(O/(kind+'_格位.json'));board=Image.open(O/(kind+'_修复输入.png')).convert('RGBA');gen=Image.open(O/(kind+'_修复候选.png')).convert('RGBA').resize(board.size,Image.Resampling.LANCZOS)
 sift=cv2.SIFT_create(nfeatures=1000)
 for p in layout:
  cell=p['cell'];ox=cell%4*400;oy=cell//4*400;src=np.array(board.crop((ox,oy,ox+400,oy+400)));g=np.array(gen.crop((ox,oy,ox+400,oy+400)));g[:,:,3]=main_component(g[:,:,3])
  k1,d1=sift.detectAndCompute(cv2.cvtColor(src[:,:,:3],cv2.COLOR_RGB2GRAY),np.uint8(src[:,:,3]>100)*255);k2,d2=sift.detectAndCompute(cv2.cvtColor(g[:,:,:3],cv2.COLOR_RGB2GRAY),g[:,:,3]);good=[];matrix=np.float64([[1,0,0],[0,1,0]])
  if d1 is not None and d2 is not None:
   matches=cv2.BFMatcher().knnMatch(d2,d1,k=2);good=[m for m,n in matches if m.distance<.78*n.distance]
   if len(good)>=4:
    candidate,ins=cv2.estimateAffinePartial2D(np.float32([k2[m.queryIdx].pt for m in good]),np.float32([k1[m.trainIdx].pt for m in good]),method=cv2.RANSAC,ransacReprojThreshold=4)
    if candidate is not None:
     scale=math.hypot(candidate[0,0],candidate[1,0]);ang=math.degrees(math.atan2(candidate[1,0],candidate[0,0]))
     if .85<scale<1.18 and abs(ang)<8 and ins.sum()>=4:matrix=candidate
  sx,sy=p['displaySize'][0]/p['size'][0],p['displaySize'][1]/p['size'][1];m=matrix.copy();m[0,:]/=sx;m[1,:]/=sy;m[0,2]+=-(p['offset'][0]-ox)/sx+8;m[1,2]+=-(p['offset'][1]-oy)/sy+8
  candidate=cv2.warpAffine(g,m,(p['size'][0]+16,p['size'][1]+16),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT);candidates[int(p['id'][-3:])]=candidate
  registration.append(dict(id=p['id'],matches=len(good),matrix=matrix.tolist()))

for row in report['layers']:
 if row['kind'] not in ['key','glove','marker']:continue
 num=int(row['id'][-3:]);x,y,w,h=map(round,row['box']);old=np.array(Image.open(INPUT_B/(assets[row['assetKey']]['path']+'.png')).convert('RGBA'));supplement=None
 if num in defs['OUTLINES']:
  h+=defs['EXTEND_HEIGHT'].get(num,0);im=source.crop((x,y,x+w,y+h));alpha=polygon((w,h),defs['OUTLINES'][num]);alpha[alpha<48]=0;im.putalpha(Image.fromarray(alpha));z=np.array(im)
 else:z=old.copy()
 if row['kind']=='glove':
  c=candidates[num];ca=cv2.dilate(np.uint8(c[:,:,3]>130),np.ones((3,3),np.uint8));old_a=np.zeros((h,w),np.uint8);old_a[:old.shape[0],:]=old[:,:,3]
  # The old cutout contains the exact finger silhouettes but attached scenery;
  # use the registered repair solely as a matte, retaining source RGB everywhere.
  matte=np.zeros((h,w),np.uint8);sl=ca[8:8+h,8:8+w];matte[:sl.shape[0],:sl.shape[1]]=sl
  z[:,:,3]*=matte
  if num==59:
   # The carton hid part of the left black finger and the shelf hid the cuff.
   # Complete those areas using the registered edit, not cardboard source RGB.
   patch=c[8:8+h,8:8+w].copy();yy,xx=np.indices((h,w))
   safe=np.uint8((z[:,:,3]>180)&(patch[:,:,3]>180)&(yy>=40)&(~((xx<28)&(yy>73))))
   weight=np.clip(cv2.distanceTransform(safe,cv2.DIST_L2,3)/3,0,1)
   patch[:,:,:3]=np.round(z[:,:,:3]*weight[:,:,None]+patch[:,:,:3]*(1-weight[:,:,None])).astype(np.uint8)
   c[8:8+h,8:8+w]=patch;full_weight=np.zeros(c.shape[:2],np.float32);full_weight[8:8+h,8:8+w]=weight
   z=c;supplement=np.uint8((z[:,:,3]>0)&(full_weight<1))*255;x-=8;y-=8;w+=16;h+=16
 if row['kind']=='key':
  # Candidate matte removes large foreign surfaces. A one-pixel allowance keeps
  # thin original teeth and antialiased metal rims rather than replacing keys.
  c=candidates[num];ca=cv2.dilate(np.uint8(c[:,:,3]>130),np.ones((3,3),np.uint8));z[:,:,3]*=ca[8:8+h,8:8+w]
  # Complete interrupted rings only; retain original key/fob/rope illustrations.
  if num in [67,69,73]:
   cutoff={67:29,69:28,73:23}[num];ring=c[8:8+h,8:8+w].copy();ring[cutoff:,:,3]=0
   z[:cutoff,:,3]=0;fill=ring[:,:,3]>130;z[fill]=ring[fill];supplement=np.uint8(fill)*255
  if num==70:
   rgb=z[:,:,:3].astype(int);yy,xx=np.indices((h,w));foreign=(xx<34)&(yy>38)&((rgb[:,:,0]-rgb[:,:,2])>22);z[foreign,3]=0
  if num in [67,72]:
   rgb=z[:,:,:3].astype(int);yy,xx=np.indices((h,w));foreign=(rgb[:,:,2]>rgb[:,:,0]+8)&(rgb[:,:,2]>rgb[:,:,1]+3)
   region=((xx>48)&(yy>48)) if num==67 else ((xx<45)&(yy<39))
   z[foreign&region,3]=0
  if num==68:
   yy,xx=np.indices((h,w));z[((yy>71)&(xx<19))|((yy>94)&(xx<21)),3]=0
 if num in [47,48]:
  g=Image.open(O/'桌下残笔_补全输出.png').convert('RGBA');i=num-47;g=g.crop((round(i*g.width/2),0,round((i+1)*g.width/2),g.height));ga=np.array(g.getchannel('A'));ga=main_component(ga);g.putalpha(Image.fromarray(ga));bbox=g.getchannel('A').getbbox();g=g.crop(bbox)
  # Uniformly fit by the native long axis, never stretch x and y independently.
  factor=(w-3)/g.width;g=g.resize((round(g.width*factor),round(g.height*factor)),Image.Resampling.LANCZOS);nh=max(h,g.height+4);z=np.zeros((nh,w,4),np.uint8);gy=(nh-g.height)//2;gx=(w-g.width)//2;z[gy:gy+g.height,gx:gx+g.width]=np.array(g);h=nh;supplement=np.uint8(z[:,:,3]>0)*255
  # Preserve the intact middle stripe of the original barrel. Blue crate / the
  # other purple pen below 48 are excluded from this explicit protected stripe.
  visible=np.zeros((old.shape[0],w),np.uint8)
  poly=[(5,4),(23,10),(39,16),(46,18),(44,22),(24,16),(8,9)] if num==47 else [(11,5),(28,9),(39,13),(48,17),(46,19),(29,14),(13,9)]
  cv2.fillPoly(visible,[np.array(poly,np.int32)],255);take=(visible>0)&(old[:,:,3]>120)&(z[:old.shape[0],:,3]>128);z[:old.shape[0],:][take,:3]=old[take,:3];supplement[:old.shape[0],:][take]=0
 if num==51:
  # Only this exterior wedge is crate. Do not key blue globally: the shaded
  # knit itself contains blue pixels, which would punch holes through its fabric.
  wedge=polygon((w,h),[(0,28),(28,28),(35,41),(45,61),(0,61)]);z[wedge>180,3]=0
 if num==55:
  yy,xx=np.indices((h,w));table_rim=(xx<24)&(yy>30)&(z[:,:,:3].min(axis=2)>130);z[table_rim,3]=0
 if num==58:
  yy,xx=np.indices((h,w));rgb=z[:,:,:3].astype(int);cardboard=(yy>65)&(xx>95)&(rgb[:,:,0]>rgb[:,:,2]+20)&(rgb[:,:,0]>rgb[:,:,1]+10);z[cardboard,3]=0
 if supplement is None:supplement=np.zeros((h,w),np.uint8)
 # A transparent two-pixel safety border is added without rescaling any pixels.
 # Native source placement is preserved by moving only the canvas origin.
 z=np.pad(z,((2,2),(2,2),(0,0)));supplement=np.pad(supplement,((2,2),(2,2)));x-=2;y-=2;w+=4;h+=4
 im=Image.fromarray(z);dest=O/'最终PNG'/f'{num:03d}.png';dest.parent.mkdir(exist_ok=True);im.save(dest)
 Image.fromarray(supplement).save(dest.with_name(f'{num:03d}_补绘掩码.png'))
 results.append(dict(id=row['id'],name=row['name'],assetKey=row['assetKey'],kind=row['kind'],box=[x,y,w,h],originalBox=row['box'],png=dest.relative_to(R).as_posix(),supplementMask=dest.with_name(f'{num:03d}_补绘掩码.png').relative_to(R).as_posix(),supplementPixels=int(np.count_nonzero(supplement)),originalVisiblePixels=int(np.count_nonzero(z[:,:,3])-np.count_nonzero(supplement))))
(O/'逐件修复清单.json').write_text(json.dumps(dict(items=results,registration=registration),ensure_ascii=False,indent=2),encoding='utf-8')
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',16)
for kind in ['glove','key','marker']:
 rows=[r for r in results if r['kind']==kind];board=Image.new('RGB',(1600,math.ceil(len(rows)/4)*300),(80,80,80));d=ImageDraw.Draw(board)
 for j,r in enumerate(rows):
  im=Image.open(R/r['png']);s=min(3,350/im.width,250/im.height);up=im.resize((round(im.width*s),round(im.height*s)),Image.Resampling.NEAREST);px=j%4*400;py=j//4*300;board.paste(up,(px+(400-up.width)//2,py+(260-up.height)//2),up);d.text((px+8,py+275),r['name'],font=font,fill='white')
 board.save(O/(kind+'_最终逐件预览.png'))
print('Staged',len(results),'native cutouts; see per-item previews before installation.')
