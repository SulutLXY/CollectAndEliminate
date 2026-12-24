"""Stage a fixed-cell repaint atlas, then slice approved output into existing textures."""
from pathlib import Path
import json,shutil,hashlib,sys
import numpy as np
import cv2
from PIL import Image,ImageDraw,ImageFont
from asset_locations import resolve_ui_asset
from compress_ui_images import save_runtime_image
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'outputs/UI_结算重绘图集_v2'
BASE=ROOT/'assets/bundles/Main_UI/ui-settlement/textures'
CELLS=[
 ('hero_success',(32,32,480,640),'success/hero_success.png'),
 ('hero_failure',(544,32,480,640),'failure/hero_failure.png'),
 ('glow_success',(1056,32,448,448),'success/glow_success.png'),
 ('glow_failure',(1568,32,448,448),'failure/glow_failure.png'),
 ('gold_star',(1088,520,152,152),'success/star_success_1.png'),
 ('gray_star',(1320,520,152,152),'failure/star_failure_1.png'),
 ('coin',(1552,520,152,152),'success/coin_reward.png'),
 ('time_rule',(1740,560,264,72),'success/time_rule_0.png'),
 ('stage_banner',(32,744,820,144),'success/stage_banner.png'),
 ('result_banner',(930,736,1086,280),'success/result_banner_success.png'),
 ('failure_tag',(32,924,600,144),'failure/failure_reason_tag.png'),
 ('reward_panel',(32,1120,980,400),'failure/reward_panel_blank.png'),
 ('red_button',(1056,1100,960,168),'success/button_next_blank.png'),
 ('blue_button_wide',(1056,1320,960,168),'failure/button_home_blank.png'),
 ('blue_button_small',(1056,1560,448,144),'success/button_home_blank.png'),
]
ALIASES={
 'gold_star':['success/star_success_1.png','success/star_success_2.png'],
 'gray_star':['failure/star_failure_1.png','failure/star_failure_2.png'],
 'time_rule':['success/time_rule_0.png','success/time_rule_1.png'],
 'red_button':['success/button_next_blank.png','failure/button_retry_blank.png'],
 'blue_button_small':['success/button_home_blank.png','success/button_replay_blank.png'],
}
def save_json(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def stage():
 OUT.mkdir(parents=True,exist_ok=True);atlas=Image.new('RGBA',(2048,1792));rows=[]
 for name,box,file in CELLS:
  im=Image.open(resolve_ui_asset(BASE/file)).convert('RGBA');im=im.crop(im.getchannel('A').getbbox())
  x,y,w,h=box;im.thumbnail((w-48,h-40),Image.Resampling.LANCZOS)
  pos=(x+(w-im.width)//2,y+(h-im.height)//2);atlas.alpha_composite(im,pos)
  targets=[]
  for f in ALIASES.get(name,[file]):
   path=resolve_ui_asset(BASE/f)
   if not path.exists():continue
   targets.append({'file':f,'size':list(Image.open(path).size),'uuid':json.loads(Path(str(path)+'.meta').read_text(encoding='utf-8'))['uuid']})
  rows.append({'name':name,'cell':list(box),'source':file,'targets':targets})
 atlas.save(OUT/'素材图集_重绘前.png');save_json(OUT/'图集坐标.json',{'canvas':[2048,1792],'cells':rows})
 board=Image.new('RGB',atlas.size,(44,48,56));board.paste(atlas,(0,0),atlas);d=ImageDraw.Draw(board);font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',18)
 for i,row in enumerate(rows):
  x,y,w,h=row['cell'];d.rectangle((x,y,x+w,y+h),outline=(120,125,135),width=1);d.text((x+4,y+2),str(i+1)+' '+row['name'],font=font,fill=(230,230,230))
 board.save(OUT/'素材图集_编号对照.jpg',quality=95)
 print(OUT)
REPAINT_BOXES={
 'hero_success':(57,62,241,336),'hero_failure':(390,62,246,336),
 'gold_star':(727,353,76,75),'gray_star':(876,353,76,75),
 'coin':(1028,352,82,79),'time_rule':(1193,388,63,7),
 'stage_banner':(55,508,504,55),'result_banner':(707,511,584,132),
 'failure_tag':(94,627,194,51),'reward_panel':(62,768,558,224),
 'red_button':(722,732,556,90),'blue_button_wide':(722,884,556,79),
 'blue_button_small':(701,1036,249,74),
}
def isolated(image,box):
 x,y,w,h=box;x0=max(0,x-6);y0=max(0,y-6)
 im=image.crop((x0,y0,min(image.width,x+w+6),min(image.height,y+h+6))).convert('RGBA')
 a=np.array(im);n,l,stats,_=cv2.connectedComponentsWithStats(np.uint8(a[:,:,3]>60))
 assert n>1,box
 main=1+int(np.argmax(stats[1:,cv2.CC_STAT_AREA]));keep=cv2.dilate(np.uint8(l==main),np.ones((9,9),np.uint8))
 a[:,:,3][keep==0]=0;a[:,:,3][a[:,:,3]<4]=0
 # Extend opaque edge RGB through the antialias band to remove generated matte
 # colors without turning transparent character corners into opaque rectangles.
 opaque=a[:,:,3]>=192
 if opaque.any():
  distance,labels=cv2.distanceTransformWithLabels(np.uint8(~opaque),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL)
  edge=(a[:,:,3]>0)&(~opaque)&(distance<=4)
  colors=a[:,:,:3][opaque];nearest=colors[np.maximum(0,labels-1)]
  a[:,:,:3][edge]=nearest[edge]
 im=Image.fromarray(a);return im.crop(im.getchannel('A').getbbox())
def soft_glow(source,index):
 side=min(source.height,source.width//2);left=index*(source.width//2)
 im=source.crop((left,0,left+side,side)).convert('RGBA');a=np.array(im).astype(float)
 yy,xx=np.mgrid[:side,:side];r=np.sqrt(((xx-side/2)/(side*.48))**2+((yy-side/2)/(side*.48))**2)
 fade=np.maximum(0,1-r*r)**1.6
 # Keep the repainted beams/arc while giving the cutout a gradual alpha falloff.
 color=np.array([218,173,83] if index==0 else [113,150,184],float)
 lum=a[:,:,:3].mean(2);detail=np.clip(lum/220,.6,1.12)
 a[:,:,:3]=np.clip(color[None,None,:]*detail[:,:,None],0,255)
 a[:,:,3]=a[:,:,3]*fade*.38;a[:,:,3][a[:,:,3]<2]=0
 return Image.fromarray(a.astype('uint8'))
def apply():
 data=json.loads((OUT/'图集坐标.json').read_text(encoding='utf-8'))
 paint=Image.open(OUT/'素材图集_重绘输出.png').convert('RGBA')
 assert paint.size==(1341,1173),'Re-inspect new repaint before changing slice coordinates'
 glows=Image.open(OUT/'柔和光效_重绘输出.png').convert('RGBA')
 art={k:isolated(paint,v) for k,v in REPAINT_BOXES.items()}
 art.update(glow_success=soft_glow(glows,0),glow_failure=soft_glow(glows,1))
 backup=ROOT/'.tmp/settlement-redraw-v2';backup.mkdir(parents=True,exist_ok=True)
 final=Image.new('RGBA',tuple(data['canvas']));report=[]
 for row in data['cells']:
  im=art[row['name']];dest=OUT/'裁切PNG'/(row['name']+'.png');dest.parent.mkdir(exist_ok=True);im.save(dest)
  x,y,w,h=row['cell'];thumb=im.copy();thumb.thumbnail((w-48,h-40),Image.Resampling.LANCZOS);final.alpha_composite(thumb,(x+(w-thumb.width)//2,y+(h-thumb.height)//2))
  for target in row['targets']:
   p=resolve_ui_asset(BASE/target['file']);meta=Path(str(p)+'.meta');before_meta=meta.read_bytes()
   assert json.loads(before_meta)['uuid']==target['uuid']
   b=backup/target['file'];b.parent.mkdir(parents=True,exist_ok=True)
   if not b.exists():shutil.copy2(p,b);shutil.copy2(meta,Path(str(b)+'.meta'))
   size=tuple(target['size']);canvas=Image.new('RGBA',size);cut=im.copy()
   scale=min(max(1,size[0]-2)/cut.width,max(1,size[1]-2)/cut.height)
   cut=cut.resize((max(1,round(cut.width*scale)),max(1,round(cut.height*scale))),Image.Resampling.LANCZOS)
   canvas.alpha_composite(cut,((size[0]-cut.width)//2,(size[1]-cut.height)//2))
   save_runtime_image(canvas,p);assert meta.read_bytes()==before_meta
   assert Image.open(p).size==size
   report.append({'asset':p.relative_to(ROOT).as_posix(),'cell':row['name'],'size':list(size),'uuidPreserved':True,'alpha':list(canvas.getchannel('A').getextrema()),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
 final.save(OUT/'素材图集_修复完成.png')
 save_json(OUT/'裁切替换报告.json',{'assets':report,'count':len(report),'prefabChanged':False,'edgeDefringed':True,'backup':str(backup.relative_to(ROOT)),'sourceAtlasSize':list(paint.size),'atlasCanvas':data['canvas']})
 print('Replaced',len(report),'textures; UUIDs, texture dimensions and prefab bindings unchanged.')
if __name__=='__main__':
 if '--apply' in sys.argv:apply()
 else:stage()
