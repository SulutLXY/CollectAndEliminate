"""Repaint contaminated silhouette bands, preserving registered source interiors.

Unlike v6, a source-coloured background pixel is not kept just because it is
inside an approximate polygon. The edited clean silhouette and edge paint are
used explicitly; original RGB is retained only in the uncontaminated interior.
"""
from pathlib import Path
import json,math,shutil
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[1];O=R/'outputs/新仓库_预设净边修复_20261218';V6=R/'outputs/新仓库_逐件修复_20261218';B=R/'assets/bundles/LevelPart/level-warehouse'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
backup=O/'替换前快照';backup.mkdir(exist_ok=True)
if not (backup/'warehouse-import.json').exists():
 shutil.copytree(B,backup/'level-warehouse',dirs_exist_ok=True)
 shutil.copy2(R/'docs/generated/warehouse-import.json',backup/'warehouse-import.json');shutil.copy2(R/'configs/art/warehouse-sprite-revision.json',backup/'revision.json')
 for rel in ['configs/levels/warehouse-collection.json','configs/art/warehouse-shared-assets.json','configs/campaigns/human-unclaimed-v2/assets.json']:
  dest=backup/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(R/rel,dest)
report=read(backup/'warehouse-import.json');assets={a['assetKey']:a for a in report['assets']};rows={int(r['id'][-3:]):r for r in report['layers'] if r['role']=='item'}
old_repairs={int(p['id'][-3:]):p for p in read(V6/'逐件修复清单.json')['items']};source=np.array(Image.open(R/'outputs/新仓库_双图对照切图_20261217/参考图1_堆满.png').convert('RGB'))
old_reg={int(p['id'][-3:]):p for p in read(V6/'逐件修复清单.json')['registration']};candidates={};registrations=[]
def clean_generated(im):
 a=np.array(im.convert('RGBA'));alpha=a[:,:,3];n,labels,stats,_=cv2.connectedComponentsWithStats(np.uint8(alpha>232));assert n>1
 main=1+np.argmax(stats[1:,cv2.CC_STAT_AREA]);keep=cv2.dilate(np.uint8(labels==main),np.ones((3,3),np.uint8))
 a[:,:,3]=(np.clip((alpha.astype(float)-220)/28,0,1)*255).astype(np.uint8)*keep;a[a[:,:,3]==0]=0
 return a
for kind in ['glove','key','marker']:
 base=O if kind=='marker' else V6
 layout=read(O/'笔格位.json') if kind=='marker' else read(V6/(kind+'_格位.json'))
 gen=Image.open(O/'十五支笔_净边输出.png' if kind=='marker' else V6/(kind+'_修复候选.png')).convert('RGBA');gen=gen.resize((1600,1600 if kind=='marker' else 1200 if kind=='glove' else 800),Image.Resampling.LANCZOS)
 target=Image.open(O/'十五支笔_净边输入.png' if kind=='marker' else V6/(kind+'_修复输入.png')).convert('RGBA');sift=cv2.SIFT_create(nfeatures=1500)
 for p in layout:
  num=int(p['id'][-3:]);cell=p['cell'];cx=cell%4*400;cy=cell//4*400;g=clean_generated(gen.crop((cx,cy,cx+400,cy+400)));matrix=np.float64([[1,0,0],[0,1,0]]);matches=0
  if num in old_reg:matrix=np.array(old_reg[num]['matrix']);matches=old_reg[num]['matches']
  else:
   src=np.array(target.crop((cx,cy,cx+400,cy+400)));k1,d1=sift.detectAndCompute(cv2.cvtColor(src[:,:,:3],cv2.COLOR_RGB2GRAY),np.uint8(src[:,:,3]>150)*255);k2,d2=sift.detectAndCompute(cv2.cvtColor(g[:,:,:3],cv2.COLOR_RGB2GRAY),g[:,:,3]);good=[]
   if d1 is not None and d2 is not None:
    good=[m for m,n in cv2.BFMatcher().knnMatch(d2,d1,k=2) if m.distance<.8*n.distance];matches=len(good)
   if len(good)>=4:
    cand,ins=cv2.estimateAffinePartial2D(np.float32([k2[m.queryIdx].pt for m in good]),np.float32([k1[m.trainIdx].pt for m in good]),method=cv2.RANSAC,ransacReprojThreshold=3)
    if cand is not None and ins.sum()>=4 and .85<math.hypot(cand[0,0],cand[1,0])<1.18 and abs(math.degrees(math.atan2(cand[1,0],cand[0,0])))<7:matrix=cand
  row=rows[num];x,y,w,h=map(round,row['box']);box=[x-6,y-6,w+12,h+12];px,py,_,_=p['box'];sx=(p.get('displaySize') or [p['size'][0]*3,p['size'][1]*3])[0]/p['size'][0];sy=(p.get('displaySize') or [p['size'][0]*3,p['size'][1]*3])[1]/p['size'][1]
  m=matrix.copy();m[0,:]/=sx;m[1,:]/=sy;m[0,2]+=px-box[0]-(p['offset'][0]-cx)/sx;m[1,2]+=py-box[1]-(p['offset'][1]-cy)/sy
  candidates[num]=cv2.warpAffine(g,m,(box[2],box[3]),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT)
  registrations.append(dict(id=row['id'],matches=matches,candidateToOriginal=matrix.tolist()))
