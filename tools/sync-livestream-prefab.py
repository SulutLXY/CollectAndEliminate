"""Prepare/apply the approved Level003 classification without regenerating its layout."""
from pathlib import Path
import argparse,collections,copy,csv,hashlib,json,shutil,uuid,os
import cv2,numpy as np
from PIL import Image
from asset_locations import prop_catalog, resolve_prop_asset
R=Path(__file__).resolve().parents[1];B=R/'assets/bundles/LevelPart/level-livestream';PF=B/'prefabs/chapters/Level003.prefab'
PLAN=R/'.tmp/livestream-gameplay-plan.json';SOLUTION=R/'.tmp/livestream-easy-orders.json';NS=uuid.UUID('9a890361-a218-4bd4-b520-f691f8cb01ea')
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def write(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p):return p.relative_to(R).as_posix()
def visual(p):return [{k:copy.deepcopy(o.get(k)) for k in ('_name','_parent','_children','_active','_lpos','_lrot','_lscale','_euler')} for o in p if o.get('__type__')=='cc.Node']
arg=argparse.ArgumentParser();arg.add_argument('--apply',action='store_true');args=arg.parse_args()
if not args.apply:
    original=PF.read_bytes();prefab=json.loads(original);before=visual(prefab);approved=read(R/'configs/levels/livestream-classification.json');old=read(R/'docs/generated/livestream-prop-classification-review.json')
    physical_catalog=prop_catalog();category_by_frame={i['spriteFrame']:i for i in approved['items']}
    for item in approved['items']:
        if item.get('sourceSpriteFrame'):category_by_frame[item['sourceSpriteFrame']]=item
    review_by_frame={i['frame']:i for i in old['items']};names={c['kind']:c['name'] for c in approved['categories']};frames={}
    for f in (R/'assets').rglob('*.png.meta'):
        m=read(f)
        if 'f9941' in m.get('subMetas',{}):frames[m['subMetas']['f9941']['uuid']]=(Path(str(f)[:-5]),m)
    root=prefab[prefab[0]['data']['__id__']];size=next(prefab[c['__id__']] for c in root['_components'] if prefab[c['__id__']]['__type__']=='cc.UITransform')['_contentSize'];design=[size['width'],size['height']]
    template=next(o for o in prefab if o.get('role')=='item');seen=set();items=[];rows=[];assets={};moves={};copies={};changes=[];contours={}
    def walk(index):
        n=prefab[index];assert n.get('_active',True),'Inactive node needs explicit treatment: '+n['_name'];cs=[prefab[c['__id__']] for c in n.get('_components',[])];sprite=next((c for c in cs if c['__type__']=='cc.Sprite'),None);binding=next((c for c in cs if c.get('role')),None)
        if sprite:
            frame=sprite['_spriteFrame']['__uuid__'];source,meta=frames[frame];source_frame=frame
            if binding and binding['role']=='background':kind=None;key=binding['assetKey'];target=source;ident=binding['id'];name=n['_name']
            else:
                classification=category_by_frame.get(frame);review=review_by_frame.get(frame)
                if classification:kind=classification['kind'];name=classification['name']
                elif '钥匙' in source.stem:kind='key';name=source.stem
                else:raise AssertionError('Unknown new artwork needs a category: '+rel(source))
                assert kind in names and kind!='measuring_cup'
                physical=next((a for a in physical_catalog if a['spriteFrame']==source_frame and not a['retired']),None);folder_type=physical['type'] if physical else kind
                if physical and source.is_relative_to(R/'assets/Props'):
                    key=physical['assetKey'];target=source
                elif source.is_relative_to(B):
                    parts=source.relative_to(B/'textures').parts;assert parts[0]=='props';key='/'.join(['props',folder_type,*parts[2:]])[:-4];target=B/'textures'/f'{key}.png'
                    if source!=target:moves[rel(source)]=dict(file=rel(target),sha256=sha(source),uuid=meta['uuid'])
                else:
                    key=f'props/{folder_type}/imported/{kind}_{meta["uuid"].replace("-","")[:12]}';target=resolve_prop_asset(B/'textures'/f'{key}.png');key=target.relative_to(B/'textures').with_suffix('').as_posix();new_uuid=read(Path(str(target)+'.meta'))['uuid'] if target.exists() else str(uuid.uuid5(NS,rel(target)))
                    new_meta=json.loads(json.dumps(meta,ensure_ascii=False).replace(meta['uuid'],new_uuid))
                    for sub in new_meta['subMetas'].values():sub['displayName']=target.stem
                    copies[rel(target)]=dict(source=rel(source),sha256=sha(source),meta=new_meta);meta=new_meta;frame=new_uuid+'@f9941';sprite['_spriteFrame']['__uuid__']=frame
                file_id=prefab[n['_prefab']['__id__']]['fileId'];ident=binding['id'] if binding else f'level003-{kind}-'+uuid.uuid5(NS,file_id).hex[:8];base=ident;suffix=2
                while ident in seen:ident=f'{base}-{suffix}';suffix+=1
                if not binding:
                    ci=len(prefab);binding=copy.deepcopy(template);binding.update(node={'__id__':index},__prefab={'__id__':ci+1},id=ident,assetKey=key,role='item');n['_components'].append({'__id__':ci});prefab.extend([binding,{'__type__':'cc.CompPrefabInfo','fileId':uuid.uuid5(NS,'binding:'+file_id).hex[:22]}]);changes.append(dict(action='add-binding',node=n['_name'],id=ident))
                elif binding['id']!=ident:changes.append(dict(action='deduplicate-id',node=n['_name'],old=binding['id'],id=ident))
                binding.update(id=ident,assetKey=key,role='item');seen.add(ident)
                if source_frame not in contours:
                    im=Image.open(source).convert('RGBA');w,h=im.size;cs2,_=cv2.findContours(np.uint8(np.array(im.getchannel('A'))>90),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE);polys=[cv2.approxPolyDP(c,.5,True).reshape(-1,2) for c in cs2 if cv2.contourArea(c)>1];shape=[[round(float(v),7) for x,y in c for v in (x/w,y/h)] for c in polys if len(c)>=3];assert shape;contours[source_frame]=shape
                item=dict(id=ident,assetKey=key,kind=kind,name=name,shape=contours[source_frame]);items.append(item)
            if key not in assets:assets[key]=dict(assetKey=key,path=os.path.relpath(target,B).replace('\\','/')[:-4],file=rel(target),sourceFile=rel(source),spriteFrame=frame,sourceFrame=source_frame,textureSize=list(Image.open(source).size),instances=[])
            assets[key]['instances'].append(ident);ui=next(c for c in cs if c['__type__']=='cc.UITransform');rows.append(dict(id=ident,assetKey=key,kind=kind,name=name,nodeName=n['_name'],role=binding['role'],nodeIndex=index,nodeFileId=prefab[n['_prefab']['__id__']]['fileId'],position=n['_lpos'],rotation=n['_lrot'],scale=n['_lscale'],size=ui['_contentSize'],parent=n['_parent'],spriteFrame=frame,shape=contours.get(source_frame)))
        for child in n.get('_children',[]):walk(child['__id__'])
    walk(prefab[0]['data']['__id__']);assert visual(prefab)==before;assert PF.read_bytes()==original
    stock=dict(collections.Counter(i['kind'] for i in items));categories=[dict(kind=k,name=v,count=stock[k]) for k,v in names.items() if stock.get(k)];overrides={k:dict(min=n,max=n) for k,n in stock.items() if n<3}
    plan=dict(sourcePrefab=rel(PF),sourceSHA256=hashlib.sha256(original).hexdigest(),prefab=prefab,items=items,rows=rows,assets=list(assets.values()),moves=moves,copies=copies,changes=changes,designSize=design,stock=stock,categories=categories,orderBatchSize=dict(min=3,max=7),orderBatchSizeOverrides=overrides)
    write(PLAN,plan);print(json.dumps(dict(prepared=True,collectibles=len(items),categories=len(categories),stock=stock,addBindings=sum(c['action']=='add-binding' for c in changes),duplicateIDsFixed=sum(c['action']=='deduplicate-id' for c in changes),localImagesMoved=len(moves),foreignImagesCopied=len(copies),smallOrderOverrides=overrides),ensure_ascii=False));raise SystemExit(0)

