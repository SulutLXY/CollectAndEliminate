"""One-way migration and repeatable generation of UI-only / chapter-only prefabs."""
from pathlib import Path
import json,shutil,copy,sys
ROOT=Path(__file__).resolve().parents[1]
exec(compile((ROOT/'tools/import-ui-psd.py').read_text(encoding='utf-8').split('\nPAGES=')[0],str(ROOT/'tools/import-ui-psd.py'),'exec'))
BR=ROOT/'assets/bundles';UI=BR/'ui-gameplay';STORY=BR/'level-stories';TOMB=BR/'level-tomb';INDEX=BR/'level-config'
def bundle(p):
 dirs(p);mp=Path(str(p)+'.meta');m=json.loads(mp.read_text());m['userData']={'isBundle':True,'bundleName':p.name,'priority':5,'bundleConfigID':'local-subpackage'};write(mp,m)
for p in [UI,STORY,TOMB,INDEX]:bundle(p)
# Migrate existing generated assets as files, keeping UUIDs; no recursive moves.
legacy=BR/'gameplay'
if legacy.exists():
 for p in list(legacy.rglob('*.png')):
  rel=p.relative_to(legacy);target=(UI if rel.parts[1] in ['hud','dialogue'] else TOMB)/rel;dirs(target.parent)
  assert target.resolve().is_relative_to(BR.resolve())
  if target.exists():assert target.read_bytes()==p.read_bytes();p.unlink();Path(str(p)+'.meta').unlink(missing_ok=True)
  else:
   shutil.move(str(p),str(target));shutil.move(str(p)+'.meta',str(target)+'.meta')
 for name,dest in [('story-chapters',STORY),('tomb-stage',TOMB)]:
  p=legacy/'configs'/(name+'.json');target=dest/'configs'/p.name;dirs(target.parent)
  if p.exists():shutil.move(str(p),str(target));shutil.move(str(p)+'.meta',str(target)+'.meta')
 for p in list(legacy.rglob('*')):
  if p.is_file():
   assert p.suffix in ['.meta','.prefab'],('unrecognized file in old mixed bundle',p)
   p.unlink()
 for d in sorted(legacy.rglob('*'),key=lambda p:len(p.parts),reverse=True):
  if d.is_dir():assert not any(d.iterdir());d.rmdir()
 legacy.rmdir();Path(str(legacy)+'.meta').unlink(missing_ok=True)
def size(p,w,h):p.data[p.data[p.root]['_components'][0]['__id__']]['_contentSize']={'__type__':'cc.Size','width':w,'height':h}
def color(value):return {'__type__':'cc.Color',**dict(zip('rgb',bytes.fromhex(value.lstrip('#')))),'a':255}
def text(p,parent,name,value,box,fs=25,ink='#ead6ab'):
 x,y,w,h=box;n=p.node(name,parent,x+w/2-375,834-y-h/2,w,h)
 p.component(n,{'__type__':'cc.Label','_string':value,'_fontSize':fs,'_lineHeight':fs*1.35,'_fontFamily':'Microsoft YaHei','_color':color(ink),'_horizontalAlign':1,'_verticalAlign':1,'_overflow':2,'_enableWrapText':True,'_isSystemFontUsed':True});return n
def binding(p,n,identifier,role='item',asset=''):
 script=ROOT/'assets/scripts/levels/ChapterBinding.ts';dirs(script.parent);u=meta(script,'typescript','4.0.24');h=u.replace('-','');b='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/'
 compressed=h[:5]+''.join(b[int(h[i:i+3],16)>>6]+b[int(h[i:i+3],16)&63] for i in range(5,32,3))
 p.component(n,{'__type__':compressed,'id':identifier,'role':role,'assetKey':asset})
def white(folder):
 path=folder/'textures/common/solid.png';dirs(path.parent);Image.new('RGBA',(2,2),(255,255,255,255)).save(path);return image_meta(path,(2,2))
uiwhite=white(UI);worldwhite=white(STORY)
def panel(p,parent,name,box,ink,frame):
 p.sprite(name,parent,box,frame);n=len(p.data)-1
 n=p.data[parent]['_children'][-1]['__id__']
 for c in p.data[n]['_components']:
  if p.data[c['__id__']]['__type__']=='cc.Sprite':p.data[c['__id__']]['_color']=color(ink)
 return n
