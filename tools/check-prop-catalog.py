"""Check moved prop bytes, UUIDs, bindings and retirement; report scene/config gaps."""
from pathlib import Path
import argparse,collections,copy,hashlib,json
from PIL import Image
R=Path(__file__).resolve().parents[1]
def read(p):return json.loads(p.read_text('utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
arg=argparse.ArgumentParser();arg.add_argument('--compare-snapshot',action='store_true');arg.add_argument('--allow-known-missing',action='store_true',help='Validate present resources while reporting only the recorded pre-existing missing images.');args=arg.parse_args()
c=read(R/'configs/assets/prop-catalog.json');assets=[a for a in c['assets'] if not a['retired']];frames={a['spriteFrame']:a for a in assets};counts=collections.Counter();gaps=[];pf_count=0
library=R/c['libraryRoot'];assert library==R/'assets/Props'
known_missing={a['id'] for a in c.get('missingAssets',[])};missing=[]
assert len({a['id'] for a in assets})==len(assets),'Duplicate image UUID'
assert len({a['file'] for a in assets})==len(assets),'Duplicate asset path'
for a in assets:
    file=R/a['file']
    if not file.exists():
        assert a['id'] in known_missing,'New missing image: '+a['file'];missing.append(dict(id=a['id'],name=a['name'],file=a['file'],placedCount=a['placedCount']));continue
    assert sha(file)==a['fileSHA256'],'PNG bytes changed: '+a['file']
    meta=read(Path(str(file)+'.meta'));assert meta['uuid']==a['id'] and meta['subMetas']['f9941']['uuid']==a['spriteFrame'],'UUID changed: '+a['file']
    assert file.parent.name==a['type'] and file.parent.parent==library,'Wrong physical type folder'
    assert a['assetKey']=='props/'+file.relative_to(library).with_suffix('').as_posix()
    with Image.open(file) as im:assert im.size==(a['width'],a['height'])
    if a['file']!=a['oldPath']:assert not (R/a['oldPath']).exists(),'Old duplicate path remains'
def normalize_key(value):
    if isinstance(value,dict):return {k:normalize_key(v) if k!='assetKey' else '<path>' for k,v in value.items()}
    if isinstance(value,list):return [normalize_key(v) for v in value]
    return value
registry=read(R/'configs/levels/registry.json');assert 5 not in [e['slotId'] for e in registry['levels']]
for e in registry['levels']:
    if e['slotId']>6:continue
    lv=e['slotId'];bundle=R/'assets/bundles/LevelPart'/e['scene']['bundle'];pf=bundle/(e['scene']['path']+'.prefab');data=read(pf);cfg=read(R/'configs/levels/chapters'/(e['id']+'.json'));defs={i['id']:i for i in cfg['items']};ids=set();local=0
    actual_pngs={p.relative_to(R).as_posix() for p in bundle.rglob('*.png') if 'backgrounds' not in p.parts};assert not actual_pngs,'Level still contains independent prop PNGs'
    for o in data:
        if o.get('role')!='item':continue
        n=data[o['node']['__id__']];sprite=next(data[v['__id__']] for v in n['_components'] if data[v['__id__']]['__type__']=='cc.Sprite');frame=sprite['_spriteFrame']['__uuid__'];a=frames[frame]
        assert o['assetKey']==a['assetKey'],'Binding points to wrong shared image'
        assert o['id'] not in ids,'Duplicate scene ID';ids.add(o['id']);assert o['id'] in defs,'Unconfigured scene item'
        item=defs[o['id']];assert item['kind'] in a['collectionKinds'],'Gameplay kind changed';assert item['assetKey']==a['assetKey'],'Config assetKey out of sync';counts[a['id']]+=1;local+=1
    gaps.append(dict(level=lv,sceneItems=local,configItems=len(defs),missingItems=[dict(id=i['id'],name=i['name']) for i in cfg['items'] if i['id'] not in ids]))
    if args.compare_snapshot:
        before=R/'.tmp/prop-subtypes/before'/pf.relative_to(R)
        if not before.exists():before=R/'.tmp/prop-reorganization/before'/pf.relative_to(R)
        assert before.exists(),'Snapshot unavailable';assert normalize_key(read(before))==normalize_key(data),'Scene changed beyond asset paths: '+str(pf)
    pf_count+=1
assert all(counts[a['id']]==a['placedCount'] for a in assets),'Placed counts disagree with catalog'
assert {p.relative_to(R).as_posix() for p in library.rglob('*.png')}=={a['file'] for a in assets if a['id'] not in {m['id'] for m in missing}},'Shared library PNG inventory mismatch'
assert not (R/'assets/bundles/LevelPart/level-car').exists()
assert not (R/'configs/levels/chapters/chapter-05.json').exists()
for f in (R/'configs/build').glob('*.json'):assert 'level-car' not in f.read_text('utf-8')
assert 'level-car' not in (R/'assets/scripts/config/GeneratedLevelCatalog.ts').read_text('utf-8')
result=dict(passed=not missing,classificationIntegrityPassed=True,libraryRoot=c['libraryRoot'],activeFiles=len(assets)-len(missing),activeInstances=sum(counts.values()),missingAssets=missing,prefabs=pf_count,perLevelPropPNGFiles=0,unchangedPNGsAndUUIDs=True,layoutCompared=args.compare_snapshot,retiredLevel=5,configurationGaps=[g for g in gaps if g['missingItems']])
(R/'docs/generated/prop-catalog-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf-8')
print(json.dumps(result,ensure_ascii=False))
if missing and not args.allow_known_missing:raise SystemExit('Known missing source images remain; see prop-catalog-check.json. Use --allow-known-missing only to verify the classification migration.')
