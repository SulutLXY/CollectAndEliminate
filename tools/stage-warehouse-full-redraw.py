"""Slice the four wholly repainted atlases; never paste original pixels back."""
from pathlib import Path
import json,math,hashlib
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[1];O=R/'outputs/新仓库_四类整套重绘_20261218';BACK=O/'重绘前快照'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
report=read(BACK/'warehouse-import.json');assets={a['assetKey']:a for a in report['assets']};layout=read(O/'图集格位与原场景位置.json');rows={r['id']:r for r in report['layers']};items=[];atlases={}
def axis(alpha):
 yy,xx=np.where(alpha>100);cov=np.cov(np.stack([xx,yy]));_,vec=np.linalg.eigh(cov);return math.degrees(math.atan2(vec[1,-1],vec[0,-1]))%180
def extract(im):
 a=np.array(im.convert('RGBA'));rawalpha=a[:,:,3];n,labels,stats,_=cv2.connectedComponentsWithStats(np.uint8(rawalpha>232));assert n>1,'no opaque object in atlas cell'
 main=1+np.argmax(stats[1:,cv2.CC_STAT_AREA]);st=stats[main];assert st[cv2.CC_STAT_WIDTH]<im.width*.97 and st[cv2.CC_STAT_HEIGHT]<im.height*.97,'object clipped or opaque backdrop'
 keep=cv2.dilate(np.uint8(labels==main),np.ones((3,3),np.uint8));alpha=(np.clip((rawalpha.astype(float)-220)/28,0,1)*255).astype(np.uint8)*keep;alpha[alpha<16]=0
 a[:,:,3]=alpha;a[alpha==0]=0;box=Image.fromarray(alpha).getbbox();assert box
 return Image.fromarray(a).crop(box),box
for kind,grid in layout.items():
 sheet_path=O/(kind+'_整套重绘.png');sheet=Image.open(sheet_path).convert('RGBA');cols,nr=grid['columns'],grid['rows'];atlases[kind]=dict(file=sheet_path.relative_to(R).as_posix(),sha256=digest(sheet_path),size=list(sheet.size),columns=cols,rows=nr,count=grid['count'])
 for index in range(cols*nr):
  cx=index%cols;cy=index//cols;cell=[round(cx*sheet.width/cols),round(cy*sheet.height/nr),round((cx+1)*sheet.width/cols),round((cy+1)*sheet.height/nr)];tile=sheet.crop(cell)
  if index>=grid['count']:
   assert np.count_nonzero(np.array(tile)[:,:,3]>232)<80,('unexpected object in empty slot',kind,index);continue
  slot=grid['slots'][index];row=rows[slot['id']];im,local=extract(tile);assert max(im.size)<=512,('unexpected oversized atlas cell',kind,index)
  oldim=Image.open(BACK/'level-warehouse'/(assets[row['assetKey']]['path']+'.png')).convert('RGBA');oldbb=oldim.getchannel('A').getbbox();x,y,w,h=row['box'];old_w=(oldbb[2]-oldbb[0])*w/oldim.width;old_h=(oldbb[3]-oldbb[1])*h/oldim.height
  center=[x+(oldbb[0]+oldbb[2])/2*w/oldim.width,y+(oldbb[1]+oldbb[3])/2*h/oldim.height]
  correction=0.
  if kind=='marker':
   original_axis=axis(np.array(oldim)[:,:,3]);redrawn_axis=axis(np.array(im)[:,:,3]);delta=(original_axis-redrawn_axis+90)%180-90;assert abs(delta)<14,('redraw changed pen direction',slot['id'],delta);correction=-delta
  ang=math.radians(correction);bw=abs(im.width*math.cos(ang))+abs(im.height*math.sin(ang));bh=abs(im.width*math.sin(ang))+abs(im.height*math.cos(ang));factor=min(old_w/bw,old_h/bh)
  png=Image.new('RGBA',(im.width+6,im.height+6));png.alpha_composite(im,(3,3));nw,nh=png.width*factor,png.height*factor;box=[center[0]-nw/2,center[1]-nh/2,nw,nh]
  name='重绘_'+slot['id'][-3:]+'_'+row['name'];dest=O/'切图PNG'/kind/(name+'.png');dest.parent.mkdir(parents=True,exist_ok=True);png.save(dest)
  absolute=[cell[0]+local[0],cell[1]+local[1],cell[0]+local[2],cell[1]+local[3]]
  items.append(dict(id=slot['id'],name=row['name'],assetKey=row['assetKey'],kind=kind,cell=index,png=dest.relative_to(R).as_posix(),pngSHA256=digest(dest),atlas=sheet_path.relative_to(R).as_posix(),atlasCrop=absolute,padding=3,pixelSize=list(png.size),box=box,angle=correction,uniformPixelToScene=factor,originalVisualCenter=center,originalVisualSize=[old_w,old_h],originalNodeBox=row['box'],originalPixelsPasted=0))
assert len(items)==42 and set(p['kind'] for p in items)=={'glove','key','badge','marker'}
manifest=dict(mode='full-redraw-atlas',version='20261218-full-redraw-v8',originalPixelsPasted=0,atlases=atlases,items=items)
(O/'整套重绘切图清单.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',17)
for kind in layout:
 group=[p for p in items if p['kind']==kind];board=Image.new('RGB',(1600,math.ceil(len(group)/4)*340),(245,245,245));draw=ImageDraw.Draw(board)
 for j,p in enumerate(group):
  im=Image.open(R/p['png']);im.thumbnail((350,285),Image.Resampling.LANCZOS);x=j%4*400;y=j//4*340;board.paste(im,(x+(400-im.width)//2,y+(300-im.height)//2),im);draw.text((x+8,y+312),p['name'],font=font,fill=(20,20,20))
 board.save(O/(kind+'_重绘裁切检查.png'))
print('42 sprites fully redrawn and sliced from 4 atlases; zero original pixels pasted.')