def action(p,parent,name,caption,box,paint=True):
 n=panel(p,parent,'Action_'+name,box,'#304253',uiwhite) if paint else p.node('Action_'+name,parent,box[0]+box[2]/2-375,834-box[1]-box[3]/2,box[2],box[3])
 if caption:
  t=text(p,n,'Caption_'+name,caption,[0,0,box[2],box[3]],24,'#f0dfbe');p.data[t]['_lpos']=vec(0,0)
def shell(name,viewport):
 p=Prefab(name);panel(p,p.root,'Backdrop',[0,0,750,1668],'#0c1422',uiwhite)
 x,y,w,h=viewport;p.node('SceneSlot',p.root,x+w/2-375,834-y-h/2,w,h)
 hud=p.node('HudRoot',p.root,0,0,750,1668);p.node('DialogueSlot',p.root,0,0,750,1668);return p,hud
def save_ui(p,path):
 dirs(path.parent)
 if not path.exists() or '--rebuild-ui' in sys.argv:p.save(path)
art_source=ROOT/'configs/art';art_source.mkdir(parents=True,exist_ok=True)
for old,new in [(TOMB/'configs/tomb-stage.json',art_source/'tomb-stage.json'),(UI/'configs/art-layers.json',art_source/'gameplay-ui-layers.json')]:
 if old.exists():
  if not new.exists():shutil.copyfile(old,new)
  old.unlink();Path(str(old)+'.meta').unlink(missing_ok=True)
tomb_path=art_source/'tomb-stage.json'
tomb=json.loads(tomb_path.read_text(encoding='utf-8'))
uirows=[r for r in tomb['layers'] if r['category'] in ['hud','dialogue']]
ui_art=art_source/'gameplay-ui-layers.json'
if uirows:
 write(ui_art,{'layers':uirows});tomb['layers']=[r for r in tomb['layers'] if r['category'] not in ['hud','dialogue']];write(tomb_path,tomb)
else:uirows=json.loads(ui_art.read_text(encoding='utf-8'))['layers']
def frame(row,folder):
 path=folder/(row['path']+'.png');m=json.loads(Path(str(path)+'.meta').read_text(encoding='utf-8'));return m['uuid']+'@f9941'
p,hud=shell('GameplayPage',[0,620,750,1048])
allowed=['牛头_订单员立绘','马面_订单员立绘','幽灵客服_订单员立绘','设置_齿轮','金币_顶部','金币_数值底板','关卡名_无字刷纹','订单_左_无字纸板','订单_中_无字纸板','订单_右_锁定灰纸板','暂存栏_无格子纸底']
for r in uirows:
 if r['name'] in allowed or r['name'].startswith('暂存格_'):
  portrait_names={'牛头_订单员立绘':'OrderPortrait_bull','马面_订单员立绘':'OrderPortrait_horse','幽灵客服_订单员立绘':'OrderPortrait_service'}
  p.sprite(portrait_names.get(r['name'],r['name']),hud,r['box'],frame(r,UI))
for name,value,box,fs in [('Coins','0',[155,59,95,42],26),('StageTitle','',[531,26,205,43],32),('BackCaption','回铺子',[17,109,82,24],17),('GameplayNotice','',[14,583,722,39],20),('ThirdOrderLocked','工位待开放',[519,372,210,40],25)]:text(p,hud,name,value,box,fs)
for i in range(2):
 text(p,hud,'Order_'+str(i),'',[22+i*247,368,214,50],31,'#322b30');p.node('OrderTarget_'+str(i),hud,127+i*247-375,834-392,1,1)