items=[]
for num in range(32,74):
 if num not in old_repairs:continue
 row=rows[num];old=np.array(Image.open(backup/'level-warehouse'/(assets[row['assetKey']]['path']+'.png')).convert('RGBA'));x,y,w,h=map(round,row['box'])
 if num in [47,48]:
  z=old;mask=np.array(Image.open(R/old_repairs[num]['supplementMask']));box=[x,y,w,h]
 else:
  box=[x-6,y-6,w+12,h+12];z=candidates[num].copy();canvas=np.zeros_like(z);canvas[6:6+h,6:6+w]=old
  eq=np.all(canvas[:,:,:3]==source[box[1]:box[1]+box[3],box[0]:box[0]+box[2]],axis=2)
  valid=np.uint8((canvas[:,:,3]>180)&(z[:,:,3]>220)&eq);dist=cv2.distanceTransform(valid,cv2.DIST_L2,3)
  weight=np.clip((dist-1)/1.8,0,1);z[:,:,:3]=np.round(canvas[:,:,:3]*weight[:,:,None]+z[:,:,:3]*(1-weight[:,:,None])).astype(np.uint8)
  mask=np.uint8((z[:,:,3]>0)&(weight<1))*255
 # Disconnected one-pixel dirt is never a separate prop. Keep meaningful thin
 # components (rings and clips) and drop only isolated tiny alpha components.
 n,labels,stats,_=cv2.connectedComponentsWithStats(np.uint8(z[:,:,3]>0))
 for label in range(1,n):
  if stats[label,cv2.CC_STAT_AREA]<=3:z[labels==label]=0;mask[labels==label]=0
 z[z[:,:,3]<16]=0;mask[z[:,:,3]==0]=0
 dest=O/'修净PNG'/f'{num:03d}.png';dest.parent.mkdir(exist_ok=True);Image.fromarray(z).save(dest);mp=dest.with_name(f'{num:03d}_补绘掩码.png');Image.fromarray(mask).save(mp)
 locked=(z[:,:,3]>0)&(mask==0);assert locked.any(),('missing preserved interior',num)
 assert np.array_equal(z[:,:,:3][locked],source[box[1]:box[1]+box[3],box[0]:box[0]+box[2]][locked]),num
 items.append(dict(id=row['id'],name=row['name'],kind=row['kind'],assetKey=row['assetKey'],box=box,originalBox=old_repairs[num]['originalBox'],png=dest.relative_to(R).as_posix(),supplementMask=mp.relative_to(R).as_posix(),supplementPixels=int(np.count_nonzero(mask)),originalVisiblePixels=int(locked.sum()),edgeRepaint=num not in [47,48]))
write(O/'逐件修复清单.json',dict(items=items,registrations=registrations,method='registered clean silhouette + repainted contour band + unchanged source interior'))
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',16)
for kind in ['glove','key','marker']:
 group=[p for p in items if p['kind']==kind];board=Image.new('RGB',(1600,math.ceil(len(group)/4)*320),(245,245,245));d=ImageDraw.Draw(board)
 for j,p in enumerate(group):
  im=Image.open(R/p['png']);s=min(3,350/im.width,260/im.height);im=im.resize((round(im.width*s),round(im.height*s)),Image.Resampling.NEAREST);xx=j%4*400;yy=j//4*320;board.paste(im,(xx+(400-im.width)//2,yy+(280-im.height)//2),im);d.text((xx+5,yy+290),p['name'],font=font,fill=(20,20,20))
 board.save(O/(kind+'_白底净边检查.png'))
print('Staged',len(items),'complete silhouette assets; preview required before install.')
