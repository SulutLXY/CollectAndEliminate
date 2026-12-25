"""Cut complete generated atlas sprites and produce before/after review boards."""
from pathlib import Path
import json,math,hashlib
import numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[1];O=R/'outputs/Level002_新版餐厅_全道具重绘'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
plan=read(O/'重绘分组.json');old=read(O/'替换前快照/docs/generated/restaurant-import.json');assets={a['assetKey']:a for a in old['assets']};font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',15);items=[];issues=[]
for batch,j in plan['jobs'].items():
 path=O/(batch+'_完整重绘.png')
 if not path.exists():issues.append(dict(batch=batch,issue='generation-pending'));continue
 atlas=Image.open(path).convert('RGBA');a=np.array(atlas);alpha=a[:,:,3];assert alpha.min()==0,(batch,'opaque atlas');n,labels,stats,centers=cv2.connectedComponentsWithStats(np.uint8(alpha>180),8);cw,ch=atlas.width/j['columns'],atlas.height/j['rows'];assigned={i:[] for i in range(j['columns']*j['rows'])}
 for label in range(1,n):
  if stats[label,cv2.CC_STAT_AREA]<10:continue
  cx,cy=centers[label];cell=min(j['rows']-1,int(cy/ch))*j['columns']+min(j['columns']-1,int(cx/cw));assigned[cell].append(label)
 for empty in range(j['count'],j['columns']*j['rows']):
  if sum(stats[v,cv2.CC_STAT_AREA] for v in assigned[empty])>250:issues.append(dict(batch=batch,issue='unexpected-object-in-empty-cell',cell=empty))
 board=Image.new('RGB',(1500,math.ceil(j['count']/3)*310),(230,235,239));draw=ImageDraw.Draw(board)
 for slot in j['slots']:
  ll=assigned[slot['cell']]
  if not ll:issues.append(dict(batch=batch,index=slot['index'],issue='empty-cell'));continue
  maxarea=max(stats[v,cv2.CC_STAT_AREA] for v in ll);mask=np.zeros(alpha.shape,np.uint8)
  for label in ll:
   if stats[label,cv2.CC_STAT_AREA]>=max(12,maxarea*.0015):mask[labels==label]=1
  contours,_=cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
  for c in contours:cv2.drawContours(mask,[c],-1,1,-1)
  mask=cv2.dilate(mask,np.ones((5,5),np.uint8));arr=a.copy();arr[:,:,3][mask==0]=0;arr[:,:,3][arr[:,:,3]<12]=0;arr[arr[:,:,3]==0]=0;im=Image.fromarray(arr);bb=im.getchannel('A').getbbox();assert bb
  if min(bb[0],bb[1],atlas.width-bb[2],atlas.height-bb[3])<3:issues.append(dict(batch=batch,index=slot['index'],issue='clipped-atlas-edge',box=list(bb)))
  im=im.crop(bb);im.thumbnail((504,504),Image.Resampling.LANCZOS);pad=Image.new('RGBA',(im.width+8,im.height+8));pad.alpha_composite(im,(4,4));im=pad
  pathout=O/'完整对象PNG'/slot['kind']/f'{slot["index"]:03d}.png';pathout.parent.mkdir(parents=True,exist_ok=True);im.save(pathout,optimize=True)
  items.append(dict(**slot,newAssetKey=f'props/{slot["kind"]}/complete-v2/{slot["index"]:03d}',png=pathout.relative_to(R).as_posix(),atlas=path.relative_to(R).as_posix(),atlasSHA256=hashlib.sha256(path.read_bytes()).hexdigest(),atlasCrop=list(bb),pixelSize=list(im.size),originalPixelsPasted=0))
  oldim=Image.open(O/'替换前快照/level-restaurant'/(assets[slot['assetKey']]['path']+'.png')).convert('RGBA');x=slot['cell']%3*500;y=slot['cell']//3*310
  for k,part in enumerate([oldim,im]):
   part=part.copy();s=min(230/part.width,245/part.height);part=part.resize((max(1,round(part.width*s)),max(1,round(part.height*s))),Image.Resampling.LANCZOS);board.paste(part,(x+k*250+(250-part.width)//2,y+(250-part.height)//2),part)
  draw.text((x+6,y+260),f'{slot["index"]:03d} '+slot['name'],font=font,fill=(20,30,40));draw.text((x+6,y+284),'左：旧切片     右：完整重绘',font=font,fill=(65,80,90))
 board.save(O/(batch+'_前后对照.png'))
(O/'完整对象切图清单.json').write_text(json.dumps(dict(items=items,issues=issues),ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print('Sliced',len(items),'/84; issues',json.dumps(issues),flush=True)