for identifier,title,box,paint in [('back','',[18,43,82,89],False),('undo','撤回',[23,304,105,36],True),('hint','找一件',[145,304,105,36],True),('review','回顾开场',[270,304,155,36],True)]:action(p,hud,identifier,title,box,paint)
tray=p.node('TrayContent',hud,0,0,750,1668)
for i in range(7):p.node('TraySlot_'+str(i),tray,77.5+i*98.99-375,834-513,73,73)
save_ui(p,UI/'prefabs/gameplay/GameplayPage.prefab')
p=Prefab('DialogueOverlay')
for r in uirows:
 if r['category']=='dialogue' and r['name'] not in ['对白_第一行','对白_第二行','说话人_牛头搬运员','继续_点击继续文字']:
  if r['name']=='对话_牛头独立立绘':
   x,y,w,h=r['box'];slot=p.node('PortraitSlot',p.root,x+w/2-375,834-y-h/2,w,h);p.sprite('Portrait',slot,r['box'],frame(r,UI));n=p.data[slot]['_children'][-1]['__id__'];p.data[n]['_lpos']=vec(0,0)
  else:p.sprite(r['name'],p.root,r['box'],frame(r,UI))
for name,box,fs in [('Speaker',[40,1389,222,41],26),('DialogueBody',[60,1449,630,121],28),('Direction',[40,1330,665,48],20),('Continue',[598,1575,121,32],18)]:
 n=text(p,p.root,name,'',box,fs,'#382d30' if name=='DialogueBody' else '#7f4144' if name=='Continue' else '#fff1d0')
 if name=='DialogueBody':
  l=next(p.data[c['__id__']] for c in p.data[n]['_components'] if p.data[c['__id__']]['__type__']=='cc.Label');l['_lineHeight']=36;l['_enableWrapText']=False;l['_horizontalAlign']=0
save_ui(p,UI/'prefabs/dialogue/DialogueOverlay.prefab')
p,hud=shell('ScenePreviewPage',[0,300,750,750])
for name,value,box,fs in [('Title','',[90,74,570,65],46),('Prompt','',[35,163,680,42],26),('SelectionText','',[40,1100,670,60],32),('VariantText','',[40,1185,670,42],25)]:text(p,hud,name,value,box,fs)
for identifier,title,box in [('original','原图对照',[42,224,205,54]),('complete','场景道具',[272,224,205,54]),('empty','查看空房',[502,224,205,54]),('back','返回关卡',[200,1470,350,77])]:action(p,hud,identifier,title,box)
p.node('Selection',hud,0,0,750,1668);save_ui(p,UI/'prefabs/gameplay/ScenePreviewPage.prefab')
registry={'version':1,'uiProfiles':{'collection':{'page':{'bundle':'ui-gameplay','path':'prefabs/gameplay/GameplayPage'},'dialogue':{'bundle':'ui-gameplay','path':'prefabs/dialogue/DialogueOverlay'}},'preview':{'page':{'bundle':'ui-gameplay','path':'prefabs/gameplay/ScenePreviewPage'}}},'levels':[]}
campaign_source=ROOT/'configs/story/story-chapters.json'
if not campaign_source.exists():
 dirs(campaign_source.parent);write(campaign_source,json.loads((STORY/'configs/story-chapters.json').read_text(encoding='utf-8')))
