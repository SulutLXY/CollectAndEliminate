"""Reconcile used PSD masters, collection config and ledger from the authored prefab.

Placement and IDs belong to the scene. Cleanup is opt-in and reference checked.
"""
from pathlib import Path
import json,sys,hashlib,collections,copy,csv,subprocess
import numpy as np,cv2
ROOT=Path(__file__).resolve().parents[1]
exec(compile((ROOT/'tools/import-ui-psd.py').read_text(encoding='utf-8').split('\nPAGES=')[0],str(ROOT/'tools/import-ui-psd.py'),'exec'))
B=ROOT/'assets/bundles/LevelPart/level-warehouse';path=B/'prefabs/chapters/Level001.prefab'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
policy=read(ROOT/'configs/levels/warehouse-collection.json');revision=read(ROOT/'configs/art/warehouse-sprite-revision.json')
if policy.get('classificationAuthority')=='texture-folder':
 subprocess.run(['node',str(ROOT/'tools/sync-warehouse-config.cjs')],check=True)
 policy=read(ROOT/'configs/levels/warehouse-collection.json')
source=ROOT/revision['sourcePSD'];psd=PSDImage.open(source);layers={}
for group in psd:
 if group.name.startswith(('80_','90_')):
  group.visible=True;layers.update({l.name:l for l in group.descendants() if not l.is_group()})
previous=read(ROOT/'docs/generated/warehouse-import.json')
# Keep the source catalog outside runtime assets so a later author can reintroduce
# a retired style without recreating its UUID or copying per-instance PNGs.
catalog_path=ROOT/'configs/art/warehouse-shared-assets.json'
if not catalog_path.exists():
 originals=read(ROOT/'outputs/拾遗司旧仓库_分层PSD_20261216/图层坐标及资产来源.json')['layers']
 originals=[r for r in originals if r['version']=='补全PNG']+[{'name':'空房背景_补绘','assetKey':'backgrounds/空房背景','width':1254,'height':1254,'group':'01'}]
 styles=collections.defaultdict(list)
 for r in originals:
  key=r.get('assetKey') or ('furniture/' if r['group'].startswith('02') else 'backgrounds/' if r['group'].startswith('01') else 'unique/')+r['name'];styles[key].append(r)
 catalog=[]
 for key,group_rows in styles.items():
  ref=max(group_rows,key=lambda r:r['width']*r['height']);png=B/'textures/shared'/(key+'.png')
  catalog.append({'assetKey':key,'path':png.relative_to(B).with_suffix('').as_posix(),'spriteFrame':uid(png.relative_to(ROOT).as_posix())+'@f9941','nativePsdLayer':revision['masters'].get(key,ref['name'])})
 write(catalog_path,{'version':1,'assets':catalog})
old_assets={a['assetKey']:a for a in read(catalog_path)['assets']};old_assets.update({a['assetKey']:a for a in previous['assets']})
actual_frames={read(Path(str(p)+'.meta'))['uuid']+'@f9941':p for p in (B/'textures').rglob('*.png') if Path(str(p)+'.meta').exists()}
for a in old_assets.values():
 if a['spriteFrame'] in actual_frames:a['path']=actual_frames[a['spriteFrame']].relative_to(B).with_suffix('').as_posix()
frame_keys={a['spriteFrame']:a['assetKey'] for a in old_assets.values()}
authored=read(path);before=copy.deepcopy(authored);root=authored[authored[0]['data']['__id__']]
assert [root['_lscale'][k] for k in ['x','y','z']]==[1,1,1]
rows=[];all_ids=set();changed=[]
def walk(node,active=True):
 active=active and node['_active'];components=[authored[c['__id__']] for c in node['_components']]
 binding=next((c for c in components if 'assetKey'in c and 'role'in c),None)
 sprite=next((c for c in components if c['__type__']=='cc.Sprite'),None)
 if binding:
  assert binding['id'] and binding['id'] not in all_ids,('duplicate binding ID',node['_name']);all_ids.add(binding['id'])
 if binding and sprite and active:
  frame=sprite['_spriteFrame']['__uuid__'];key=frame_keys.get(frame,binding['assetKey'])
  if key!=binding['assetKey']:changed.append({'id':binding['id'],'field':'assetKey','before':binding['assetKey'],'after':key});binding['assetKey']=key
  kind=next((c['kind'] for c in policy['categories'] if key.split('/')[-1] in c['styles']),policy['fallbackKind']) if key.startswith('props/') else None
  if kind and policy.get('classificationAuthority')=='texture-folder':
   png=actual_frames.get(frame);assert png,('missing actual prop PNG',key)
   kind=png.parent.name;assert kind in {c['kind'] for c in policy['categories']},('unknown prop folder',png)
  role='item' if kind else 'background' if key.startswith('backgrounds/') else 'decor'
  if binding['role']!=role:changed.append({'id':binding['id'],'field':'role','before':binding['role'],'after':role});binding['role']=role
  size=next(c['_contentSize'] for c in components if c['__type__']=='cc.UITransform');w,h=size['width'],size['height']
  rows.append({'id':binding['id'],'name':node['_name'],'assetKey':key,'role':role,'kind':kind,
   'box':[node['_lpos']['x']+627-w/2,627-node['_lpos']['y']-h/2,w,h],
   'rotationDegrees':node['_euler']['z'],'nodeScale':[node['_lscale'][k] for k in ['x','y','z']]})
 for child in node['_children']:walk(authored[child['__id__']],active)
