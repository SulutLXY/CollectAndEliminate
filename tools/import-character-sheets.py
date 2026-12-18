"""Slice the current 2-column/4-row character sheets, preserving alpha and alignment.

This only reads source artwork. All imported expressions/portraits are <=512x512.
"""
from pathlib import Path
import hashlib,json,uuid,copy
from PIL import Image,ImageDraw,ImageFont

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'outputs/表情包拼合_2列4行'
BUNDLE=ROOT/'assets/bundles/characters'
NS=uuid.UUID('a7bc2816-dcfa-4622-9f28-764ee10fe368')
ROLES=[
 ('player','玩家','PlayerPortrait',['shrug','tear','check_order','point_self','awkward','surprised','happy','ready']),
 ('bull-head','牛头','BullHeadPortrait',['recite','confused','stop','read_rulebook','panic','tissue','encourage','stamp']),
 ('horse-face','马面','HorseFacePortrait',['helping','fist','scratch_head','stifled_laugh','shock','thumbs_up','eavesdrop','facepalm']),
 ('ghost-service','幽灵客服','GhostServicePortrait',['hungry','wave','scolded','sleepy','smug','disdain','peek_box','scared']),
]
def uid(key):return str(uuid.uuid5(NS,key))
def write(p,data):
 p.parent.mkdir(parents=True,exist_ok=True)
 p.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def metadata(p,importer,version,user_data=None):
 target=Path(str(p)+'.meta')
 if target.exists():return json.loads(target.read_text(encoding='utf-8'))['uuid']
 value=uid(p.relative_to(ROOT).as_posix())
 write(target,{'ver':version,'importer':importer,'imported':True,'uuid':value,'files':[],'subMetas':{},'userData':user_data or {}})
 return value
def directory(p):
 p.mkdir(parents=True,exist_ok=True)
 for parent in [p]+list(p.parents):
  if parent==ROOT/'assets':break
  if ROOT/'assets' not in parent.parents:break
  metadata(parent,'directory','1.2.0')
def png_meta(p,w,h,title):
 # Use the already imported, engine-validated SpriteFrame format from this project.
 template=next((ROOT/'assets/bundles/ui-home/textures').rglob('*.png.meta'))
 data=json.loads(template.read_text(encoding='utf-8'))
 existing=Path(str(p)+'.meta')
 value=json.loads(existing.read_text(encoding='utf-8'))['uuid'] if existing.exists() else uid(p.relative_to(ROOT).as_posix())
 data['uuid']=value;data['userData'].update({'type':'sprite-frame','hasAlpha':True,'redirect':value+'@6c48a'})
 tex=data['subMetas']['6c48a'];tex.update({'uuid':value+'@6c48a','displayName':title})
 tex['userData'].update({'imageUuidOrDatabaseUri':value,'wrapModeS':'clamp-to-edge','wrapModeT':'clamp-to-edge','mipfilter':'none','premultiplyAlpha':False})
 sf=data['subMetas']['f9941'];sf.update({'uuid':value+'@f9941','displayName':title})
 sf['userData'].update({'trimType':'custom','offsetX':0,'offsetY':0,'trimX':0,'trimY':0,'width':w,'height':h,'rawWidth':w,'rawHeight':h,
  'imageUuidOrDatabaseUri':value+'@6c48a','atlasUuid':'','packable':False,'pivotX':.5,'pivotY':.5,
  'borderTop':0,'borderBottom':0,'borderLeft':0,'borderRight':0})
 # Do not inherit dimensions/vertices from the template UI sprite.
 sf['userData'].pop('vertices',None)
 write(existing,data)
 return value+'@f9941'
