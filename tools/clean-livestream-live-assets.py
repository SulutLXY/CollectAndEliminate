"""Prune Level003 to its live prefab and replace one clothes pile by two garments."""
from pathlib import Path
import argparse,collections,copy,hashlib,json,math,shutil
import cv2,numpy as np
from PIL import ImageDraw,ImageFont
R=Path(__file__).resolve().parents[1]
exec(compile((R/'tools/import-ui-psd.py').read_text(encoding='utf-8').split('\nPAGES=')[0],str(R/'tools/import-ui-psd.py'),'exec'))
from psd_tools.api.layers import Group,PixelLayer
O=R/'outputs/Level003_预设清理与衣物拆分';B=R/'assets/bundles/LevelPart/level-livestream';PF=B/'prefabs/chapters/Level003.prefab';PROD=R/'configs/campaigns/human-unclaimed-v2';T=(B/'textures').resolve()
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p):return p.relative_to(R).as_posix()
arg=argparse.ArgumentParser();arg.add_argument('--apply',action='store_true');args=arg.parse_args()
inv=read(O/'当前预设与素材清单.json');split=read(O/'拆分衣物清单.json');report=read(R/'docs/generated/livestream-import.json');assert sha(PF)==inv['prefabSHA256'],'User prefab changed; inventory the latest saved version first.'
assert report['sourceMode']=='complete-livingroom-atlases-v3' and inv['collectibles']==97
assert all(r['active'] and r['role'] in ('item','background') for r in inv['rows'])
oldassets={a['assetKey']:a for a in report['assets']};wanted={r['assetKey'] for r in inv['rows']};oldkey=split['oldAssetKey'];assert oldkey in wanted
ledger=read(PROD/'assets.json');byframe={e.get('spriteFrame'):e for e in ledger['entries']};chars='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/'
def aliases(uuid):
    raw=uuid.replace('-','');result={uuid}
    for start in (2,5):
        text=raw[:start]
        for j in range(start,32,3):
            n=int(raw[j:j+3],16);text+=chars[n>>6]+chars[n&63]
        result.add(text)
    return result
external=[];owned={PF,R/'configs/levels/chapters/chapter-03.json',R/'configs/levels/livestream-collection.json',R/'configs/art/livestream-sprite-revision.json',PROD/'assets.json'}
for folder in (R/'assets',R/'configs'):
    for p in folder.rglob('*'):
        if p.suffix.lower() not in ('.prefab','.scene','.json','.anim','.mtl','.ts','.atlas','.pac','.plist','.meta'):continue
        if p in owned or p.is_relative_to(B/'configs') or p.is_relative_to(PROD/'levels/level-003') or (p.is_relative_to(T) and p.name.endswith('.png.meta')):continue
        external.append((rel(p),p.read_text(encoding='utf-8',errors='replace')))
removed=[];shared=[]
for key,a in oldassets.items():
    if key in wanted and key!=oldkey:continue
    p=R/a['file'];m=read(Path(str(p)+'.meta'));entry=byframe.get(a['spriteFrame']);tokens=aliases(m['uuid'])|{key,a['file']}
    if entry:tokens.add(entry['id'])
    refs=[name for name,text in external if any(t in text for t in tokens)];reuse=[e['id'] for e in ledger['entries'] if entry and e.get('reuseOf')==entry['id']]
    record=dict(file=a['file'],assetKey=key,uuid=m['uuid'],spriteFrame=a['spriteFrame'],sha256=sha(p),bytes=p.stat().st_size,reason='superseded-clothes-stack' if key==oldkey else 'not-in-current-prefab')
    if refs or reuse:shared.append(dict(**record,references=refs,reusers=reuse))
    else:removed.append(record)
assert not shared,('Shared assets require preservation; reconcile before migration',shared)
summary=dict(authorityPrefab=rel(PF),authorityPrefabBefore=sha(PF),backup=inv['snapshot'],removedUnusedPNGs=sum(x['reason']=='not-in-current-prefab' for x in removed),removedSupersededPNGs=sum(x['reason']=='superseded-clothes-stack' for x in removed),removedMetaFiles=len(removed),removedBytes=sum(x['bytes'] for x in removed),removed=removed,retainedShared=shared,oldCollectibles=97,newCollectibles=98,newGarments=2)
if not args.apply:print(json.dumps({k:v for k,v in summary.items() if k!='removed'},ensure_ascii=True,indent=2));raise SystemExit(0)
assert summary['removedUnusedPNGs']==20 and summary['removedSupersededPNGs']==1
pf=read(PF);before=copy.deepcopy(pf);bindings={b['id']:b for b in pf if b.get('role')};oldbinding=bindings['level003-023'];oldnode=pf[oldbinding['node']['__id__']];assert not oldnode['_children'];parent=pf[oldnode['_parent']['__id__']]
ownedrefs=[oldbinding['node']['__id__'],oldnode['_prefab']['__id__']]
for r in oldnode['_components']:
    ownedrefs.append(r['__id__']);c=pf[r['__id__']]
    if c.get('__prefab'):ownedrefs.append(c['__prefab']['__id__'])