walk(root)
active_ids={r['id'] for r in rows}
for c in authored:
 if c.get('role')=='item' and c.get('id') not in active_ids:c['role']='inactive'
if authored!=before:write(path,authored)
used_keys=list(dict.fromkeys(row['assetKey'] for row in rows));assets={};images={};relocated={}
for key in used_keys:
 ref=old_assets.get(key);assert ref,('unregistered scene sprite',key)
 layer_name=revision['masters'].get(key,ref['nativePsdLayer']);layer=layers[layer_name]
 im=layer.topil().convert('RGBA');im.putalpha(layer.composite(viewport=layer.bbox,force=True).getchannel('A'))
 assert im.getchannel('A').getbbox(),('empty PSD master',key)
 old_png=B/(ref['path']+'.png');png=old_png
 if key.startswith('props/'):
  kind=next(r['kind'] for r in rows if r['assetKey']==key);png=B/'textures/shared/props'/kind/(key.split('/')[-1]+'.png')
 png=resolve_ui_asset(png);old_png=resolve_ui_asset(old_png)
 dirs(png.parent)
 if old_png!=png:
  assert old_png.resolve().is_relative_to((B/'textures/shared').resolve())
  if old_png.exists():old_png.replace(png)
  old_meta=Path(str(old_png)+'.meta')
  if old_meta.exists():old_meta.replace(Path(str(png)+'.meta'))
  relocated[old_png.relative_to(ROOT).as_posix()]=png.relative_to(ROOT).as_posix()
 save_runtime_image(im,png)
 generated=image_meta(png,im.size);frame=ref['spriteFrame'];mp=Path(str(png)+'.meta')
 # Moving a shared PNG must preserve its UUID and all existing prefab references.
 m=json.loads(mp.read_text(encoding='utf-8').replace(generated.split('@')[0],frame.split('@')[0]))
 m['subMetas']['f9941']['userData']['packable']=False;m['subMetas']['6c48a']['userData']['mipfilter']='linear';m['userData']['fixAlphaTransparencyArtifacts']=True;write(mp,m)
 assets[key]={**ref,'path':png.relative_to(B).with_suffix('').as_posix(),'textureSize':list(im.size),'nativePsdLayer':layer_name,'instances':[]};images[key]=im
items=[];instances=[]
for row in rows:
 im=images[row['assetKey']];mask=np.uint8(np.array(im.getchannel('A'))>90);contours,_=cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
 row['shape']=[[round(v,6) for px,py in cv2.approxPolyDP(c,.8,True).reshape(-1,2) for v in [float(px)/im.width,float(py)/im.height]] for c in contours if cv2.contourArea(c)>6]
 row['shape']=[poly for poly in row['shape'] if len(poly)>=6]
 assets[row['assetKey']]['instances'].append(row['id'])
 if row['role']=='item':items.append({k:row[k] for k in ['id','assetKey','kind','name','shape']})
 instances.append({'id':row['id'],'assetKey':row['assetKey'],'assetId':'warehouse-'+uid(row['assetKey'])[:12],'categoryKind':row['kind'],'role':row['role'],'shape':row['shape']})
stock=dict(collections.Counter(item['kind'] for item in items));categories=sorted([c for c in policy['categories'] if stock.get(c['kind'])],key=lambda c:policy['orderPriority'].index(c['kind']))
orders=[];waves=[]
quantities={c['kind']:policy['orderQuantities'][c['kind']] for c in categories}
for kind,batches in quantities.items():
 assert sum(batches)==stock[kind],('batch demand must match scene inventory',kind,stock[kind],batches)
 assert all(isinstance(n,int) and policy['orderBatchSize']['min']<=n<=policy['orderBatchSize']['max'] for n in batches),('order batch outside configured range',kind,batches)
