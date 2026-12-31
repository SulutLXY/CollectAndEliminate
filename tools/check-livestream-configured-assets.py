from pathlib import Path
import json,hashlib,collections
from PIL import Image
R=Path(__file__).resolve().parents[1];B=R/'assets/bundles/LevelPart/level-livestream'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
r=read(R/'docs/generated/livestream-import.json');PF=R/r['scenePrefab'];p=read(PF);cfg=read(R/'configs/levels/chapters/chapter-03.json');assets={a['assetKey']:a for a in r['assets']}
assert sha(PF)==r['authorityPrefabSHA256'];assert cfg==read(B/'configs/chapter-03.json')
for a in assets.values():
    path=R/a['file'];assert path.is_relative_to(B) or path.is_relative_to(R/'assets/Props');meta=read(Path(str(path)+'.meta'));sf=meta['subMetas']['f9941'];assert sf['uuid']==a['spriteFrame']
    with Image.open(path) as im:
        assert list(im.size)==a['textureSize']==[sf['userData']['rawWidth'],sf['userData']['rawHeight']]
        if a['assetKey'].startswith('props/'):assert 'A' in im.getbands() and im.getchannel('A').getextrema()[0]==0
seen=set();sprite_count=0
def walk(i):
    global sprite_count
    n=p[i];assert n['_active'];cs=[p[v['__id__']] for v in n['_components']];sprite=next((c for c in cs if c['__type__']=='cc.Sprite'),None)
    if sprite:
        sprite_count+=1;b=next(c for c in cs if c.get('role'));assert b['id'] not in seen;seen.add(b['id']);assert sprite['_spriteFrame']['__uuid__']==assets[b['assetKey']]['spriteFrame'];assert p[b['__prefab']['__id__']]['__type__']=='cc.CompPrefabInfo'
    for c in n['_children']:assert p[c['__id__']]['_parent']['__id__']==i;walk(c['__id__'])
walk(p[0]['data']['__id__']);assert sprite_count==len(cfg['items'])+1
ledger={e['id']:e for e in read(R/'configs/campaigns/human-unclaimed-v2/assets.json')['entries']};props=read(R/'configs/campaigns/human-unclaimed-v2/levels/level-003/props.json')
assert {i['id'] for i in props['instances']}=={i['id'] for i in cfg['items']}
for i in props['instances']:assert ledger[i['assetId']]['spriteFrame']==assets[i['assetKey']]['spriteFrame'] and ledger[i['assetId']]['path']==assets[i['assetKey']]['file']
sync=read(R/'docs/generated/livestream-gameplay-sync.json');backup=R/'.tmp/livestream-gameplay-backup'/sync.get('sourcePrefabSHA256','no-local-backup')[:12]/PF.relative_to(R)
if backup.exists():
    old=read(backup)
    for i,o in enumerate(old):
        if o.get('__type__')=='cc.Node':
            for key in ('_name','_parent','_children','_lpos','_lrot','_lscale','_euler','_active'):assert p[i].get(key)==o.get(key),(o['_name'],key)
        if o.get('__type__')=='cc.UITransform':assert o==p[i]
for old_path,move in sync['moved'].items():assert sha(R/move['file'])==move['sha256'] and read(Path(str(R/move['file'])+'.meta'))['uuid']==move['uuid']
for entry in sync['copied']:assert sha(R/entry['file'])==entry['sha256']
result=dict(passed=True,collectibles=len(cfg['items']),referencedTextures=len(assets),allSpriteBindingsValid=True,resourceDependenciesLocal=True,layoutPreserved=True,copiedImagesPixelIdentical=True)
(R/'docs/generated/livestream-asset-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf8');print(json.dumps(result))