ownedrefs=sorted(set(ownedrefs));base=len(pf);mapping={j:base+n for n,j in enumerate(ownedrefs)}
def clone(value):
    if isinstance(value,list):return [clone(v) for v in value]
    if isinstance(value,dict):
        out={k:clone(v) for k,v in value.items()}
        if '__id__' in out and out['__id__'] in mapping:out['__id__']=mapping[out['__id__']]
        if 'fileId' in out:out['fileId']=uid('level003-clothes-beige-'+out['fileId']).replace('-','')[:22]
        return out
    return value
pf.extend(clone(before[j]) for j in ownedrefs);newnode=pf[mapping[oldbinding['node']['__id__']]];newbinding=pf[mapping[next(j for j in ownedrefs if before[j].get('id')=='level003-023')]];newid=split['items'][1]['id'];newbinding['id']=newid;bindings[newid]=newbinding
pos=next(j for j,r in enumerate(parent['_children']) if r['__id__']==oldbinding['node']['__id__']);parent['_children'].insert(pos,{'__id__':mapping[oldbinding['node']['__id__']]})
cfg=read(R/'configs/levels/chapters/chapter-03.json');olddefs={i['id']:i for i in cfg['items']};defs={};assets={k:copy.deepcopy(a) for k,a in oldassets.items() if k in wanted and k!=oldkey};shapes={}
for art in split['items']:
    im=Image.open(R/art['png']).convert('RGBA');target=B/'textures'/(art['assetKey']+'.png');dirs(target.parent);shutil.copyfile(R/art['png'],target);frame=image_meta(target,im.size);m=read(Path(str(target)+'.meta'));m['userData']['fixAlphaTransparencyArtifacts']=True;m['subMetas']['f9941']['userData']['packable']=False;m['subMetas']['6c48a']['userData']['mipfilter']='linear';write(Path(str(target)+'.meta'),m)
    b=bindings[art['id']];node=pf[b['node']['__id__']];sprite=next(pf[r['__id__']] for r in node['_components'] if pf[r['__id__']]['__type__']=='cc.Sprite');b['assetKey']=art['assetKey'];sprite['_spriteFrame']['__uuid__']=frame;node['_name']=f'{art["index"]:03d}_{art["name"]}'
    contours,_=cv2.findContours(np.uint8(np.array(im.getchannel('A'))>90),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE);polys=[cv2.approxPolyDP(c,.5,True).reshape(-1,2) for c in contours if cv2.contourArea(c)>1];shape=[[round(float(v),7) for x,y in p for v in (x/im.width,y/im.height)] for p in polys if len(p)>=3];assert shape;shapes[art['id']]=shape
    item=copy.deepcopy(olddefs['level003-023']);item.update(id=art['id'],name=art['name'],assetKey=art['assetKey'],shape=shape);defs[art['id']]=item
    assets[art['assetKey']]=dict(assetKey=art['assetKey'],path=target.relative_to(B).with_suffix('').as_posix(),file=rel(target),spriteFrame=frame,nativePsdLayer=art['assetKey'],textureSize=list(im.size),exportPNG=art['png'],masterPNG=art['masterPNG'],pixelSHA256=hashlib.sha256(im.tobytes()).hexdigest(),instances=[art['id']])
# Traverse the updated hierarchy rather than relying on stale prefab array entries.
source_rows={r['nodeIndex']:r for r in inv['rows']};source_rows[newbinding['node']['__id__']]=copy.deepcopy(source_rows[oldbinding['node']['__id__']]);current=[]
def walk(i):
    n=pf[i];b=next((pf[c['__id__']] for c in n['_components'] if pf[c['__id__']].get('role')),None)
    if i in source_rows:
        r=copy.deepcopy(source_rows[i]);r.update(id=b['id'],assetKey=b['assetKey'],nodeName=n['_name'],nodeIndex=i,frame=assets[b['assetKey']]['spriteFrame'],file=assets[b['assetKey']]['file'],asset=assets[b['assetKey']]);current.append(r)
        if r['role']=='item' and b['id'] not in defs:defs[b['id']]=copy.deepcopy(olddefs[b['id']])
    for c in n['_children']:walk(c['__id__'])
