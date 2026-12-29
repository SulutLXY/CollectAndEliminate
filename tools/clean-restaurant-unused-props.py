"""Prune restaurant runtime props not referenced by any project prefab/scene."""
from pathlib import Path
import argparse
import collections
import hashlib
import json
import math
import shutil
import sys

from PIL import Image

R = Path(__file__).resolve().parents[1]
B = R / 'assets/bundles/LevelPart/level-restaurant'
PROP_ROOT = (B / 'textures/props').resolve()
PREFAB = B / 'prefabs/chapters/Level002.prefab'
O = R / 'outputs/Level002_预设资源清理'
sys.path.append(str(R / '.tmp/ui_psd_libs'))
from psd_tools import PSDImage
from psd_tools.api.layers import Group, PixelLayer


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def uuid_refs(value):
    if isinstance(value, dict):
        if isinstance(value.get('__uuid__'), str):
            yield value['__uuid__']
        for child in value.values():
            yield from uuid_refs(child)
    elif isinstance(value, list):
        for child in value:
            yield from uuid_refs(child)


def reference_graph():
    refs = collections.defaultdict(list)
    for path in (R / 'assets').rglob('*'):
        if path.suffix in ('.prefab', '.scene'):
            for uuid in uuid_refs(read(path)):
                refs[uuid].append(path.relative_to(R).as_posix())
    return refs


parser = argparse.ArgumentParser()
parser.add_argument('--apply', action='store_true')
args = parser.parse_args()
if read(R / 'docs/generated/restaurant-import.json').get('resourceAuthority') == 'saved-prefab':
    raise SystemExit('Current layout uses the saved prefab. Run npm run restaurant:sync; this historical 1600x1600 PSD cleanup tool cannot rewrite it.')
prefab_hash = digest(PREFAB)
prefab = read(PREFAB)
bindings = {obj['id']: obj for obj in prefab if obj.get('role') == 'item'}
refs = reference_graph()
candidates = []
for png in sorted(PROP_ROOT.rglob('*.png')):
    meta_path = Path(str(png) + '.meta')
    meta = read(meta_path)
    uuids = [meta['uuid'], *[item['uuid'] for item in meta.get('subMetas', {}).values()]]
    if not any(refs.get(uuid) for uuid in uuids):
        candidates.append(dict(path=png.relative_to(R).as_posix(),
                               meta=meta_path.relative_to(R).as_posix(),
                               uuids=uuids, bytes=png.stat().st_size,
                               sha256=digest(png)))
summary = dict(prefabItems=len(bindings), unusedPNGs=len(candidates),
               unusedPNGBytes=sum(item['bytes'] for item in candidates), files=candidates)
if not args.apply:
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    raise SystemExit(0)

cfg_path = R / 'configs/levels/chapters/chapter-02.json'
cfg = read(cfg_path)
assert set(bindings) <= {item['id'] for item in cfg['items']}
removed_items = [item for item in cfg['items'] if item['id'] not in bindings]
removed_ids = {item['id'] for item in removed_items}
removed_keys = {item['assetKey'] for item in removed_items}
candidate_paths = {item['path'] for item in candidates}
if not candidates and not removed_items and (R / 'configs/art/restaurant-prefab-inventory.json').exists():
    print(json.dumps(dict(alreadyClean=True, prefabItems=len(bindings), unusedPNGs=0)))
    raise SystemExit(0)
report_path = R / 'docs/generated/restaurant-import.json'
report = read(report_path)
assets = {asset['assetKey']: asset for asset in report['assets']}
for key in removed_keys:
    path = (B / (assets[key]['path'] + '.png')).relative_to(R).as_posix()
    assert path in candidate_paths, ('removed binding asset is still used elsewhere', key)
for item in candidates:
    png = (R / item['path']).resolve()
    assert png.is_relative_to(PROP_ROOT) and png.suffix == '.png'
    assert digest(png) == item['sha256']
assert digest(PREFAB) == prefab_hash, 'Prefab changed during scan; rerun the cleanup.'

O.mkdir(parents=True, exist_ok=True)
snapshot = O / ('替换前快照_' + prefab_hash[:12])
changed = [PREFAB, cfg_path, B / 'configs/chapter-02.json', B / 'configs/scene-items.json',
           report_path, R / report['sizingManifest'], R / 'configs/levels/restaurant-collection.json',
           R / 'configs/art/restaurant-sprite-revision.json', R / 'docs/generated/restaurant-delivery-check.json',
           R / 'configs/campaigns/human-unclaimed-v2/assets.json',
           *list((R / 'configs/campaigns/human-unclaimed-v2/levels/level-002').glob('*.json'))]
