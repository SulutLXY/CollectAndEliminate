"""Reconcile the saved restaurant prefab; never regenerate authored placements."""
from pathlib import Path
import collections, copy, csv, hashlib, json, math, shutil, subprocess, uuid, os
import cv2
import numpy as np
from PIL import Image
from asset_locations import prop_catalog, resolve_prop_asset

R=Path(__file__).resolve().parents[1]
B=R/'assets/bundles/LevelPart/level-restaurant'
PF=B/'prefabs/chapters/Level002.prefab'
NS=uuid.UUID('30fed8bb-4754-497d-866b-c8a5a3782467')
def read(p): return json.loads(p.read_text(encoding='utf-8'))
def write(p,v):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p): return p.relative_to(R).as_posix()
def components(n): return [prefab[r['__id__']] for r in n['_components']]
def visual_state(p):
    return [{k:copy.deepcopy(o.get(k)) for k in ('_name','_parent','_children','_active','_lpos','_lrot','_lscale')}
            for o in p if o.get('__type__')=='cc.Node']
def contour(p):
    im=Image.open(p).convert('RGBA');w,h=im.size
    cs,_=cv2.findContours(np.uint8(np.array(im.getchannel('A'))>90),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
    polys=[cv2.approxPolyDP(c,.5,True).reshape(-1,2) for c in cs if cv2.contourArea(c)>1]
    result=[[round(float(v),7) for x,y in c for v in (x/w,y/h)] for c in polys if len(c)>=3]
    assert result, p
    return result

original=PF.read_bytes();prefab=json.loads(original);before=visual_state(prefab)
prior_path=R/'configs/art/restaurant-prefab-inventory.json'
prior_inventory=read(prior_path) if prior_path.exists() else {}
same_revision=prior_inventory.get('authorityPrefabSHA256')==hashlib.sha256(original).hexdigest()
root=prefab[prefab[0]['data']['__id__']]
size=next(c for c in components(root) if c['__type__']=='cc.UITransform')['_contentSize']
design=[size['width'],size['height']]
cfg=read(R/'configs/levels/chapters/chapter-02.json');known={i['id']:i for i in cfg['items']}
by_key={i['assetKey']:i for i in cfg['items']}
policy=read(R/'configs/levels/restaurant-collection.json')
physical_catalog=prop_catalog()
frames={}
for path in (R/'assets').rglob('*.png.meta'):
    meta=read(path)
    for sub in meta.get('subMetas',{}).values():
        if sub.get('importer')=='sprite-frame': frames[sub['uuid']]=(Path(str(path)[:-5]),meta)
template=next(o for o in prefab if o.get('role')=='item')
tag=template['__type__'];seen=set();rows=[];items=[];copies=[];changes=[];assets={};furniture=[]
names={'glove':'glove','carton':'carton'}
styles={'051':'glove_gray','052':'glove_light_blue','056':'glove_yellow','058':'glove_fluorescent'}
def walk(index):
    n=prefab[index]
    assert n.get('_active',True), 'Inactive scene nodes require explicit classification: '+n['_name']
    cs=components(n);sprite=next((c for c in cs if c['__type__']=='cc.Sprite'),None)
    binding=next((c for c in cs if c.get('role')),None)
    if sprite and binding and binding.get('role')=='furniture':
        source,meta=frames[sprite['_spriteFrame']['__uuid__']]
        assert source.is_relative_to(B), 'Furniture must belong to this level: '+rel(source)
        key=source.relative_to(B/'textures').with_suffix('').as_posix()
        assert binding['assetKey']==key
        assets[key]=dict(assetKey=key,path='textures/'+key,file=rel(source),spriteFrame=sprite['_spriteFrame']['__uuid__'],textureSize=[meta['subMetas']['f9941']['userData'][k] for k in ('rawWidth','rawHeight')],instances=[binding['id']])
        furniture.append(dict(id=binding['id'],name=n['_name'],assetKey=key,role='furniture',nodeIndex=index))
    if sprite and (not binding or binding.get('role')=='item'):
        source,meta=frames[sprite['_spriteFrame']['__uuid__']]
        physical=next((a for a in physical_catalog if a['spriteFrame']==sprite['_spriteFrame']['__uuid__'] and not a['retired']),None)
        if source.is_relative_to(B) or physical:
            key=physical['assetKey'] if physical else source.relative_to(B/'textures').with_suffix('').as_posix()
            kind=physical['collectionKinds'][0] if physical and physical['collectionKinds'] else key.split('/')[1];assert kind in {c['kind'] for c in policy['categories']}
            old=known.get(binding and binding['id']) or by_key.get(key)
            assert old, 'Unknown local artwork needs a display name: '+key
            name=old['name'];ident=binding['id'] if binding else 'restaurant-'+source.stem
            shape=copy.deepcopy(old['shape'])
        else:
            category=source.parent.name;assert category in names, rel(source)
            kind=names[category]
            style=styles.get(source.stem.split('_')[1]) if category=='glove' else ('carton_sealed' if '封口' in source.stem else 'package_gray')
            assert style, source
            key=f'props/{kind}/shared/{style}';target=resolve_prop_asset(B/'textures'/f'{key}.png');key=target.relative_to(B/'textures').with_suffix('').as_posix()
            new_uuid=read(Path(str(target)+'.meta'))['uuid'] if target.exists() else str(uuid.uuid5(NS,rel(target)))
            if not any(c['file']==rel(target) for c in copies):
                newmeta=copy.deepcopy(meta);old_uuid=meta['uuid']
                newmeta=json.loads(json.dumps(newmeta,ensure_ascii=False).replace(old_uuid,new_uuid))
                for sub in newmeta.get('subMetas',{}).values(): sub['displayName']=style
                copies.append(dict(source=rel(source),file=rel(target),meta=newmeta,sha256=sha(source)))
            sprite['_spriteFrame']['__uuid__']=new_uuid+'@f9941'
            meta=next(c['meta'] for c in copies if c['file']==rel(target))
            name=source.stem.split('_')[-1].replace('认可','');ident='restaurant-'+style.replace('_','-')
            shape=contour(source);source=target
        base=ident;suffix=2
        while ident in seen: ident=f'{base}-{suffix}';suffix+=1
        if not binding:
            info=len(prefab)+1
            binding=copy.deepcopy(template);binding.update(node={'__id__':index},__prefab={'__id__':info},id=ident,assetKey=key)
            n['_components'].append({'__id__':len(prefab)});prefab.extend([binding,{'__type__':'cc.CompPrefabInfo','fileId':uuid.uuid5(NS,'binding:'+ident).hex[:22]}])
            changes.append(dict(node=n['_name'],action='add-binding',id=ident))
        elif binding['id']!=ident:
            changes.append(dict(node=n['_name'],action='deduplicate-id',old=binding['id'],id=ident))
        binding.update(id=ident,assetKey=key,role='item');seen.add(ident)
        item=dict(id=ident,name=name,kind=kind,assetKey=key,shape=shape);items.append(item)
        t=next(c for c in cs if c['__type__']=='cc.UITransform')
        rows.append(dict(**item,nodeIndex=index,nodeName=n['_name'],position=n['_lpos'],scale=n['_lscale'],rotation=n['_lrot'],size=t['_contentSize'],parent=n['_parent']))
        if key not in assets:
            assets[key]=dict(assetKey=key,path=os.path.relpath(source,B).replace('\\','/')[:-4],file=rel(source),spriteFrame=sprite['_spriteFrame']['__uuid__'],textureSize=[meta['subMetas']['f9941']['userData'][k] for k in ('rawWidth','rawHeight')],instances=[])
        assets[key]['instances'].append(ident)
    for child in n['_children']:walk(child['__id__'])
walk(prefab[0]['data']['__id__'])
assert visual_state(prefab)==before, 'Authored hierarchy or transforms changed'
stock=dict(collections.Counter(i['kind'] for i in items));quantities={};orders=[]
for kind,count in stock.items():
    previous=policy['orderQuantities'].get(kind,[])
    limits=policy.get('orderBatchSizeOverrides',{}).get(kind,policy['orderBatchSize'])
    minimum,maximum=limits['min'],limits['max']
    batches=max(math.ceil(count/maximum),min(len(previous),count//minimum))
    assert batches>0 and count>=minimum*batches,(kind,count)
    quantities[kind]=previous if sum(previous)==count else [count//batches+(i<count%batches) for i in range(batches)]
    orders.extend(dict(id=f'restaurant-{kind}-{i+1}',kind=kind,required=n) for i,n in enumerate(quantities[kind]))
priority=[k for k in policy['orderPriority'] if k in stock]
old_orders=cfg['orders']
if collections.Counter({k:sum(o['required'] for o in old_orders if o['kind']==k) for k in stock})==collections.Counter(stock):orders=old_orders
plan=subprocess.run(['node',str(R/'tools/lib/collection-prefab-layout.cjs')],input=json.dumps(dict(prefab=prefab,items=items,orders=orders,priority=priority,difficultyPolicy=policy.get('orderDesign'))),text=True,encoding='utf-8',capture_output=True,check=True)
solution=json.loads(plan.stdout);orders=solution['orders'];cfg.update(items=items,orders=orders)
cfg['story']['kindNames']={c['kind']:c['name'] for c in policy['categories'] if c['kind'] in stock}
cfg['story']['remark']='先收工单需要的物品，再移开挡住它们的上层物品。'
assert PF.read_bytes()==original, 'Prefab changed during sync; save and retry'
snapshot=R/'.tmp/restaurant-prefab-sync'/hashlib.sha256(original).hexdigest()[:12]
for p in (PF,R/'configs/levels/chapters/chapter-02.json',B/'configs/chapter-02.json'):
    target=snapshot/p.relative_to(R);target.parent.mkdir(parents=True,exist_ok=True)
    if not target.exists():shutil.copy2(p,target)
for c in copies:
    target=R/c['file'];target.parent.mkdir(parents=True,exist_ok=True)
    if target.exists():assert sha(target)==c['sha256'],target
    else:shutil.copy2(R/c['source'],target)
    write(Path(str(target)+'.meta'),c['meta'])
    for directory in (target.parent,target.parent.parent):
        meta=Path(str(directory)+'.meta')
        if not meta.exists():write(meta,dict(ver='1.2.0',importer='directory',imported=True,uuid=str(uuid.uuid5(NS,rel(directory))),files=[],subMetas={},userData={}))
write(PF,prefab);write(R/'configs/levels/chapters/chapter-02.json',cfg);write(B/'configs/chapter-02.json',cfg)
write(B/'configs/scene-items.json',dict(version=1,id='restaurant-level-002',items=items,stock=stock))
policy.update(sceneSize=design,layoutAuthority='scene-prefab',authorityPrefab=rel(PF),assetAuthority='scene-prefab',orderQuantities=quantities,orderSequence=[o['kind'] for o in orders],classificationAuthority='prop-catalog' if physical_catalog else 'texture-folder')
write(R/'configs/levels/restaurant-collection.json',policy)
for file in (R/'configs/levels/registry.json',R/'assets/bundles/LevelPart/level-config/configs/levels.json'):
    registry=read(file);entry=next(e for e in registry['levels'] if e['id']=='chapter-02');entry['designSize']=design;write(file,registry)
report=read(R/'docs/generated/restaurant-import.json')
bg=next(a for a in report['assets'] if a['assetKey'].startswith('backgrounds/'))
bg_path=B/(bg['path']+'.png');bg.update(file=rel(bg_path),textureSize=list(Image.open(bg_path).size))
report.update(sourceMode='saved-prefab-gameplay-sync',resourceAuthority='saved-prefab',designSize=design,collectibleInstances=len(items),placedInstances=len(items),sharedStyles=len(assets)+1,stock=stock,orders=orders,assets=[bg,*assets.values()],layers=rows,furniture=furniture,authorityPrefab=rel(PF),authorityPrefabSHA256=sha(PF))
report['sourcePSDIsHistorical']=True
write(R/'docs/generated/restaurant-import.json',report)
inventory=dict(version=2,authorityPrefab=rel(PF),authorityPrefabSHA256=sha(PF),designSize=design,collectibles=len(items),stock=stock,orders=orders,changes=changes,importedSharedAssets=[{k:v for k,v in c.items() if k!='meta'} for c in copies],removedFromGameplay=sorted(set(known)-seen),rows=rows,layoutPreserved=True,solution=solution)
inventory['furniture']=furniture
if same_revision:
    for field in ('changes','importedSharedAssets','removedFromGameplay'):inventory[field]=prior_inventory[field]
write(R/'configs/art/restaurant-prefab-inventory.json',inventory)
write(R/'docs/generated/restaurant-gameplay-sync.json',{k:v for k,v in inventory.items() if k!='rows'})
with (R/'docs/generated/restaurant-item-classification.csv').open('w',encoding='utf-8-sig',newline='') as file:
    writer=csv.writer(file);writer.writerow(['id','name','category','kind','assetKey','file','node','parentIndex','x','y','width','height','scaleX','scaleY','rotationZ','rotationW'])
    for row in rows:
        writer.writerow([row['id'],row['name'],cfg['story']['kindNames'][row['kind']],row['kind'],row['assetKey'],assets[row['assetKey']]['file'],row['nodeName'],row['parent']['__id__'],row['position']['x'],row['position']['y'],row['size']['width'],row['size']['height'],row['scale']['x'],row['scale']['y'],row['rotation']['z'],row['rotation']['w']])
with (R/'docs/generated/restaurant-order-sequence.csv').open('w',encoding='utf-8-sig',newline='') as file:
    writer=csv.writer(file);writer.writerow(['sequence','category','required','kind','orderId'])
    for index,order in enumerate(orders):writer.writerow([index+1,cfg['story']['kindNames'][order['kind']],order['required'],order['kind'],order['id']])
# Keep the production ledger useful for handoff while preserving edits to other levels.
CP=R/'configs/campaigns/human-unclaimed-v2';ledger=read(CP/'assets.json');ledger_frames={e.get('spriteFrame'):e for e in ledger['entries']}
base_entry=next(e for e in ledger['entries'] if e.get('kind')=='restaurant-texture')
for asset in assets.values():
    if asset['spriteFrame'] not in ledger_frames:
        e=copy.deepcopy(base_entry);e.update(id='restaurant-'+str(uuid.uuid5(NS,asset['assetKey']))[:12],name=next(i['name'] for i in [*items,*furniture] if i['assetKey']==asset['assetKey']),path=asset['file'],spriteFrame=asset['spriteFrame'],sourcePsd=None,reviewStatus='saved-prefab-classified')
        ledger['entries'].append(e);ledger_frames[e['spriteFrame']]=e
    if '/shared/' in asset['file']:ledger_frames[asset['spriteFrame']]['reviewStatus']='saved-prefab-classified'
    ledger_frames[asset['spriteFrame']]['path']=asset['file']
write(CP/'assets.json',ledger)
folder=CP/'levels/level-002';props=read(folder/'props.json')
props['instances']=[dict(id=i['id'],assetKey=i['assetKey'],assetId=ledger_frames[assets[i['assetKey']]['spriteFrame']]['id'],categoryKind=i['kind'],role='item',shape=i['shape']) for i in items]
props['categories']=[dict(id='restaurant-category-'+cat['kind'],kind=cat['kind'],name=cat['name'],instanceCount=stock.get(cat['kind'],0),orderQuantity=stock.get(cat['kind'],0),assetIds=[ledger_frames[a['spriteFrame']]['id'] for a in assets.values() if a['assetKey'].startswith('props/'+cat['kind']+'/')],variants=[],matchingPolicy='primary-kind',layoutStatus='assembled',notes='按用户指定11类收集；保留原位置、尺寸、镜像及层级。') for cat in policy['categories']]
write(folder/'props.json',props)
level=read(folder/'level.json');level['orderWaves']=[dict(id='staggered-schedule',orders=orders)];level['completion'].update(collectibleCount=len(items),requiredCategories=[cat['id'] for cat in props['categories']]);write(folder/'level.json',level)
scene=read(folder/'scene.json');scene['designSize']=design;scene['layoutAuthority']=rel(PF);write(folder/'scene.json',scene)
print(json.dumps(dict(collectibles=len(items),stock=stock,designSize=design,orders=len(orders),sharedTexturesCopied=len(copies),bindingChanges=len(changes),peakTray=solution['peakTray'],layoutPreserved=True)))