campaign=json.loads(campaign_source.read_text(encoding='utf-8'))
legacy_campaign=STORY/'configs/story-chapters.json';legacy_campaign.unlink(missing_ok=True);Path(str(legacy_campaign)+'.meta').unlink(missing_ok=True)
settings=STORY/'configs/campaign-settings.json';write(settings,{'version':1,'failureLines':campaign['failureLines']});meta(settings,'json','1.0.0')
registry['campaign']={'bundle':'level-stories','path':'configs/campaign-settings'}
for chapter in campaign['chapters']:
 ident='chapter-'+str(chapter['id']).zfill(2);path=STORY/'prefabs/chapters'/(ident+'.prefab');dirs(path.parent)
 if not path.exists() or '--rebuild-prototypes' in sys.argv:
  p=Prefab(ident);size(p,750,1048);decor=p.node('Decor',p.root,0,0,750,1048);items=p.node('Items',p.root,0,0,750,1048);actors=p.node('Actors',p.root,0,0,750,1048)
  def box(b):return [b[0],b[1]-620+310,b[2],b[3]] # Prefab helper uses1668 canvas; convert desired1048 coordinates.
  def rect(name,b,ink):return panel(p,decor,name,box(b),ink,worldwhite)
  def caption(parent,name,value,b,fs=25,ink='#ead6ab'):return text(p,parent,name,value,box(b),fs,ink)
  rect('Wall',[20,643,710,630],'#37433d' if chapter['id']>=5 else '#354357');rect('Floor',[20,1275,710,355],'#27353d')
  caption(decor,'RoomName',chapter['room'],[35,658,680,47],29);caption(decor,'Atmosphere',chapter['atmosphere'],[45,714,660,35],21)
  caption(decor,'ArtStatus','场景草模 · 交互区域可点击',[45,1585,660,36],20)
  for i,title in enumerate(chapter['furniture']):
   b=[[40,805,210,520],[270,960,210,380],[495,805,210,520],[260,1275,230,280]][i%4];rect('Furniture'+str(i),b,'#4a4a47' if i%2 else '#4c5559');caption(decor,'FurnitureTitle'+str(i),title,[b[0]+5,b[1]-39,b[2]-10,34],22)
  customer=caption(actors,'Customer','委托人：'+chapter['client'],[40,1514,660,42]);binding(p,customer,'customer','label')
  for item in sorted(chapter['items'],key=lambda i:i['order']):
   n=panel(p,items,item['id'],box(item['box']),'#73533e' if item['id']==chapter['essentialId'] else '#d2c4a9',worldwhite);binding(p,n,item['id'],'item','prototype/'+item['kind'])
   c=text(p,n,'Caption',item.get('name',item['id']),[0,0,item['box'][2]-10,item['box'][3]-10],25,'#283544');p.data[c]['_lpos']=vec(0,0)
  for h in chapter['specials']:
   n=panel(p,items,h['id'],box(h['box']),'#364d50',worldwhite);binding(p,n,h['id'],'hotspot');c=text(p,n,'Caption',h['title']+' ◇',[0,0,h['box'][2],h['box'][3]],24);p.data[c]['_lpos']=vec(0,0)
  p.save(path)
 story={k:v for k,v in chapter.items() if k not in ['items','orders','specials']};story['specials']=[{k:v for k,v in h.items() if k!='box'} for h in chapter['specials']]
 if chapter['id']==7:story['revealLabel']={'id':'customer','text':'委托人：庙祝'}
 bindings=[]
 for item in chapter['items']:
  x,y,w,h=item['box']
  shape=[[c for pt in poly for c in [round((pt['x']-x)/w,5),round((pt['y']-y)/h,5)]] for poly in item['hitPolygons']]
  bindings.append({'id':item['id'],'assetKey':'prototype/'+item['kind'],'kind':item['kind'],'name':item['name'],'shape':shape})
 cfg={'version':1,'id':ident,'items':bindings,'orders':chapter['orders'],'story':story};author=ROOT/'configs/levels/chapters'/(ident+'.json');dirs(author.parent)
 if author.exists():
  cfg=json.loads(author.read_text(encoding='utf-8'))
  if '--update-story' in sys.argv and cfg.get('storyManagedBy')!='campaign-v2':cfg['story']=story
 write(author,cfg)
 registry['levels'].append({'id':ident,'slotId':chapter['id'],'title':chapter['title'],'relicId':chapter['relicId'],'progressId':chapter['id'],'mode':'collection','uiProfile':'collection','scene':{'bundle':'level-stories','path':'prefabs/chapters/'+ident},'config':{'bundle':'level-stories','path':'configs/chapters/'+ident},'designSize':[750,1048]})
# The dormant tomb remains a scene-only art prefab, never a gameplay page.
p=Prefab('TombChapter')
for r in tomb['layers']:
 if r['category'] not in ['hud','dialogue']:p.sprite(r['name'],p.root,r['box'],frame(r,TOMB))
dirs(TOMB/'prefabs/chapters');tomb_prefab=TOMB/'prefabs/chapters/TombChapter.prefab'
if not tomb_prefab.exists() or '--rebuild-tomb' in sys.argv:p.save(tomb_prefab)
registry['levels'].append({'id':'worker-dorm','slotId':8,'title':'打工宿舍','mode':'preview','uiProfile':'preview','scene':{'bundle':'level-dorm','path':'prefabs/dorm/DormSceneComplete'},'alternates':{'original':{'bundle':'level-dorm','path':'prefabs/dorm/DormSceneOriginal'}},'config':{'bundle':'level-dorm','path':'configs/dorm-layout'},'designSize':[1254,1254]})
author_registry=ROOT/'configs/levels/registry.json';dirs(author_registry.parent)
if author_registry.exists():registry=json.loads(author_registry.read_text(encoding='utf-8'))
else:write(author_registry,registry)
entries=registry['levels']
for field in ['id','slotId']:
 values=[e[field] for e in entries];assert len(values)==len(set(values)),('duplicate registry field',field)