plan=read(PLAN);solution=read(SOLUTION);assert solution['sourceSHA256']==plan['sourceSHA256'];already_applied=read(PF)==plan['prefab'];assert sha(PF)==plan['sourceSHA256'] or already_applied,'Saved prefab changed; prepare and design again';assert solution['validation']['losses']==0 and solution['validation']['worstPeak']<=4
snapshot=R/'.tmp/livestream-gameplay-backup'/plan['sourceSHA256'][:12]
changed=[PF,R/'configs/levels/chapters/chapter-03.json',B/'configs/chapter-03.json',B/'configs/scene-items.json',R/'configs/levels/livestream-collection.json',R/'configs/levels/livestream-classification.json',R/'docs/generated/livestream-import.json',R/'configs/campaigns/human-unclaimed-v2/assets.json',*list((R/'configs/campaigns/human-unclaimed-v2/levels/level-003').glob('*.json'))]
for f in changed:
    if f.exists():
        t=snapshot/f.relative_to(R);t.parent.mkdir(parents=True,exist_ok=True)
        if not t.exists():shutil.copy2(f,t)
def directories(folder):
    folder.mkdir(parents=True,exist_ok=True)
    while folder!=B/'textures':
        m=Path(str(folder)+'.meta')
        if not m.exists():write(m,dict(ver='1.2.0',importer='directory',imported=True,uuid=str(uuid.uuid5(NS,rel(folder))),files=[],subMetas={},userData={}))
        folder=folder.parent
