"""Extract complete generated objects using connected silhouettes, not blind cells."""
from pathlib import Path
import json,math,hashlib
import numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[1];O=R/'outputs/Level003_完整道具重绘'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
plan=read(O/'重绘分组与格位.json');manifest=[];issues=[]
def axis(im):
 yy,xx=np.where(np.array(im.getchannel('A'))>100);v=np.linalg.eigh(np.cov(np.stack([xx,yy])))[1][:,-1];return math.degrees(math.atan2(v[1],v[0]))%180
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',15)
for batch,job in plan['jobs'].items():
 path=O/(batch+'_完整重绘.png')
 if not path.exists():issues.append({'batch':batch,'issue':'generation-pending'});continue
 atlas=Image.open(path).convert('RGBA');arr=np.array(atlas);alpha=arr[:,:,3];assert alpha.min()==0,(batch,'no transparency');cw,ch=atlas.width/job['columns'],atlas.height/job['rows']
 n,labels,stats,centers=cv2.connectedComponentsWithStats(np.uint8(alpha>180),8);assigned={i:[] for i in range(job['columns']*job['rows'])}
 for label in range(1,n):
  if stats[label,cv2.CC_STAT_AREA]<10:continue
  cx,cy=centers[label];cell=min(job['rows']-1,int(cy/ch))*job['columns']+min(job['columns']-1,int(cx/cw));assigned[cell].append(label)
 for empty in range(job['count'],job['columns']*job['rows']):
  if sum(stats[v,cv2.CC_STAT_AREA] for v in assigned[empty])>250:issues.append({'batch':batch,'issue':'unexpected-object-in-blank-slot','cell':empty})
 board=Image.new('RGB',(1500,math.ceil(job['count']/3)*300),(226,231,235));d=ImageDraw.Draw(board)
 for slot in job['slots']:
  cell=slot['cell'];ll=assigned[cell]
  if not ll:issues.append({'batch':batch,'index':slot['index'],'issue':'empty-silhouette'});continue
  maximum=max(stats[v,cv2.CC_STAT_AREA] for v in ll);keep=np.zeros(alpha.shape,np.uint8)
  for label in ll:
   if stats[label,cv2.CC_STAT_AREA]>=max(12,maximum*.0015):keep[labels==label]=1
  # Protect semi-transparent interiors of glass/plastic while removing detached
  # edge specks. Keep the generator's original alpha, never fill actual holes.
  cs,_=cv2.findContours(keep,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
  for c in cs:cv2.drawContours(keep,[c],-1,1,-1)
  keep=cv2.dilate(keep,np.ones((5,5),np.uint8));a=arr.copy();a[:,:,3][keep==0]=0;a[:,:,3][a[:,:,3]<12]=0;a[a[:,:,3]==0]=0;im=Image.fromarray(a);bb=im.getchannel('A').getbbox()
  if not bb:issues.append({'batch':batch,'index':slot['index'],'issue':'empty-after-cleanup'});continue
  if min(bb[0],bb[1],atlas.width-bb[2],atlas.height-bb[3])<3:issues.append({'batch':batch,'index':slot['index'],'issue':'object-touches-atlas-edge','box':list(bb)})
  im=im.crop(bb);im.thumbnail((504,504),Image.Resampling.LANCZOS);pad=Image.new('RGBA',(im.width+8,im.height+8));pad.alpha_composite(im,(4,4));im=pad
  correction=0.;oldasset=O/'重绘前快照/level-livestream/textures'/slot['oldKind']
  oldreport=read(O/'重绘前快照/livestream-import.json');ref=next(a for a in oldreport['assets'] if a['assetKey']==slot['assetKey']);oldim=Image.open(O/'重绘前快照/level-livestream'/(ref['path']+'.png')).convert('RGBA')
  if slot['index'] in [6,34,73,81,86,88,116,117]:
   delta=(axis(oldim)-axis(im)+90)%180-90
   if abs(delta)>25:issues.append({'batch':batch,'index':slot['index'],'issue':'orientation-needs-review','axisDifference':delta})
   else:correction=-delta
  dest=O/'完整对象PNG'/job['kind']/f'{slot["index"]:03d}_{slot["name"]}.png';dest.parent.mkdir(parents=True,exist_ok=True);im.save(dest,optimize=True)
  manifest.append(dict(id=slot['id'],index=slot['index'],name=slot['name'],kind=job['kind'],oldAssetKey=slot['assetKey'],assetKey=f'props/{job["kind"]}/full-redraw/{slot["index"]:03d}_{slot["name"]}',png=dest.relative_to(R).as_posix(),atlas=path.relative_to(R).as_posix(),atlasSHA256=hashlib.sha256(path.read_bytes()).hexdigest(),atlasCrop=list(bb),pixelSize=list(im.size),rotationCorrection=correction,originalPixelsPasted=0))
  x=cell%3*500;y=cell//3*300
  for j,part in enumerate([oldim,im]):
   thumb=part.copy();s=min(225/thumb.width,235/thumb.height);thumb=thumb.resize((max(1,round(thumb.width*s)),max(1,round(thumb.height*s))),Image.Resampling.LANCZOS);board.paste(thumb,(x+j*250+(250-thumb.width)//2,y+(245-thumb.height)//2),thumb)
  d.text((x+8,y+254),f'{slot["index"]:03d} {slot["name"]}',font=font,fill=(25,25,25));d.text((x+8,y+275),'左：原切片      右：完整重绘',font=font,fill=(65,80,90))
 board.save(O/(batch+'_裁切前后检查.png'))
(O/'完整重绘切图清单.json').write_text(json.dumps(dict(mode='full-redraw-atlases',version='livestream-complete-v2',items=manifest,issues=issues),ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print('Sliced',len(manifest),'/119; issues:',json.dumps(issues,ensure_ascii=True),flush=True)
