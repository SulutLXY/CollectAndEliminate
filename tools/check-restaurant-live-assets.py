"""Validate live prefab art/configuration without treating historical PSDs as current layout."""
from pathlib import Path
import hashlib,json
from PIL import Image
R=Path(__file__).resolve().parents[1];B=R/'assets/bundles/LevelPart/level-restaurant'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
inventory=read(R/'configs/art/restaurant-prefab-inventory.json');report=read(R/'docs/generated/restaurant-import.json')
PF=R/inventory['authorityPrefab'];prefab=read(PF)
assert hashlib.sha256(PF.read_bytes()).hexdigest()==inventory['authorityPrefabSHA256']
cfg=read(R/'configs/levels/chapters/chapter-02.json');assert cfg==read(B/'configs/chapter-02.json')
policy=read(R/'configs/levels/restaurant-collection.json')
catalog=read(R/'configs/assets/prop-catalog.json')['assets'] if (R/'configs/assets/prop-catalog.json').exists() else []
bindings=[o for o in prefab if o.get('role')=='item'];assert len(bindings)==len(cfg['items'])==len(set(b['id'] for b in bindings))
assert {b['id'] for b in bindings}=={i['id'] for i in cfg['items']}
assets={a['assetKey']:a for a in report['assets']}
for asset in assets.values():
    image=R/asset['file'];assert image.is_relative_to(B) or image.is_relative_to(R/'assets/Props'), 'Unregistered sprite library'
    m=read(Path(str(image)+'.meta'));frame=m['subMetas']['f9941'];assert frame['uuid']==asset['spriteFrame']
    with Image.open(image) as im:
        assert list(im.size)==asset['textureSize']==[frame['userData']['rawWidth'],frame['userData']['rawHeight']]
for b in bindings:
    n=prefab[b['node']['__id__']];sprite=next(prefab[c['__id__']] for c in n['_components'] if prefab[c['__id__']]['__type__']=='cc.Sprite')
    assert sprite['_spriteFrame']['__uuid__']==assets[b['assetKey']]['spriteFrame']
    assert any(i['id']==b['id'] and i['assetKey']==b['assetKey'] for i in cfg['items'])
    info=prefab[b['__prefab']['__id__']];assert info['__type__']=='cc.CompPrefabInfo' and info['fileId']
    item=next(i for i in cfg['items'] if i['id']==b['id'])
    if policy.get('classificationAuthority')=='prop-catalog':
        physical=next(a for a in catalog if a['spriteFrame']==sprite['_spriteFrame']['__uuid__'] and not a['retired']);assert item['kind'] in physical['collectionKinds'];assert b['assetKey'].split('/')[1]==physical['type']
    else:assert b['assetKey'].split('/')[1]==item['kind'], 'Folder/category mismatch: '+b['id']
    assert item['kind'] in {c['kind'] for c in policy['categories']}
for b in (o for o in prefab if o.get('role')=='furniture'):
    assert b['assetKey'] in assets
    assert b['id'] not in {i['id'] for i in cfg['items']}
result=dict(passed=True,authority='saved-prefab',designSize=inventory['designSize'],collectibles=len(bindings),referencedTextures=len(assets),sharedPropLibrary='assets/Props',uniqueIDs=True,layoutPreserved=inventory['layoutPreserved'])
(R/'docs/generated/restaurant-asset-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(result,ensure_ascii=False))
