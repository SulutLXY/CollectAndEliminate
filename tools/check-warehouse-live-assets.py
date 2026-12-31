"""Check current prefab resources, including JPEG, without requiring historical PSD parity."""
from pathlib import Path
import json,hashlib
from PIL import Image
R=Path(__file__).resolve().parents[1];B=R/'assets/bundles/LevelPart/level-warehouse'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
report=read(R/'docs/generated/warehouse-import.json');PF=R/report['scenePrefab'];prefab=read(PF)
assert hashlib.sha256(PF.read_bytes()).hexdigest()==report['authorityPrefabSHA256']
cfg=read(R/'configs/levels/chapters/chapter-01.json');assert cfg==read(B/'configs/chapter-01.json')
assert len(cfg['items'])==len({i['id'] for i in cfg['items']})==len([b for b in prefab if b.get('role')=='item'])
assets={a['assetKey']:a for a in report['assets']}
for a in assets.values():
    image=R/a['file'];assert image.is_relative_to(B) or image.is_relative_to(R/'assets/Props');meta=read(Path(str(image)+'.meta'));frame=meta['subMetas']['f9941'];assert frame['uuid']==a['spriteFrame']
    with Image.open(image) as im:
        assert list(im.size)==a['textureSize']==[frame['userData'][k] for k in ('rawWidth','rawHeight')]
        if a['assetKey'].startswith('props/'):
            assert image.suffix=='.png' and 'A' in im.getbands()
            assert im.getchannel('A').getextrema()[0]==0
for b in (o for o in prefab if o.get('role')):
    n=prefab[b['node']['__id__']];sprite=next((prefab[c['__id__']] for c in n['_components'] if prefab[c['__id__']]['__type__']=='cc.Sprite'),None)
    if sprite:assert sprite['_spriteFrame']['__uuid__']==assets[b['assetKey']]['spriteFrame']
ledger={e['id']:e for e in read(R/'configs/campaigns/human-unclaimed-v2/assets.json')['entries']}
production=read(R/'configs/campaigns/human-unclaimed-v2/levels/level-001/props.json')
assert {i['id'] for i in production['instances']}=={i['id'] for i in cfg['items']}
for i in production['instances']:
    entry=ledger[i['assetId']];assert entry['spriteFrame']==assets[i['assetKey']]['spriteFrame'] and entry['path']==assets[i['assetKey']]['file']
result=dict(passed=True,authority='saved-prefab',canvas=report['designSize'],collectibles=len(cfg['items']),referencedTextures=len(assets),jpegBackgroundSupported=True,alphaVerified=True)
(R/'docs/generated/warehouse-native-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps(result,ensure_ascii=False))