def export_image(im,p,title):
 im=im.convert('RGBA')
 im.thumbnail((512,512),Image.Resampling.LANCZOS)
 directory(p.parent);im.save(p,optimize=True,compress_level=9)
 frame=png_meta(p,*im.size,title)
 with Image.open(p) as saved:
  assert saved.mode=='RGBA' and max(saved.size)<=512
  assert saved.getchannel('A').getextrema()[0]<255, str(p)
 return {'path':p.relative_to(BUNDLE).with_suffix('').as_posix(),'spriteFramePath':p.relative_to(BUNDLE).with_suffix('').as_posix()+'/spriteFrame',
  'spriteFrame':frame,'width':im.width,'height':im.height,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def prefab(role,prefab_name,frame):
 # Author a genuine, reusable 512x512 Cocos prefab, referencing the imported PNG.
 data=json.loads((ROOT/'assets/bundles/ui-home/prefabs/home/HomePage.prefab').read_text(encoding='utf-8'))
 sprite_template=copy.deepcopy(next(x for x in data if x['__type__']=='cc.Sprite'))
 node_template=copy.deepcopy(next(x for x in data if x['__type__']=='cc.Node'))
 transform_template=copy.deepcopy(next(x for x in data if x['__type__']=='cc.UITransform'))
 root=copy.deepcopy(node_template)
 root.update({'_name':prefab_name,'_parent':None,'_children':[{'__id__':3}],'_components':[{'__id__':2}],'_prefab':{'__id__':6},'_id':''})
 root['_lpos'].update({'x':0,'y':0,'z':0})
 tr=copy.deepcopy(transform_template);tr.update({'node':{'__id__':1},'__prefab':None,'_id':''});tr['_contentSize'].update({'width':512,'height':512})
 child=copy.deepcopy(node_template)
 child.update({'_name':'Portrait','_parent':{'__id__':1},'_children':[],'_components':[{'__id__':4},{'__id__':5}],'_prefab':{'__id__':7},'_id':''})
 child['_lpos'].update({'x':0,'y':0,'z':0})
 ctr=copy.deepcopy(tr);ctr['node']={'__id__':3}
 sprite_template.update({'node':{'__id__':3},'__prefab':None,'_spriteFrame':{'__uuid__':frame,'__expectedType__':'cc.SpriteFrame'},'_useGrayscale':False,'_isTrimmedMode':False,'_id':''})
 def info(key):return {'__type__':'cc.PrefabInfo','root':{'__id__':1},'asset':{'__id__':0},'fileId':uid(role+key).replace('-','')[:22],'instance':None,'targetOverrides':None,'nestedPrefabInstanceRoots':None}
 result=[{'__type__':'cc.Prefab','_name':prefab_name,'_objFlags':0,'_native':'','data':{'__id__':1},'optimizationPolicy':0,'persistent':False},root,tr,child,ctr,sprite_template,info('root'),info('portrait')]
 p=BUNDLE/'prefabs'/role/(prefab_name+'.prefab');directory(p.parent);write(p,result);metadata(p,'prefab','1.1.50')
 return p.relative_to(BUNDLE).with_suffix('').as_posix()

def main():
 order=json.loads((SOURCE/'排列顺序.json').read_text(encoding='utf-8'))
 directory(BUNDLE)
 meta_path=Path(str(BUNDLE)+'.meta');m=json.loads(meta_path.read_text(encoding='utf-8'))
 m['userData'].update({'isBundle':True,'bundleName':'characters','priority':4,'bundleConfigID':'local-subpackage'});write(meta_path,m)
 catalog={'version':1,'bundle':'characters','maxTextureSize':[512,512],'alignment':'保留原始每格画布，不裁掉透明留白，中心锚点','characters':{}}
 preview=[];source_hashes={}
 for role,title,prefab_name,expression_ids in ROLES:
  sheet_path=SOURCE/(title+'_2列4行.png')
  with Image.open(sheet_path) as loaded:
   sheet=loaded.convert('RGBA')
  assert sheet.width%2==0 and sheet.height%4==0, sheet_path
  cw,ch=sheet.width//2,sheet.height//4
  assert cw==ch,(cw,ch)
  source_hashes[sheet_path.relative_to(ROOT).as_posix()]=hashlib.sha256(sheet_path.read_bytes()).hexdigest()
  names=order.get(title,order['年糕'] if title=='幽灵客服' else [])
  assert len(names)==8,(title,len(names))
  character={'name':title,'aliases':['年糕'] if title=='幽灵客服' else [],'expressions':{},'portraits':{}}
  for i,expression in enumerate(expression_ids):
   row,col=i//2,i%2;rect=[col*cw,row*ch,(col+1)*cw,(row+1)*ch]
   asset=export_image(sheet.crop(rect),BUNDLE/'textures'/role/'expressions'/f'{i+1:02d}_{expression}.png',f'{title}_{expression}')
   asset.update({'sourceSheet':sheet_path.relative_to(ROOT).as_posix(),'sourceRect':rect,'sourceName':names[i]['原文件'],'row':row+1,'column':col+1})
   character['expressions'][expression]=asset;preview.append((title,f'{i+1:02d} {expression}',BUNDLE/(asset['path']+'.png')))
  default=character['expressions'][expression_ids[0]]
  for portrait_source in sorted((SOURCE/'附加原始立绘').glob(title+'*.png')):
   source_hashes[portrait_source.relative_to(ROOT).as_posix()]=hashlib.sha256(portrait_source.read_bytes()).hexdigest()
   with Image.open(portrait_source) as im:
    asset=export_image(im,BUNDLE/'textures'/role/'portraits'/'default.png',title+'_原始立绘')
   asset['sourceImage']=portrait_source.relative_to(ROOT).as_posix();character['portraits']['default']=asset
   preview.append((title,'原始立绘',BUNDLE/(asset['path']+'.png')));default=asset
  character['defaultSpriteFramePath']=default['spriteFramePath']
  character['prefab']=prefab(role,prefab_name,default['spriteFrame'])
  catalog['characters'][role]=character
  print(title,len(character['expressions']),'expressions,',len(character['portraits']),'portraits',flush=True)
 cfg=BUNDLE/'configs/characters.json';directory(cfg.parent);write(cfg,catalog);metadata(cfg,'json','1.0.0')
 # Register the local subpackage without overwriting existing build/platform options.
 for platform in ['web-mobile','bytedance-mini-game']:
  p=ROOT/'configs/build'/(platform+'.json');data=json.loads(p.read_text(encoding='utf-8'))
  entry={'root':'db://assets/bundles/characters','name':'characters','priority':4,'compressionType':'subpackage' if platform=='bytedance-mini-game' else 'merge_dep','isRemote':False}
  entries=data.setdefault('bundleConfigs',[])
  existing=next((x for x in entries if x.get('name')=='characters'),None)
  if existing is None:entries.append(entry)
  else:existing.update(entry)
  write(p,data)
 generated=ROOT/'docs/generated';generated.mkdir(exist_ok=True)
 pngs=list(BUNDLE.rglob('*.png'));assert len(pngs)==33
 for p in pngs:
  with Image.open(p) as im:assert im.width<=512 and im.height<=512,p
 assert all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==digest for p,digest in source_hashes.items()),'Source artwork changed'
 report={'sourceDirectory':SOURCE.relative_to(ROOT).as_posix(),'sourceHashes':source_hashes,'bundle':'characters','expressionCount':32,'additionalPortraitCount':1,'pngCount':len(pngs),'prefabCount':4,'allWithin512':True,'alphaPreserved':True,'sourceUnchanged':True,'pngBytes':sum(p.stat().st_size for p in pngs),'catalog':cfg.relative_to(ROOT).as_posix()}
 write(generated/'character-import-report.json',report)
 font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',18)
 # Expressions stay in role groups; previews are documentation, not runtime assets.
 role_order={title:i for i,(_,title,_,_) in enumerate(ROLES)}
 preview.sort(key=lambda item:1000 if item[1]=='原始立绘' else role_order[item[0]]*8+int(item[1].split(' ')[0])-1)
 tw,th,cols=180,212,8;rows=(len(preview)+cols-1)//cols
 board=Image.new('RGB',(cols*tw,rows*th),(232,234,241));d=ImageDraw.Draw(board)
 for i,(title,description,p) in enumerate(preview):
  x=(i%cols)*tw;y=(i//cols)*th
  for yy in range(y,y+176,12):
   for xx in range(x,x+180,12):d.rectangle((xx,yy,xx+11,yy+11),fill=(247,248,250) if ((xx-x)//12+(yy-y)//12)%2 else (214,219,228))
  im=Image.open(p).convert('RGBA');im.thumbnail((174,174),Image.Resampling.LANCZOS)
  board.paste(im,(x+(tw-im.width)//2,y+(176-im.height)//2),im)
  d.text((x+5,y+177),title+' '+description.split(' ')[0],font=font,fill=(30,36,45))
 board.save(generated/'character-slices-preview.jpg',quality=95)
 print(json.dumps(report,ensure_ascii=False),flush=True)

if __name__=='__main__':main()
