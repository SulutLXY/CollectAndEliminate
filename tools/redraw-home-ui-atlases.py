"""Stage and apply versioned, reference-based home UI repaints without changing UUIDs."""
from pathlib import Path
import json,hashlib,shutil,sys
import numpy as np
import cv2
from PIL import Image,ImageDraw,ImageFont
from asset_locations import legacy_ui_texture,ui_texture_dir
from compress_ui_images import save_runtime_image
ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'assets/bundles/Main_UI'
OUT=ROOT/'outputs/UI_主页关联页面重绘_v3'
BACK=ROOT/'.tmp/home-ui-redraw-v3'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def meta_fingerprint(data,new=False):
 value=json.loads(json.dumps(data));value.get('userData',{}).pop('hasAlpha',None)
 # Artists may adjust nine-slice borders while retaining the same raw texture.
 for name in ('borderTop','borderBottom','borderLeft','borderRight'):value.get('subMetas',{}).get('f9941',{}).get('userData',{}).pop(name,None)
 if new:value.get('subMetas',{}).get('f9941',{}).get('userData',{}).pop('vertices',None)
 return hashlib.sha256(json.dumps(value,sort_keys=True).encode()).hexdigest()
def source(module,index):
 return legacy_ui_texture(module,index)
def item(name,module,index,*aliases,kind='sprite'):
 return {'name':name,'paths':[source(module,index),*[source(m,i) for m,i in aliases]],'kind':kind}
def plans():
 return [
  ('home-background',(750,1976),[item('home_background','home',0,kind='background')]),
  ('levels-background',(750,1668),[item('levels_background','levels',0,kind='background')]),
  ('collection-background',(750,1668),[item('collection_background','collection',0,kind='background')]),
  ('home-characters',(1024,1280),[item('player_shadow','home',1),item('bull_mover','home',2),item('player_full','home',3),item('player_avatar','home',5)]),
  ('home-illustrations',(1536,1536),[
   *[item(n,'home',i) for n,i in [('share',15),('favorite',16),('calendar',17),('subscribe_gift',21),('ranking_trophy',28),('relic_chest',29),('level_map',30),('coin',8),('level_badge',10)]],
   item('collection_box','collection',4),item('signin_gift','signin',45),item('subscribe_letter','subscribe',4),item('message_lunchbox','message',4)]),
  ('relics',(1536,1536),[item(n,'collection',i) for n,i in [('lunchbox',18),('scarf',23),('umbrella',33),('cup',38),('ticket',43),('tiger',48),('camera',53),('comb',63),('shoes',68),('bell',73),('feeder',80),('temple_key',81)]]),
  ('paper-panels',(1536,1792),[item('collection_paper','collection',9,kind='surface'),item('signin_paper','signin',0,kind='surface'),item('subscribe_paper','subscribe',0,kind='surface'),item('message_paper','message',0,kind='surface')]),
  ('cards',(1536,1536),[
   item('relic_card','collection',17,kind='surface'),item('level_card','levels',5,kind='surface'),item('locked_level_card','levels',86,kind='surface'),
   item('signin_card','signin',5,kind='surface'),item('signin_today_card','signin',18,kind='surface'),item('signin_day7_card','signin',42,kind='surface'),
   item('subscription_card','subscribe',8,('subscribe',12),kind='surface'),item('reward_icon_backing','subscribe',9,('subscribe',13),kind='surface')]),
  ('controls-a',(1536,1536),[
   *[item(n,'home',i,kind='surface') for n,i in [('info_strip',4),('info_dividers',11),('name_underline',12),('stage_banner',13),('start_brush',23),('navigation_bar',25),('navigation_top_line',26),('navigation_dividers',27)]],
   item('dialog_header','signin',1,('subscribe',1),('message',1),kind='surface'),item('primary_button','signin',48,('subscribe',17),('message',8),kind='surface'),
   item('secondary_button','message',6,kind='surface'),item('collection_navigation_bar','collection',78,kind='surface')]),
  ('controls-b',(1536,1536),[
   *[item(n,'collection',i,kind='surface') for n,i in [('progress_track',6),('progress_fill',7),('tab_selected',10),('tab_unselected',11),('tab_underline',16)]],
   *[item(n,'levels',i,kind='surface') for n,i in [('previous_button',107),('next_button',109),('level_red_label',6),('level_gray_label',87),('levels_header',1)]],
   item('subscription_note_strip','subscribe',6,kind='surface'),item('signin_day_label','signin',6,kind='surface')]),
  ('small-icons',(1152,1152),[
   item('back_arrow','collection',79,('levels',3)),item('lock','collection',51,('levels',89),('signin',28)),item('close_cross','signin',3,('subscribe',3),('message',3)),
   item('reward_coins','signin',8,('subscribe',10)),item('today_tag','signin',41),item('signin_check','signin',10),item('collection_check','collection',21),
   item('hint_ticket','subscribe',14),item('help','levels',4)])]
