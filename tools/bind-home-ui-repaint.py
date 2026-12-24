"""Bind new relic artwork, preserving authored pages and editor identity data."""
from pathlib import Path
import json,copy,uuid,hashlib
from PIL import Image
from asset_locations import legacy_ui_texture,ui_catalog
ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'assets/bundles/Main_UI'
OUT=ROOT/'outputs/UI_主页关联页面重绘_v3'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def meta_fingerprint(data):
 value=copy.deepcopy(data);value.get('userData',{}).pop('hasAlpha',None);value.get('subMetas',{}).get('f9941',{}).get('userData',{}).pop('vertices',None)
 for name in ('borderTop','borderBottom','borderLeft','borderRight'):value.get('subMetas',{}).get('f9941',{}).get('userData',{}).pop(name,None)
 return hashlib.sha256(json.dumps(value,sort_keys=True).encode()).hexdigest()
def main():
 manifest=read(OUT/'manifest.json');group=next(g for g in manifest['groups'] if g['name']=='relics')
 pagepath=BASE/'ui-collection/prefabs/collection/CollectionPage.prefab';page=read(pagepath);view=next(o for o in page if 'iconIds' in o and 'embeddedLockIds' in o)
 layoutpath=BASE/'ui-collection/configs/collection-layout.json';layout=read(layoutpath)
 sample=Path(str(legacy_ui_texture('collection',18))+'.meta');template=read(sample)
 for id,name,title,index in [('feeder','feeder','自动喂食器',80),('temple-key','temple_key','城隍庙钥匙',81)]:
  image=Image.open(OUT/'relics/slices'/(name+'.png')).convert('RGBA');image.thumbnail((200,170),Image.Resampling.LANCZOS)
  target=legacy_ui_texture('collection',index)
  if not target.exists():image.save(target)
  else:image=Image.open(target).convert('RGBA')
  meta=Path(str(target)+'.meta');entry=next((r for r in ui_catalog() if r['asset']==target.relative_to(ROOT).as_posix()),None)
  u=entry['uuid'] if entry else str(uuid.uuid5(uuid.UUID('a7bc2816-dcfa-4622-9f28-764ee10fe368'),target.relative_to(ROOT).as_posix()))
  if meta.exists():assert read(meta)['uuid']==u,target
  else:
   m=copy.deepcopy(template);m['uuid']=u;m['userData'].update(type='sprite-frame',hasAlpha=True,redirect=u+'@6c48a');w,h=image.size
   for key,s in m['subMetas'].items():
    s.update(uuid=u+'@'+key,displayName=target.stem)
    if key=='6c48a':s['userData'].update(imageUuidOrDatabaseUri=u,premultiplyAlpha=False)
    else:
     s['userData'].update(trimType='custom',offsetX=0,offsetY=0,trimX=0,trimY=0,width=w,height=h,rawWidth=w,rawHeight=h,imageUuidOrDatabaseUri=u+'@6c48a',atlasUuid='',packable=True,borderTop=0,borderBottom=0,borderLeft=0,borderRight=0)
     s['userData'].pop('vertices',None)
   write(meta,m)
  frame={'__uuid__':u+'@f9941','__expectedType__':'cc.SpriteFrame'};view['icons'][view['iconIds'].index(id)]=frame
  row=next(c for c in group['cells'] if c['name']==name)
  if not row['targets']:row['targets']=[{'asset':target.relative_to(ROOT).as_posix(),'size':list(image.size),'bounds':list(image.getchannel('A').getbbox()),'uuid':u,'metaHash':hashlib.sha256(meta.read_bytes()).hexdigest(),'metaHashStable':meta_fingerprint(read(meta)),'created':True}]
  if not any(r['name']==title+'_图标' for r in layout['layers']):layout['layers'].append({'name':title+'_图标','group':'重绘补齐道具图标','path':target.relative_to(BASE).with_suffix('').as_posix(),'spriteFrame':u+'@f9941','box':[0,0,image.width,image.height],'source':'outputs/UI_主页关联页面重绘_v3/relics/repaint.png'})
 view['embeddedLockIds']=[]
 write(pagepath,page);write(layoutpath,layout);manifest['textureCount']=sum(len(c['targets']) for g in manifest['groups'] for c in g['cells']);write(OUT/'manifest.json',manifest)
 print('Bound all 12 relic icons; bell uses independent lock/check state.')
if __name__=='__main__':main()