walk(pf[0]['data']['__id__']);liveitems=[r for r in current if r['role']=='item'];assert len(liveitems)==98
rows=[]
for r in liveitems:
    item=defs[r['id']];row=copy.deepcopy(r['prior']);row.update(id=r['id'],name=item['name'],nodeName=r['nodeName'],sourceLayer=r['nodeName'],assetKey=r['assetKey'],nativePsdLayer=r['assetKey'],kind=item['kind'],box=r['box'],rotationDegrees=r['rotation']['z'],authoredSize=r['size'],nodeScale=r['scale'],shape=item['shape'],partial=False)
    if r['id']==newid:row['index']=split['items'][1]['index']
    rows.append(row)
cfg['items']=[defs[r['id']] for r in liveitems];stock=dict(collections.Counter(i['kind'] for i in cfg['items']));quantities={}
for kind,n in stock.items():
    count=math.ceil(n/7);q,extra=divmod(n,count);quantities[kind]=[q+(j>=count-extra) for j in range(count)];assert min(quantities[kind])>=3
todo=copy.deepcopy(quantities);orders=[]
while any(todo.values()):
    choices=[k for k,v in todo.items() if v and k not in [o['kind'] for o in orders[-2:]]];assert choices;kind=max(choices,key=lambda k:len(todo[k]));batch=len(quantities[kind])-len(todo[kind])+1;orders.append(dict(id=f'livingroom-{kind}-{batch}',kind=kind,required=todo[kind].pop(0)))
cfg['orders']=orders;W,H=inv['sceneSize'];images={k:Image.open(R/a['file']).convert('RGBA') for k,a in assets.items()};bgkey=report['backgroundAssetKey'];background_hash=sha(R/assets[bgkey]['file']);historical_source=report['sourcePSD'];historical_sha=sha(R/historical_source)
psd=PSDImage.new('RGB',(W,H));hi=Group.new(psd,'80_当前道具高清母版_隐藏');hi.visible=False
for a in assets.values():
    a['nativePsdLayer']=a['assetKey'];a['pixelSHA256']=hashlib.sha256(images[a['assetKey']].tobytes()).hexdigest()
    if a['assetKey']!=bgkey:PixelLayer.frompil(Image.open(R/a.get('masterPNG',a['file'])).convert('RGBA'),hi,name=a['assetKey'])
runtime=Group.new(psd,'81_项目尺寸PNG母版_隐藏');runtime.visible=False
for key,im in images.items():PixelLayer.frompil(im,runtime,name=key)
scene=Group.new(psd,'90_用户当前预设_两件独立衣物');canvas=Image.new('RGBA',(W,H))
for r in current:
    im=images[r['assetKey']];inverse=np.linalg.inv(np.array(r['matrix']));warped=im.transform((W,H),Image.Transform.AFFINE,tuple(inverse[:2,:].ravel()),Image.Resampling.BICUBIC);box=warped.getchannel('A').getbbox()
    if r['active'] and box:canvas.alpha_composite(warped);PixelLayer.frompil(warped.crop(box),scene,name=r['nodeName'],left=box[0],top=box[1])
for layer in psd.descendants():layer.name=layer.name
source=O/'Level003_2000_当前预设与独立衣物.psd';psd.save(source);source_hash=sha(source);canvas.convert('RGB').save(O/'Level003_清理与拆分后.png')
# Check preservation before changing serialized project files.
for j,obj in enumerate(before):
    if obj.get('__type__')=='cc.Node':
        actual=copy.deepcopy(pf[j]);expected=copy.deepcopy(obj)
        if j==oldbinding['node']['__id__']:actual['_name']=expected['_name']
        if j==oldnode['_parent']['__id__']:actual['_children']=[c for c in actual['_children'] if c['__id__']!=newbinding['node']['__id__']]
        assert actual==expected,('Unexpected user node change',j)
    if obj.get('__type__')=='cc.UITransform':assert pf[j]==obj
assert sha(PF)==inv['prefabSHA256'],'Prefab was edited while staging; do not overwrite the new edit.'
write(PF,pf);write(R/'configs/levels/chapters/chapter-03.json',cfg);write(B/'configs/chapter-03.json',cfg);si=read(B/'configs/scene-items.json');si.update(items=cfg['items'],stock=stock);write(B/'configs/scene-items.json',si)
policy=read(R/'configs/levels/livestream-collection.json');policy.update(sourcePSD=rel(source),sourceSHA256=source_hash,artWorkflow=split['version'],orderQuantities=quantities,orderPriority=list(stock),layoutAuthority='user-edited-prefab',authorityPrefab=rel(PF),authorityPrefabSHA256=sha(PF));write(R/'configs/levels/livestream-collection.json',policy)
# Re-read the shared ledger here so unrelated edits in other levels are retained.
ledger=read(PROD/'assets.json');removed_paths={r['file'] for r in removed};ledger['entries']=[e for e in ledger['entries'] if e.get('path') not in removed_paths]
for art in split['items']:
    a=assets[art['assetKey']];ledger['entries'].append(dict(id='livestream-'+uid(a['assetKey'])[:12],kind='livestream-texture',name=a['assetKey'],path=a['file'],status='imported',required=True,reuseOf=None,reviewStatus='independent-garment-reviewed',spriteFrame=a['spriteFrame'],sourcePsd=rel(source)))