for entry in entries:
 assert entry['mode'] in ['collection','preview'],('unknown level mode',entry['id'])
 assert isinstance(entry['slotId'],int) and entry['slotId']>0,('invalid slot',entry['id'])
 if entry['mode']=='collection':assert entry.get('progressId')==entry['slotId'],'collection progress ID must match its slot'
for entry in registry['levels']:
 if entry['mode']=='collection':
  author=ROOT/'configs/levels/chapters'/(entry['id']+'.json');assert author.exists(),('missing authoring config',author)
  cp=BR/entry['config']['bundle']/(entry['config']['path']+'.json');dirs(cp.parent);write(cp,json.loads(author.read_text(encoding='utf-8')));meta(cp,'json','1.0.0')
refs=[registry['campaign']]
for profile in registry['uiProfiles'].values():refs.append(profile['page']);refs.extend([profile['dialogue']] if profile.get('dialogue') else [])
for entry in registry['levels']:refs.extend([entry['scene'],entry['config'],*entry.get('alternates',{}).values()])
for name in sorted({r['bundle'] for r in refs}):
 folder=BR/name;assert folder.is_dir(),('bundle directory missing',name);bundle(folder)
catalog=[]
for slot in range(1,max(12,max(e['slotId'] for e in registry['levels']))+1):
 e=next((v for v in registry['levels'] if v['slotId']==slot),None)
 if e and e['mode']=='collection':assert e['progressId']==slot,'collection progress ID must match its slot'
 catalog.append({'id':slot,'title':e['title'] if e else '后续委托','playable':bool(e and e['mode']=='collection'),'relicId':e.get('relicId') if e else None,'previewId':e['id'] if e and e['mode']=='preview' else None})
(ROOT/'assets/scripts/config/GeneratedLevelCatalog.ts').write_text('// Generated from configs/levels/registry.json. Edit the registry, then run levels:build.\nexport const LEVEL_CATALOG = '+json.dumps(catalog,ensure_ascii=False,indent=2)+';\n',encoding='utf-8')
path=INDEX/'configs/levels.json';dirs(path.parent);write(path,registry);meta(path,'json','1.0.0')
obsolete=ROOT/'assets/resources/config/levels.json';obsolete.unlink(missing_ok=True);Path(str(obsolete)+'.meta').unlink(missing_ok=True)
for folder in [ROOT/'assets/resources/config',ROOT/'assets/resources']:
 if folder.exists() and not any(folder.iterdir()):assert folder.resolve().is_relative_to((ROOT/'assets').resolve());folder.rmdir();Path(str(folder)+'.meta').unlink(missing_ok=True)
# Remove generated mixed entry prefabs only; chapter prefab files remain intact.
for old in [BR/'level-dorm/prefabs/dorm/DormPage.prefab']:
 old.unlink(missing_ok=True);Path(str(old)+'.meta').unlink(missing_ok=True)
for platform in ['web-mobile','bytedance-mini-game']:
 cp=ROOT/'configs/build'/f'{platform}.json';data=json.loads(cp.read_text(encoding='utf-8'));data['bundleConfigs']=[b for b in data['bundleConfigs'] if b['name']!='gameplay']
 for folder in [p for p in BR.iterdir() if p.is_dir() and Path(str(p)+'.meta').exists() and json.loads(Path(str(p)+'.meta').read_text(encoding='utf-8')).get('userData',{}).get('isBundle')]:
  data['bundleConfigs']=[b for b in data['bundleConfigs'] if b['name']!=folder.name]+[{'root':'db://assets/bundles/'+folder.name,'name':folder.name,'compressionType':'subpackage' if platform=='bytedance-mini-game' else 'merge_dep','isRemote':False,'priority':5}]
 write(cp,data)
for script in (ROOT/'assets/scripts').rglob('*.ts'):dirs(script.parent);meta(script,'typescript','4.0.24')
print('Separated gameplay UI, 7 chapter prefabs, tomb art and dormant scene; registry written.',flush=True)