def stage():
 OUT.mkdir(parents=True,exist_ok=True);BACK.mkdir(parents=True,exist_ok=True)
 manifest=[];covered=set();font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',19)
 for name,size,items in plans():
  folder=OUT/name;folder.mkdir(exist_ok=True);atlas=Image.new('RGBA',size);rows=[]
  count=len(items);cols=1 if count==1 else 2 if name in ('home-characters','paper-panels','controls-a','controls-b') else 3 if name in ('cards','small-icons') else 4
  nr=(count+cols-1)//cols;cw=size[0]//cols;ch=size[1]//nr
  for k,it in enumerate(items):
   p=it['paths'][0];im=Image.open(p).convert('RGBA');bbox=im.getchannel('A').getbbox();assert bbox,p
   cell=[k%cols*cw,k//cols*ch,cw,ch];x,y,w,h=cell
   if it['kind']=='background':placed=im.copy();pos=(0,0)
   else:
    placed=im.crop(bbox);scale=min((w-72)/placed.width,(h-64)/placed.height);placed=placed.resize((max(1,round(placed.width*scale)),max(1,round(placed.height*scale))),Image.Resampling.LANCZOS);pos=(x+(w-placed.width)//2,y+(h-placed.height)//2)
   atlas.alpha_composite(placed,pos);targets=[]
   for target in it['paths']:
    assert target not in covered,target;covered.add(target)
    meta=Path(str(target)+'.meta');t=Image.open(target).convert('RGBA')
    targets.append({'asset':target.relative_to(ROOT).as_posix(),'size':list(t.size),'bounds':list(t.getchannel('A').getbbox()),'uuid':read(meta)['uuid'],'sha256Before':hashlib.sha256(target.read_bytes()).hexdigest(),'metaHash':hashlib.sha256(meta.read_bytes()).hexdigest(),'metaHashStable':meta_fingerprint(read(meta))})
    backup=BACK/target.relative_to(BASE);backup.parent.mkdir(parents=True,exist_ok=True)
    if not backup.exists():shutil.copy2(target,backup);shutil.copy2(meta,Path(str(backup)+'.meta'))
   rows.append({'name':it['name'],'kind':it['kind'],'cell':cell,'placed':[pos[0],pos[1],placed.width,placed.height],'targets':targets})
  atlas.save(folder/'reference.png');board=Image.new('RGB',size,(47,51,59));board.paste(atlas,(0,0),atlas);d=ImageDraw.Draw(board)
  for i,row in enumerate(rows):
   x,y,w,h=row['cell'];d.rectangle((x,y,x+w-1,y+h-1),outline=(140,145,150),width=1);d.text((x+6,y+4),f'{i+1} {row["name"]}',font=font,fill=(240,235,220))
  board.save(folder/'numbered.jpg',quality=94);manifest.append({'name':name,'canvas':list(size),'cells':rows})
 expected={p for mod in ['home','levels','collection','signin','subscribe','message'] for p in ui_texture_dir(mod).rglob('*.png')}
 assert expected==covered,{'missing':[str(p) for p in expected-covered],'extra':[str(p) for p in covered-expected]}
 write(OUT/'manifest.json',{'groups':manifest,'textureCount':len(covered),'prefabHashes':{p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for mod in ['home','levels','collection','signin','subscribe','message'] for p in (BASE/('ui-'+mod)).rglob('*.prefab')}})
 preview=OUT/'before';preview.mkdir(exist_ok=True)
 for p in (ROOT/'docs/generated/ui-assets-browser').glob('*.png'):shutil.copy2(p,preview/p.name)
 print('Staged',len(covered),'textures in',len(manifest),'reference atlases:',OUT)
def component(image,cell,canvas,override=None):
 sx=image.width/canvas[0];sy=image.height/canvas[1];x,y,w,h=cell
 config=override if isinstance(override,dict) else {}
 box=override if isinstance(override,list) else config.get('box')
 box=box or [round(x*sx),round(y*sy),round((x+w)*sx),round((y+h)*sy)]
 a=np.array(image.crop(tuple(box)).convert('RGBA'));mask=np.uint8(a[:,:,3]>max(8,min(48,int(a[:,:,3].max())//2)))
 if config.get('regions'):
  region=np.zeros_like(mask)
  for l,t,r,b in config['regions']:region[max(0,t-box[1]):b-box[1],max(0,l-box[0]):r-box[0]]=1
  mask*=region
 if config.get('opening',True):mask=cv2.morphologyEx(mask,cv2.MORPH_OPEN,np.ones((3,3),np.uint8))
 n,labels,stats,_=cv2.connectedComponentsWithStats(mask);assert n>1,cell
 largest=int(stats[1:,cv2.CC_STAT_AREA].max());keep=np.zeros_like(mask)
 for index in range(1,n):
  if stats[index,cv2.CC_STAT_AREA]>=max(5,largest*.012):keep[labels==index]=1
 erosion=config.get('erosion',1)
 if erosion:keep=cv2.erode(keep,np.ones((erosion*2+1,erosion*2+1),np.uint8))
 smooth=cv2.GaussianBlur(keep.astype(float),(3,3),.55)
 a[:,:,3]=np.minimum(a[:,:,3],np.uint8(np.clip(smooth*255,0,255)));a[:,:,3][a[:,:,3]<4]=0
 opaque=a[:,:,3]>=200
 if opaque.any():
  distance,indices=cv2.distanceTransformWithLabels(np.uint8(~opaque),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL)
  edge=(a[:,:,3]>0)&(~opaque)&(distance<=3);colors=a[:,:,:3][opaque];a[:,:,:3][edge]=colors[np.maximum(0,indices-1)][edge]
 im=Image.fromarray(a);bbox=im.getchannel('A').getbbox();assert bbox,cell
 return im.crop(bbox)
def apply(names):
 manifest=read(OUT/'manifest.json');report=[]
 overrides=read(OUT/'slice-overrides.json') if (OUT/'slice-overrides.json').exists() else {}
 for group in manifest['groups']:
  if names and group['name'] not in names:continue
  folder=OUT/group['name'];raw=folder/'repaint.png'
  assert raw.exists(),raw
  image=Image.open(raw).convert('RGBA');final=Image.new('RGBA',tuple(group['canvas']))
  for row in group['cells']:
   cut=image.copy() if row['kind']=='background' else component(image,row['cell'],group['canvas'],overrides.get(group['name'],{}).get(row['name']))
   (folder/'slices').mkdir(exist_ok=True);cut.save(folder/'slices'/(row['name']+'.png'))
   x,y,w,h=row['cell'];thumb=cut.copy();thumb.thumbnail((w,h),Image.Resampling.LANCZOS);final.alpha_composite(thumb,(x+(w-thumb.width)//2,y+(h-thumb.height)//2))
   for target in row['targets']:
    p=ROOT/target['asset'];meta=Path(str(p)+'.meta');before_meta=meta.read_bytes();current=read(meta)
    # Creator refreshes hasAlpha when indexed PNGs become RGBA, and generates
    # the correct quad vertices when importing a newly added sprite.
    assert current['uuid']==target['uuid'],p
    assert meta_fingerprint(current,target.get('created',False))==target['metaHashStable'],p
    result=Image.new('RGBA',tuple(target['size']));l,t,r,b=target['bounds'];bw,bh=r-l,b-t
    if row['kind'] in ('background','surface'):art=cut.resize((bw,bh),Image.Resampling.LANCZOS)
    else:
     scale=min(bw/cut.width,bh/cut.height);art=cut.resize((max(1,round(cut.width*scale)),max(1,round(cut.height*scale))),Image.Resampling.LANCZOS)
    result.alpha_composite(art,(l+(bw-art.width)//2,t+(bh-art.height)//2));save_runtime_image(result,p);assert meta.read_bytes()==before_meta,p
    report.append({'asset':target['asset'],'group':group['name'],'cell':row['name'],'size':target['size'],'uuid':target['uuid'],'metaPreserved':True,'alpha':list(result.getchannel('A').getextrema()),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
  final.save(folder/'repaired-atlas.png')
 previous=read(OUT/'replacement-report.json') if (OUT/'replacement-report.json').exists() else {'assets':[]}
 assets={r['asset']:r for r in previous['assets']};assets.update({r['asset']:r for r in report})
 write(OUT/'replacement-report.json',{'count':len(assets),'assets':list(assets.values()),'preserved':'original dimensions, meta UUIDs, authored prefab geometry and text bindings','backup':BACK.relative_to(ROOT).as_posix()})
 print('Replaced',len(report),'textures; total',len(assets))
if __name__=='__main__':
 if '--apply' in sys.argv:apply([a for a in sys.argv[1:] if a!='--apply'])
 elif (OUT/'manifest.json').exists() and '--restage' not in sys.argv:raise SystemExit('Reference manifest already exists. Use --apply for saved repaints; --restage intentionally replaces the reference inventory.')
 else:stage()
