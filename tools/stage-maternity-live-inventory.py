"""Freeze the saved level-six prefab and inventory its reachable art references."""
from pathlib import Path
import collections,copy,hashlib,json,shutil
R=Path(__file__).resolve().parents[1];B=R/'assets/bundles/LevelPart/level-maternity';PF=B/'prefabs/chapters/Level006.prefab';O=R/'outputs/Level006_产科失物招领_完整道具重绘';O.mkdir(exist_ok=True)
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
pf=read(PF);report=read(R/'docs/generated/maternity-import.json');assets={a['assetKey']:a for a in report['assets']};prior={r['id']:r for r in report['layers']+report.get('furniture',[])}
snap=O/'替换前快照'
if not snap.exists():
    snap.mkdir();shutil.copytree(B,snap/'level-maternity')
    for name in ['docs/generated/maternity-import.json','docs/generated/maternity-asset-check.json','docs/generated/maternity-layout-check.json','docs/generated/campaign-100/audit.json','configs/levels/chapters/chapter-06.json','configs/levels/maternity-collection.json','configs/art/maternity-sprite-revision.json','configs/campaigns/human-unclaimed-v2/assets.json','configs/levels/registry.json']:
        p=snap/name;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(R/name,p)
    shutil.copytree(R/'configs/campaigns/human-unclaimed-v2/levels/level-006',snap/'production-level-006')
    write(snap/'其他关卡文件SHA256.json',{p.relative_to(R).as_posix():sha(p) for name in ['level-warehouse','level-restaurant','level-livestream','level-kitchen','level-car'] for p in (R/'assets/bundles/LevelPart'/name).rglob('*') if p.is_file()})
assert sha(PF)==sha(snap/'level-maternity/prefabs/chapters/Level006.prefab'),'The prefab changed after this snapshot; inventory the new edit instead of overwriting it.'
chars='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/'
def aliases(value):
    raw=value.split('@')[0].replace('-','');suffix='@'+value.split('@')[1] if '@' in value else '';result={value}
    for start in (2,5):
        out=raw[:start]
        for i in range(start,32,3):
            v=int(raw[i:i+3],16);out+=chars[v>>6]+chars[v&63]
        result.add(out+suffix)
    return result
frame_assets={alias:a for a in assets.values() for alias in aliases(a['spriteFrame'])}
rows=[];nodes=[];seen=set();unbound=[]
def walk(index,parent_active=True):
    assert index not in seen;seen.add(index);node=pf[index];active=parent_active and node.get('_active',True);nodes.append(index)
    components=[pf[c['__id__']] for c in node.get('_components',[])];bindings=[c for c in components if c.get('role') in ('item','background','furniture')]
    sprite=next((c for c in components if c.get('__type__')=='cc.Sprite'),None)
    if sprite:
        frame=(sprite.get('_spriteFrame') or {}).get('__uuid__');actual=frame_assets.get(frame)
        if not bindings:unbound.append(dict(nodeName=node['_name'],frame=frame,knownAsset=actual['assetKey'] if actual else None))
        for binding in bindings:
            assert actual,('Unrecognized sprite frame',node['_name'],frame)
            assert binding['assetKey']==actual['assetKey'],('Binding/frame mismatch',node['_name'],binding['assetKey'],actual['assetKey'])
            ui=next(c for c in components if c.get('__type__')=='cc.UITransform');size=[ui['_contentSize'][k] for k in ('width','height')];x,y=node['_lpos']['x'],node['_lpos']['y']
            rows.append(dict(id=binding['id'],role=binding['role'],assetKey=actual['assetKey'],frame=frame,nodeIndex=index,nodeName=node['_name'],active=active,size=size,position=copy.deepcopy(node['_lpos']),scale=copy.deepcopy(node['_lscale']),rotation=copy.deepcopy(node['_euler']),box=[x+1000-size[0]/2,1000-y-size[1]/2,*size],prior=copy.deepcopy(prior.get(binding['id']))))
    for child in node.get('_children',[]):walk(child['__id__'],active)
walk(pf[0]['data']['__id__'])
inventory=dict(prefab=PF.relative_to(R).as_posix(),prefabSHA256=sha(PF),snapshot=snap.relative_to(R).as_posix(),rows=rows,unboundSprites=unbound,reachableNodeCount=len(nodes),originalRows=len(report['layers']))
write(O/'当前预设与素材清单.json',inventory)
items=[r for r in rows if r['role']=='item'];live={r['assetKey'] for r in rows};unused=[dict(assetKey=a['assetKey'],file=a['file']) for a in assets.values() if a['assetKey'].startswith('props/') and a['assetKey'] not in live]
print(json.dumps(dict(collectibles=len(items),unusedProps=len(unused),stock=dict(collections.Counter(r['prior']['kind'] for r in items)),inactive=[r['id'] for r in rows if not r['active']],nonUnitScale=[dict(id=r['id'],scale=r['scale']) for r in items if any(r['scale'][k]!=1 for k in ('x','y','z'))],rotations=[dict(id=r['id'],angle=r['rotation']['z']) for r in items if r['rotation']['z']],unboundSprites=unbound,items=[dict(id=r['id'],name=r['nodeName'],size=r['size'],sourceSize=assets[r['assetKey']]['textureSize'],scale=r['scale'],angle=r['rotation']['z']) for r in items]),ensure_ascii=False,indent=2),flush=True)