for item in candidates:
    changed.extend([R / item['path'], R / item['meta']])
for path in changed:
    target = snapshot / path.relative_to(R)
    target.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and not target.exists():
        shutil.copy2(path, target)

cfg['items'] = [item for item in cfg['items'] if item['id'] in bindings]
stock = collections.Counter(item['kind'] for item in cfg['items'])
# Keep existing order IDs and spacing, reducing only quantities made obsolete by deletions.
orders = cfg['orders']
for kind, count in stock.items():
    group = [order for order in orders if order['kind'] == kind]
    assert len(group) * 3 <= count <= len(group) * 7, (kind, count)
    while sum(order['required'] for order in group) > count:
        max(group, key=lambda order: order['required'])['required'] -= 1
    while sum(order['required'] for order in group) < count:
        min(group, key=lambda order: order['required'])['required'] += 1
assert stock == collections.Counter({kind: sum(o['required'] for o in orders if o['kind'] == kind) for kind in stock})
write(cfg_path, cfg)
write(B / 'configs/chapter-02.json', cfg)
scene_items = read(B / 'configs/scene-items.json')
scene_items['items'] = cfg['items']
write(B / 'configs/scene-items.json', scene_items)
collection_path = R / 'configs/levels/restaurant-collection.json'
collection = read(collection_path)
collection['orderQuantities'] = {kind: [order['required'] for order in orders if order['kind'] == kind] for kind in stock}
collection['assetAuthority'] = 'scene-prefab'
write(collection_path, collection)

campaign = R / 'configs/campaigns/human-unclaimed-v2'
ledger_path = campaign / 'assets.json'
ledger = read(ledger_path)
removed_ledger_ids = {entry['id'] for entry in ledger['entries'] if entry.get('path') in candidate_paths}
ledger['entries'] = [entry for entry in ledger['entries'] if entry.get('path') not in candidate_paths]
write(ledger_path, ledger)
production = campaign / 'levels/level-002'
props = read(production / 'props.json')
props['instances'] = [item for item in props['instances'] if item['id'] in bindings]
for category in props['categories']:
    category['assetIds'] = [asset_id for asset_id in category['assetIds'] if asset_id not in removed_ledger_ids]
    category['instanceCount'] = category['orderQuantity'] = stock.get(category['kind'], 0)
    category['notes'] = '以当前场景预设中的实际道具为准，未使用资源及配置已清理。'
write(production / 'props.json', props)
level = read(production / 'level.json')
level['orderWaves'] = [dict(id='staggered-schedule', orders=orders)]
write(production / 'level.json', level)

report['layers'] = [row for row in report['layers'] if row['id'] in bindings]
report['assets'] = [asset for asset in report['assets']
                    if (B / (asset['path'] + '.png')).relative_to(R).as_posix() not in candidate_paths]
policy_path = R / report['sizingManifest']
policy = read(policy_path)
policy['items'] = [item for item in policy['items'] if item['id'] in bindings]
policy.update(activeAuthority='scene-prefab', referencePSDObjectCount=84,
              removedUnusedItemIDs=sorted(set(policy.get('removedUnusedItemIDs', [])) | removed_ids))
write(policy_path, policy)
assets = {asset['assetKey']: asset for asset in report['assets']}
for row in report['layers']:
    node = prefab[bindings[row['id']]['node']['__id__']]
    components = [prefab[c['__id__']] for c in node['_components']]
    size = next(c for c in components if c['__type__'] == 'cc.UITransform')['_contentSize']
    width, height = size['width'], size['height']
    row.update(name=node['_name'], box=[node['_lpos']['x'] + 800 - width / 2,
                                      800 - node['_lpos']['y'] - height / 2, width, height],
               rotationDegrees=node['_euler']['z'], placed=True)

# Build a fresh, derived handoff PSD from kept runtime artwork and current transforms.
source = O / 'Level002_当前预设实际资源.psd'
psd = PSDImage.new('RGB', (1600, 1600))
masters = Group.new(psd, '80_运行PNG母版_隐藏')
masters.visible = False
images = {}
for key, asset in assets.items():
    image = Image.open(B / (asset['path'] + '.png')).convert('RGBA')
    asset['textureSize'] = list(image.size)
    images[key] = image
    PixelLayer.frompil(image, masters, name=key)