for wave in range(max(map(len,quantities.values()))):
 entries=[]
 for c in categories:
  batches=quantities[c['kind']];count=batches[wave] if wave<len(batches) else 0
  if count:entries.append({'id':f"warehouse-{c['kind']}-{wave+1}",'kind':c['kind'],'required':count})
 orders+=entries;waves.append({'id':f'wave-{wave+1}','orders':entries})
if policy.get('orderSequence'):
 occurrence=collections.Counter();scheduled=[]
 for kind in policy['orderSequence']:
  occurrence[kind]+=1;scheduled.append(next(o for o in orders if o['id']==f'warehouse-{kind}-{occurrence[kind]}'))
 assert len(scheduled)==len(orders) and len({o['id'] for o in scheduled})==len(orders),'invalid staggered order sequence'
 orders=scheduled;waves=[{'id':'staggered-schedule','orders':orders}]
cfgpath=ROOT/'configs/levels/chapters/chapter-01.json';cfg=read(cfgpath);cfg.update(items=items,orders=orders)
story=cfg['story'];story['kindNames']={c['kind']:c['name'] for c in categories};story['furniture']=[]
story['remark']='每单收齐3—7件；同类分批错开交付，零散工具和吊牌统一放入杂物。'
story['intro'][0]['text']='新人，欢迎入职拾遗司！每张工单收齐三到七件，同类物资会分批来收。先照着眼前的两张单搬，被压住的先搬开上面的。'
story['intro'][1]['text']='拖动画面看看四周。工牌、手套这些各归各类，零散工具和吊牌都算杂物。暂时用不上的会进暂存栏，可别塞满了。'
if policy.get('classificationAuthority')=='texture-folder':
 story['remark']='按工单找同类旧物，每单3—7件；暂时用不上的放入暂存栏。'
 story['intro'][1]['text']='拖动画面看看四周，按眼前的工单收集。暂时用不上的会进暂存栏，可别塞满了。'
story['intro'][-1]['text']='因为大部分客户不会用手机。好了，先从工牌和手套开始，钥匙也记得收好。'
story['ending'][0]['text']='库房清点完毕，一件没落！培训通过，宿舍钥匙拿好，下一张搬家单已经到了。'
write(cfgpath,cfg)
write(B/'configs/scene-items.json',{'version':1,'id':'warehouse-level-001','items':items,'stock':stock});meta(B/'configs/scene-items.json','json','1.0.0')
production=ROOT/'configs/campaigns/human-unclaimed-v2';folder=production/'levels/level-001'
ledger=read(production/'assets.json');byid={a['id']:a for a in ledger['entries']}
for entry in byid.values():
 if entry['path'] in relocated:entry['path']=relocated[entry['path']]
for key,a in assets.items():
 ident='warehouse-'+uid(key)[:12];byid[ident]={'id':ident,'kind':'warehouse-texture','name':key,'path':(B/(a['path']+'.png')).relative_to(ROOT).as_posix(),'status':'imported','required':True,'reuseOf':None,'reviewStatus':'needs-art-review','spriteFrame':a['spriteFrame'],'sourcePsd':source.relative_to(ROOT).as_posix()}
byid['level-001-scene-prefab'].update(path=path.relative_to(ROOT).as_posix(),status='imported',reviewStatus='assembled')
scene=read(folder/'scene.json');scene.update(variantAssetIds=['warehouse-'+uid(key)[:12] for key in used_keys if key.startswith(('backgrounds/','furniture/')) and key!='backgrounds/空房背景'],layoutAuthority='scene-prefab');write(folder/'scene.json',scene)
props=read(folder/'props.json');old_categories={c['name']:c for c in props['categories']};new_categories=[]
for c in categories:
 old=old_categories.get(c['name'],old_categories.get('宿舍钥匙') if c['kind']=='key' else None)
 cat=copy.deepcopy(old) if old else {'id':'category-'+hashlib.sha256(c['name'].encode()).hexdigest()[:12],'variants':[]}
 cat.update(kind=c['kind'],name=c['name'],assetIds=['warehouse-'+uid(key)[:12] for key in used_keys if any(r['assetKey']==key and r['kind']==c['kind'] for r in rows)],instanceCount=stock[c['kind']],orderQuantity=stock[c['kind']],matchingPolicy='primary-kind',layoutStatus='assembled',notes='同款共用PNG；本类各款均可提交，按场景实际库存全部清点。')
 new_categories.append(cat)