write(PROD/'assets.json',ledger);idmap={e.get('spriteFrame'):e['id'] for e in ledger['entries']};folder=PROD/'levels/level-003';props=read(folder/'props.json');props['instances']=[dict(id=r['id'],assetKey=r['assetKey'],assetId=idmap[assets[r['assetKey']]['spriteFrame']],categoryKind=r['kind'],role='item',shape=r['shape']) for r in rows]
props['categories']=[dict(c,assetIds=[idmap[a['spriteFrame']] for k,a in assets.items() if k.startswith('props/'+c['kind']+'/')],instanceCount=stock[c['kind']],orderQuantity=stock[c['kind']],notes='用户当前预设；旧衣物堆拆成两件独立衣物。') for c in props['categories'] if c['kind'] in stock];write(folder/'props.json',props)
level=read(folder/'level.json');level['orderWaves']=[dict(id='staggered-schedule',orders=orders)];level['completion'].update(collectibleCount=98,requiredCategories=[c['id'] for c in props['categories']]);write(folder/'level.json',level);sc=read(folder/'scene.json');sc['sourcePsd']=rel(source);write(folder/'scene.json',sc)
for entry in removed:
    p=(R/entry['file']).resolve();assert p.is_relative_to(T) and sha(p)==entry['sha256'];p.unlink();Path(str(p)+'.meta').unlink()
for p in sorted(T.rglob('*'),key=lambda x:len(x.parts),reverse=True):
    if p.is_dir() and not any(p.iterdir()):
        assert p.resolve().is_relative_to(T);p.rmdir();meta_path=Path(str(p)+'.meta')
        if meta_path.exists():meta_path.unlink()
report.update(sourceMode=split['version'],sourcePSD=rel(source),sourceSHA256=source_hash,previousArtworkPSD=historical_source,previousArtworkSHA256=historical_sha,authorityPrefab=rel(PF),authorityPrefabSHA256=sha(PF),
    layoutAuthority='user-edited-prefab',assets=list(assets.values()),layers=rows,collectibleInstances=98,sharedStyles=len(assets),stock=stock,orders=orders,partialLayers=0,redrawnInstances=2,unchangedInstances=96,
    outputDirectory=rel(O),textureBytes=sum((R/a['file']).stat().st_size for a in assets.values()),removedByCurrentPrefab=[r for r in removed if r['reason']=='not-in-current-prefab'],removedSuperseded=[r for r in removed if r['reason']=='superseded-clothes-stack'],
    historicalCompleteAtlases=report.get('atlases',[]),atlases=[dict(file=split['atlas'],count=2,role='garment-split')],cleanupInventory=rel(O/'当前预设与素材清单.json'),splitInventory=rel(O/'拆分衣物清单.json'))
write(R/'docs/generated/livestream-import.json',report);write(R/'configs/art/livestream-sprite-revision.json',dict(version=split['version'],sourceMode=split['version'],sourcePSD=rel(source),sourceSHA256=source_hash,designSize=[W,H],activeProps=98,independentGarments=[i['id'] for i in split['items']],unchangedSprites=96,userLayoutPreserved=True))
summary.update(authorityPrefabAfter=sha(PF),remainingPNGs=len(list(T.rglob('*.png'))),stock=stock,orders=len(orders),backgroundSHA256=background_hash,appendedPrefabMapping=mapping,oldClothingNode=oldbinding['node']['__id__'],newClothingNode=newbinding['node']['__id__'],parentNode=oldnode['_parent']['__id__'],sourcePSD=rel(source),sourceSHA256=source_hash,liveRows=current)
write(O/'资源删除与衣物拆分记录.json',summary);write(R/'docs/generated/livestream-unused-assets-cleanup.json',{k:v for k,v in summary.items() if k!='liveRows'})
assert sha(R/assets[bgkey]['file'])==background_hash and sha(R/historical_source)==historical_sha
print(json.dumps(dict(deletedUnused=20,deletedOldStack=1,deletedMetaFiles=21,newGarments=2,collectibles=98,runtimePNGs=summary['remainingPNGs'],orders=len(orders),stock=stock,preservedOtherSprites=96),ensure_ascii=True),flush=True)