for source,move in plan['moves'].items():
    src=R/source;dst=R/move['file'];assert src.resolve().is_relative_to((B/'textures').resolve()) and dst.resolve().is_relative_to((B/'textures').resolve())
    if not src.exists():assert dst.exists() and sha(dst)==move['sha256'] and read(Path(str(dst)+'.meta'))['uuid']==move['uuid'];continue
    assert sha(src)==move['sha256'] and not dst.exists();directories(dst.parent);src.rename(dst);Path(str(src)+'.meta').rename(Path(str(dst)+'.meta'))
for target,copy_asset in plan['copies'].items():
    dst=R/target;assert sha(R/copy_asset['source'])==copy_asset['sha256'],'Source image changed; prepare again';directories(dst.parent)
    if dst.exists():assert sha(dst)==copy_asset['sha256']
    else:shutil.copy2(R/copy_asset['source'],dst)
    write(Path(str(dst)+'.meta'),copy_asset['meta'])
assert sha(PF)==plan['sourceSHA256'] or read(PF)==plan['prefab'];write(PF,plan['prefab']);final_hash=sha(PF)
cfg=read(R/'configs/levels/chapters/chapter-03.json');cfg.update(items=plan['items'],orders=solution['orders']);cfg['story']['kindNames']={c['kind']:c['name'] for c in plan['categories']};cfg['story']['remark']='先收工单需要的物品，再移开挡住它们的上层物品。'
cfg['story']['intro'][0]['text']='第三张搬家单，书本、衣物和餐具分开搬，其他物件照工单交付。先把容易拿到的搬走，再整理被压住的。'
write(R/'configs/levels/chapters/chapter-03.json',cfg);write(B/'configs/chapter-03.json',cfg);write(B/'configs/scene-items.json',dict(version=1,id='livestream-level-003',items=cfg['items'],stock=plan['stock']))
policy=read(R/'configs/levels/livestream-collection.json');policy.update(sceneSize=plan['designSize'],layoutAuthority='user-edited-prefab',authorityPrefab=rel(PF),authorityPrefabSHA256=final_hash,classificationAuthority='prop-catalog' if prop_catalog() else 'approved-category-and-texture-folder',classificationManifest='configs/levels/livestream-classification.json',categories=plan['categories'],orderBatchSize=plan['orderBatchSize'],orderBatchSizeOverrides=plan['orderBatchSizeOverrides'],orderQuantities=solution['quantities'],orderPriority=list(dict.fromkeys(o['kind'] for o in cfg['orders'])),orderSequence=[o['kind'] for o in cfg['orders']],orderDesign=dict(mode='easy',maxPeakTray=4,validationSeeds=2048,validationSeedStart=9401001),sourcePSDIsHistorical=True);write(R/'configs/levels/livestream-collection.json',policy)
row_by_id={r['id']:r for r in plan['rows']};asset_by_key={a['assetKey']:a for a in plan['assets']}
manifest=dict(version=2,levelId='chapter-03',status='configured',authorityPrefab=rel(PF),authorityPrefabSHA256=final_hash,categories=plan['categories'],items=[dict(id=i['id'],name=i['name'],kind=i['kind'],assetKey=i['assetKey'],spriteFrame=row_by_id[i['id']]['spriteFrame'],sourceSpriteFrame=asset_by_key[i['assetKey']]['sourceFrame'],nodeFileId=row_by_id[i['id']]['nodeFileId']) for i in cfg['items']],removedItems=['level003-028','level003-061','level003-113']);write(R/'configs/levels/livestream-classification.json',manifest)
write(R/'docs/generated/livestream-prop-classification-review.json',dict(authorityPrefab=rel(PF),authorityPrefabSHA256=final_hash,classificationStatus='configured',categories=len(plan['categories']),placedProps=len(cfg['items']),boundNodes=len(cfg['items']),unboundNodes=0,duplicateIDs=[],summary=plan['categories'],items=[dict(r,frame=r['spriteFrame'],itemName=r['name'],proposedCategory=cfg['story']['kindNames'][r['kind']]) for r in plan['rows'] if r['role']=='item']))
report=read(R/'docs/generated/livestream-import.json');report.update(sourceMode='approved-prefab-gameplay-v6',resourceAuthority='saved-prefab',sourcePSDIsHistorical=True,authorityPrefabSHA256=final_hash,designSize=plan['designSize'],collectibleInstances=len(cfg['items']),sharedStyles=len(plan['assets']),stock=plan['stock'],orders=cfg['orders'],assets=plan['assets'],layers=plan['rows'],layoutPreserved=True);write(R/'docs/generated/livestream-import.json',report)
CP=R/'configs/campaigns/human-unclaimed-v2';ledger=read(CP/'assets.json');by_frame={e.get('spriteFrame'):e for e in ledger['entries']};template=next(e for e in ledger['entries'] if e.get('kind')=='livestream-texture')
for a in plan['assets']:
    entry=by_frame.get(a['spriteFrame'])
    if not entry:entry=copy.deepcopy(template);entry.update(id='livestream-'+uuid.uuid5(NS,a['assetKey']).hex[:12],spriteFrame=a['spriteFrame'],name=a['assetKey'],sourcePsd=None);ledger['entries'].append(entry);by_frame[a['spriteFrame']]=entry
    entry.update(path=a['file'],reviewStatus='approved-current-prefab')