props.update(categories=new_categories,instances=instances,notes='以Level001实际布局为准；零散工具、工具箱/盘、线轴、纸质吊牌归杂物；数量由导入器实时统计。');write(folder/'props.json',props)
level=read(folder/'level.json');level.update(orderWaves=waves,trayCapacity=7);level['completion'].update(type='all-orders',requiredCategories=[c['id'] for c in new_categories],collectibleCount=len(items));level['production'].update(scene='assembled',props='configured');write(folder/'level.json',level)
# Retire only warehouse exports with no source config, alias or external prefab reference.
retired=[a for key,a in old_assets.items() if key not in assets];removed=[];retained=[]
config_text='\n'.join(p.read_text(encoding='utf-8') for p in (ROOT/'configs').rglob('*.json') if p!=production/'assets.json')
external_text='\n'.join(p.read_text(encoding='utf-8',errors='replace') for p in (ROOT/'assets').rglob('*') if p.is_file() and p.suffix in ['.prefab','.scene','.json','.ts'] and p!=path and not p.is_relative_to(B))
for a in retired:
 ident='warehouse-'+uid(a['assetKey'])[:12];png=B/(a['path']+'.png');frame_uuid=a['spriteFrame'].split('@')[0]
 if ident in config_text or frame_uuid in external_text or any(e.get('reuseOf')==ident for e in byid.values()):
  retained.append({'assetKey':a['assetKey'],'reason':'referenced outside current warehouse layout'});continue
 if '--prune-unused' in sys.argv:
  assert png.resolve().is_relative_to((B/'textures/shared').resolve())
  existed=png.exists();png.unlink(missing_ok=True);Path(str(png)+'.meta').unlink(missing_ok=True);byid.pop(ident,None)
  if existed:removed.append(a['path']+'.png')
write(production/'assets.json',{'version':1,'entries':list(byid.values())})
for directory in sorted((B/'textures/shared').rglob('*'),key=lambda p:len(p.parts),reverse=True):
 if directory.is_dir() and not any(directory.iterdir()):
  assert directory.resolve().is_relative_to((B/'textures/shared').resolve());directory.rmdir();Path(str(directory)+'.meta').unlink(missing_ok=True)
report={'sourcePSD':source.relative_to(ROOT).as_posix(),'sourceSHA256':hashlib.sha256(source.read_bytes()).hexdigest(),'spriteRevision':revision['version'],'bundle':'level-warehouse','sourceSize':[1254,1254],'sceneScale':[1,1,1],'textureResizeApplied':False,'scenePrefab':path.relative_to(ROOT).as_posix(),'sharedStyles':len(assets),'instances':len(rows),'collectibleInstances':len(items),'stock':stock,'textureBytes':sum((B/(a['path']+'.png')).stat().st_size for a in assets.values()),'assets':list(assets.values()),'layers':rows,'bindingChanges':changed,'removedUnusedTextures':removed,'retainedExternalReferences':retained,'orders':orders,'orderWaves':waves,'completion':'collect-all'}
write(ROOT/'docs/generated/warehouse-import.json',report)
out=ROOT/policy.get('outputFolder','outputs/旧仓库_关卡重配_20261217');out.mkdir(parents=True,exist_ok=True)
with (out/'Level001_收集品配置.csv').open('w',encoding='utf-8-sig',newline='') as stream:
 writer=csv.writer(stream);writer.writerow(['实例ID','节点名称','类别','母版样式','PNG路径','X','Y','逻辑宽','逻辑高','旋转角度','缩放X','缩放Y'])
 names={c['kind']:c['name'] for c in categories}
 for r in rows:
  if r['role']!='item':continue
  x,y,w,h=r['box'];writer.writerow([r['id'],r['name'],names[r['kind']],r['assetKey'],assets[r['assetKey']]['path']+'.png',x+w/2,y+h/2,w,h,r['rotationDegrees'],*r['nodeScale'][:2]])
with (out/'Level001_分类与工单.csv').open('w',encoding='utf-8-sig',newline='') as stream:
 writer=csv.writer(stream);batch_count=max(map(len,quantities.values()));writer.writerow(['顺序','类别','库存','共享PNG数',*[f'第{i+1}批数量' for i in range(batch_count)],'成员样式'])
 for index,c in enumerate(categories):
  keys=[key for key in assets if any(r['assetKey']==key and r['kind']==c['kind'] for r in rows)];first=quantities[c['kind']][0]
  writer.writerow([index+1,c['name'],stock[c['kind']],len(keys),*quantities[c['kind']],*(['']*(batch_count-len(quantities[c['kind']]))),'、'.join(k.split('/')[-1] for k in keys)])
write(out/'Level001_实际出单顺序.json',orders)
if '--prune-unused' in sys.argv and removed:write(ROOT/'docs/generated/warehouse-resource-cleanup.json',{'removed':removed,'retained':retained,'scope':B.relative_to(ROOT).as_posix()})
print(json.dumps({k:v for k,v in report.items() if k not in ['assets','layers','orders','orderWaves']},ensure_ascii=False))
