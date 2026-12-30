"""Reconcile runtime inventory to the saved prefab, then prune unreferenced art."""
from pathlib import Path
import argparse,collections,copy,hashlib,json,math
R=Path(__file__).resolve().parents[1];B=R/'assets/bundles/LevelPart/level-maternity';O=R/'outputs/Level006_产科失物招领_完整道具重绘'
PF=B/'prefabs/chapters/Level006.prefab';T=(B/'textures').resolve()
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def write(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
arg=argparse.ArgumentParser();arg.add_argument('--apply',action='store_true');args=arg.parse_args()
inventory=read(O/'当前预设与素材清单.json');assert sha(PF)==inventory['prefabSHA256'],'Save/review current prefab again before cleanup.'
live=inventory['rows'];assert all(r['active'] for r in live),'Inactive nodes need explicit treatment before pruning.'
assert all(r['id'] and r['role'] in ('item','background','furniture') for r in live)
report=read(R/'docs/generated/maternity-import.json');assets={a['assetKey']:a for a in report['assets']};wanted={r['assetKey'] for r in live}
base64chars='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/'
def aliases(uuid):
    raw=uuid.replace('-','');result={uuid}
    for start in (2,5):
        out=raw[:start]
        for i in range(start,32,3):
            value=int(raw[i:i+3],16);out+=base64chars[value>>6]+base64chars[value&63]
        result.add(out)
    return result
production=R/'configs/campaigns/human-unclaimed-v2';ledger=read(production/'assets.json');ledger_by_frame={e.get('spriteFrame'):e for e in ledger['entries']}
# Fourth-level runtime/authoring configs are reconciled below. Every other real
# asset/config, including other levels and animation/material files, is checked.
external=[]
for root in (R/'assets',R/'configs'):
    for p in root.rglob('*'):
        if p.suffix.lower() not in ('.prefab','.scene','.json','.anim','.mtl','.ts','.atlas','.pac','.plist'):continue
        if p==PF or p.is_relative_to(B/'configs') or p==R/'configs/levels/chapters/chapter-06.json' or p==R/'configs/levels/maternity-collection.json' or p==R/'configs/art/maternity-sprite-revision.json':continue
        if p==production/'assets.json' or p.is_relative_to(production/'levels/level-006'):continue
        external.append((p.relative_to(R).as_posix(),p.read_text(encoding='utf-8',errors='replace')))
removed=[];retained=[];by_file={a['file']:a for a in assets.values()}
for path in sorted((B/'textures').rglob('*.png')):
    a=by_file[path.relative_to(R).as_posix()]
    if a['assetKey'] in wanted:continue
    m=read(Path(str(path)+'.meta'));tokens=aliases(m['uuid'])|{a['assetKey'],a['file']};entry=ledger_by_frame.get(a['spriteFrame'])
    if entry:tokens.add(entry['id'])
    refs=[name for name,text in external if any(token in text for token in tokens)]
    reusers=[e['id'] for e in ledger['entries'] if entry and e.get('reuseOf')==entry['id']]
    record=dict(file=a['file'],assetKey=a['assetKey'],uuid=m['uuid'],spriteFrame=a['spriteFrame'],bytes=path.stat().st_size,sha256=sha(path))
    if refs or reusers:retained.append(dict(**record,references=refs,reuseOf=reusers))
    else:removed.append(record)
summary=dict(authorityPrefab=PF.relative_to(R).as_posix(),authorityPrefabSHA256=sha(PF),collectibles=sum(r['role']=='item' for r in live),
    removedPNGs=len(removed),removedMetaFiles=len(removed),removedBytes=sum(a['bytes'] for a in removed),retainedShared=retained,removed=removed,
    backup=inventory['snapshot'],layoutPreserved=True)
if not args.apply:print(json.dumps(summary,ensure_ascii=False,indent=2));raise SystemExit(0)
cfg_path=R/'configs/levels/chapters/chapter-06.json';cfg=read(cfg_path);known={i['id']:i for i in cfg['items']};items=[];rows=[]
for live_row in live:
    a=assets[live_row['assetKey']];a['instances']=[live_row['id']]
    if live_row['role']!='item':continue
    item=copy.deepcopy(known[live_row['id']]);assert item['assetKey']==live_row['assetKey'];items.append(item)
    row=copy.deepcopy(live_row['prior']);row.update(originalSceneBox=row.get('originalSceneBox',row['box']),name=item['name'],nodeName=live_row['nodeName'],box=live_row['box'],rotationDegrees=live_row['rotation']['z'],nodeScale=live_row['scale'],authoredSize=live_row['size'],shape=item['shape']);rows.append(row)
stock=dict(collections.Counter(i['kind'] for i in items));quantities={}
for kind,n in stock.items():
    count=max(1,min(n//3,math.ceil(n/4)));q,r=divmod(n,count);quantities[kind]=[q+(i>=count-r) for i in range(count)];assert min(quantities[kind])>=3
todo=copy.deepcopy(quantities);orders=[]
while any(todo.values()):
    possible=[k for k,v in todo.items() if v and k not in [o['kind'] for o in orders[-2:]]];assert possible
    kind=max(possible,key=lambda k:len(todo[k]));batch=len(quantities[kind])-len(todo[kind])+1;orders.append(dict(id=f'maternity-{kind}-{batch}',kind=kind,required=todo[kind].pop(0)))
cfg.update(items=items,orders=orders);write(cfg_path,cfg);write(B/'configs/chapter-06.json',cfg)
si=read(B/'configs/scene-items.json');si.update(items=items,stock=stock);write(B/'configs/scene-items.json',si)
policy=read(R/'configs/levels/maternity-collection.json');policy.update(orderQuantities=quantities,orderPriority=list(stock),layoutAuthority='scene-prefab',authorityPrefab=PF.relative_to(R).as_posix(),authorityPrefabSHA256=sha(PF));write(R/'configs/levels/maternity-collection.json',policy)
deleted_keys={a['assetKey'] for a in removed};deleted_paths={a['file'] for a in removed};deleted_ids={e['id'] for e in ledger['entries'] if e.get('path') in deleted_paths};ledger['entries']=[e for e in ledger['entries'] if e['id'] not in deleted_ids];write(production/'assets.json',ledger)
folder=production/'levels/level-006';props=read(folder/'props.json');idmap={e.get('spriteFrame'):e['id'] for e in ledger['entries']}
props['instances']=[dict(id=r['id'],assetKey=r['assetKey'],assetId=idmap[assets[r['assetKey']]['spriteFrame']],categoryKind=r['kind'],role='item',shape=r['shape']) for r in rows]
props['categories']=[dict(c,assetIds=[idmap[a['spriteFrame']] for k,a in assets.items() if k in wanted and k.startswith('props/'+c['kind']+'/')],instanceCount=stock[c['kind']],orderQuantity=stock[c['kind']],notes='以用户当前Level006预设为准；保留当前布局与物品大小。') for c in props['categories'] if c['kind'] in stock]
write(folder/'props.json',props);level=read(folder/'level.json');level['orderWaves']=[dict(id='staggered-schedule',orders=orders)];level['completion'].update(collectibleCount=len(items),requiredCategories=[c['id'] for c in props['categories']]);write(folder/'level.json',level)
for entry in removed:
    path=(R/entry['file']).resolve();assert path.is_relative_to(T) and sha(path)==entry['sha256'];path.unlink();Path(str(path)+'.meta').unlink()
for folderpath in sorted(T.rglob('*'),key=lambda p:len(p.parts),reverse=True):
    if folderpath.is_dir() and not any(folderpath.iterdir()):
        assert folderpath.resolve().is_relative_to(T);folderpath.rmdir();m=Path(str(folderpath)+'.meta')
        if m.exists():m.unlink()
assert sha(PF)==inventory['prefabSHA256']
report.update(partialLayers=sum(r.get('partial',False) for r in rows),occlusionReviewPending=len(rows),sourceMode='prefab-authority-maternity-cleanup-v1',assets=[a for key,a in assets.items() if key not in deleted_keys],layers=rows,furniture=[r['prior'] for r in live if r['role']=='furniture'],
    collectibleInstances=len(items),furnitureInstances=sum(r['role']=='furniture' for r in live),stock=stock,orders=orders,textureBytes=sum((R/a['file']).stat().st_size for key,a in assets.items() if key not in deleted_keys),
    authorityPrefab=PF.relative_to(R).as_posix(),authorityPrefabSHA256=sha(PF),layoutAuthority='user-edited-prefab',cleanupInventory=(O/'当前预设与素材清单.json').relative_to(R).as_posix(),removedByCurrentPrefab=removed)
write(R/'docs/generated/maternity-import.json',report);summary.update(remainingPNGs=len(list(T.rglob('*.png'))),orders=len(orders),stock=stock);write(R/'docs/generated/maternity-unused-assets-cleanup.json',summary);write(O/'多余资源删除清单.json',summary)
print(json.dumps(dict(deletedPNGs=len(removed),deletedMeta=len(removed),remaining=summary['remainingPNGs'],collectibles=len(items),orders=len(orders),stock=stock,prefabUnchanged=True,sharedKept=len(retained)),ensure_ascii=False),flush=True)