scene = Group.new(psd, '90_当前场景预设实际摆放')
bg_key = next(key for key in assets if key.startswith('backgrounds/'))
PixelLayer.frompil(images[bg_key], scene, name='000_背景_未修改')
canvas = images[bg_key].copy()
ordered = []
node_to_binding = {binding['node']['__id__']: binding for binding in bindings.values()}
def walk(node_index):
    if node_index in node_to_binding:
        ordered.append(node_to_binding[node_index]['id'])
    for child in prefab[node_index].get('_children', []):
        walk(child['__id__'])
walk(prefab[0]['data']['__id__'])
rows = {row['id']: row for row in report['layers']}
for item_id in ordered:
    row = rows[item_id]
    x, y, width, height = row['box']
    image = images[row['assetKey']].resize((max(1, round(width)), max(1, round(height))), Image.Resampling.LANCZOS)
    if row['rotationDegrees']:
        image = image.rotate(row['rotationDegrees'], Image.Resampling.BICUBIC, expand=True)
    left, top = round(x + (width - image.width) / 2), round(y + (height - image.height) / 2)
    PixelLayer.frompil(image, scene, name=row['name'], left=left, top=top)
    canvas.alpha_composite(image, (left, top))
for layer in psd.descendants():
    layer.name = layer.name
psd.save(source)
canvas.convert('RGB').save(O / '清理后_当前预设实际拼回.png')
source_path = source.relative_to(R).as_posix()
report.update(sourcePSD=source_path, sourceSHA256=digest(source),
              resourceAuthority='scene-prefab', collectibleInstances=len(bindings),
              placedInstances=len(bindings), sharedStyles=len(assets),
              redrawnMasters=len(bindings), redrawnInstances=len(bindings),
              stock=dict(stock), orders=orders, existingUnplacedConfigIDs=[],
              removedUnusedItemIDs=sorted(removed_ids),
              cleanupInventory='configs/art/restaurant-prefab-inventory.json')
write(report_path, report)
collection['sourcePSD'] = source_path
write(collection_path, collection)
production_scene = read(production / 'scene.json')
production_scene['sourcePsd'] = source_path
write(production / 'scene.json', production_scene)
for entry in ledger['entries']:
    if entry.get('kind') == 'restaurant-texture':
        entry['sourcePsd'] = source_path
write(ledger_path, ledger)
revision_path = R / 'configs/art/restaurant-sprite-revision.json'
revision = read(revision_path)
revision.update(sourcePSD=source_path, sourceSHA256=report['sourceSHA256'],
                resourceAuthority='scene-prefab', activeProps=len(bindings),
                redrawnMasters=len(bindings), cleanupInventory=report['cleanupInventory'])
write(revision_path, revision)
inventory = dict(version=1, authorityPrefab=PREFAB.relative_to(R).as_posix(),
                 authorityPrefabSHA256=prefab_hash, activeItemIDs=ordered,
                 activePropPaths=[(B / (a['path'] + '.png')).relative_to(R).as_posix()
                                  for a in assets.values() if a['assetKey'].startswith('props/')],
                 removedItemIDs=sorted(removed_ids), removedFiles=candidates,
                 backupDirectory=snapshot.relative_to(R).as_posix(),
                 originalPSDUnmodified=True)
write(R / report['cleanupInventory'], inventory)

# Mutations above are reviewable and backed up. Delete only these resolved files.
assert digest(PREFAB) == prefab_hash, 'Prefab changed; files have not been deleted.'
latest_refs = reference_graph()
for item in candidates:
    assert not any(latest_refs.get(uuid) for uuid in item['uuids'])
    png = (R / item['path']).resolve()
    meta_path = (R / item['meta']).resolve()
    assert png.is_relative_to(PROP_ROOT) and meta_path.is_relative_to(PROP_ROOT)
    png.unlink()
    meta_path.unlink()
assert digest(PREFAB) == prefab_hash
report['textureBytes'] = sum(path.stat().st_size for path in B.rglob('*.png'))
write(report_path, report)
summary.update(deletedPNGs=len(candidates), deletedMetas=len(candidates),
               remainingProps=len(bindings), remainingPNGs=len(list(B.rglob('*.png'))),
               prefabUnmodified=True, removedItemIDs=sorted(removed_ids),
               backupDirectory=inventory['backupDirectory'])
write(O / '资源清理清单.json', summary)
write(R / 'docs/generated/restaurant-unused-assets-cleanup.json', summary)
print(json.dumps({key: value for key, value in summary.items() if key != 'files'}, ensure_ascii=False))