write(CP/'assets.json',ledger);assets={a['assetKey']:a for a in plan['assets']};folder=CP/'levels/level-003';props=read(folder/'props.json');props['instances']=[dict(id=i['id'],assetKey=i['assetKey'],assetId=by_frame[assets[i['assetKey']]['spriteFrame']]['id'],categoryKind=i['kind'],role='item',shape=i['shape']) for i in cfg['items']];props['categories']=[dict(id='livestream-category-'+c['kind'],kind=c['kind'],name=c['name'],assetIds=list(dict.fromkeys(i['assetId'] for i in props['instances'] if i['categoryKind']==c['kind'])),variants=[],instanceCount=c['count'],orderQuantity=c['count'],matchingPolicy='primary-kind',layoutStatus='assembled') for c in plan['categories']];write(folder/'props.json',props)
level=read(folder/'level.json');level['orderWaves']=[dict(id='easy-schedule',orders=cfg['orders'])];level['completion'].update(collectibleCount=len(cfg['items']),requiredCategories=[c['id'] for c in props['categories']]);write(folder/'level.json',level)
solution.update(authorityPrefab=rel(PF),authorityPrefabSHA256=final_hash,layoutPreserved=True,bindingChanges=plan['changes']);write(R/'docs/generated/livestream-order-design.json',solution)
write(R/'docs/generated/livestream-gameplay-sync.json',dict(authorityPrefab=rel(PF),authorityPrefabSHA256=final_hash,sourcePrefabSHA256=plan['sourceSHA256'],collectibles=len(cfg['items']),stock=plan['stock'],changes=plan['changes'],moved=plan['moves'],copied=[dict(file=k,source=v['source'],sha256=v['sha256']) for k,v in plan['copies'].items()],layoutPreserved=True))
for name,header,rows in [('livestream-prop-classification-review.csv',['物品ID','分类','物品名称','资源路径'],[[i['id'],cfg['story']['kindNames'][i['kind']],i['name'],assets[i['assetKey']]['file']] for i in cfg['items']]),('livestream-prop-category-counts.csv',['分类','数量'],[[c['name'],c['count']] for c in plan['categories']]),('livestream-order-sequence.csv',['顺序','分类','数量','工单ID'],[[j+1,cfg['story']['kindNames'][o['kind']],o['required'],o['id']] for j,o in enumerate(cfg['orders'])])]:
    with (R/'docs/generated'/name).open('w',encoding='utf-8-sig',newline='') as f:w=csv.writer(f);w.writerow(header);w.writerows(rows)
print(json.dumps(dict(applied=True,collectibles=len(cfg['items']),categories=len(plan['categories']),orders=len(cfg['orders']),peakTray=solution['hint']['peakTray'],validation=solution['validationSummary']),ensure_ascii=False))
