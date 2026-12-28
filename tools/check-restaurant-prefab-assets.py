"""Validate the restaurant library against the current scene prefab."""
from pathlib import Path
import collections
import hashlib
import json
import re
import sys

import numpy as np
from PIL import Image

R = Path(__file__).resolve().parents[1]
B = R / 'assets/bundles/LevelPart/level-restaurant'
sys.path.append(str(R / '.tmp/ui_psd_libs'))
from psd_tools import PSDImage


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


report = read(R / 'docs/generated/restaurant-import.json')
inventory = read(R / report['cleanupInventory'])
prefab_path = R / inventory['authorityPrefab']
prefab = read(prefab_path)
bindings = {obj['id']: obj for obj in prefab if obj.get('role') == 'item'}
assert set(bindings) == set(inventory['activeItemIDs'])
assert digest(prefab_path) == inventory['authorityPrefabSHA256'], 'Prefab changed after cleanup inventory was captured.'
cfg = read(R / 'configs/levels/chapters/chapter-02.json')
assert cfg == read(B / 'configs/chapter-02.json')
assert cfg['items'] == read(B / 'configs/scene-items.json')['items']
assert {item['id'] for item in cfg['items']} == set(bindings)
stock = collections.Counter(item['kind'] for item in cfg['items'])
demand = collections.Counter()
for order in cfg['orders']:
    assert 3 <= order['required'] <= 7
    demand[order['kind']] += order['required']
assert stock == demand
assert report['collectibleInstances'] == report['placedInstances'] == len(bindings)
assets = {asset['assetKey']: asset for asset in report['assets']}
prop_paths = {R / path for path in inventory['activePropPaths']}
actual_props = set((B / 'textures/props').rglob('*.png'))
assert prop_paths == actual_props
assert len(list(B.rglob('*.png'))) == len(assets) == len(bindings) + 1
policy = read(R / report['sizingManifest'])
assert {item['id'] for item in policy['items']} == set(bindings)
reference_path = R / policy['referencePSD']
assert digest(reference_path) == policy['referenceSHA256']
reference = PSDImage.open(reference_path)
layers = {int(layer.name[:3]): layer for layer in reference.descendants()
          if not layer.is_group() and re.match(r'^\d{3}_', layer.name)}
source_path = R / report['sourcePSD']
assert digest(source_path) == report['sourceSHA256']
source = PSDImage.open(source_path)
assert source.size == reference.size == (1600, 1600)
source[0].visible = True
masters = {layer.name: layer for layer in source[0]}
assert set(masters) == set(assets)
reference_size_differences = []
for key, asset in assets.items():
    path = B / (asset['path'] + '.png')
    image = Image.open(path).convert('RGBA')
    metadata = read(Path(str(path) + '.meta'))
    frame = metadata['subMetas']['f9941']
    assert frame['uuid'] == asset['spriteFrame']
    frame_data = frame['userData']
    assert [frame_data[field] for field in ('rawWidth', 'rawHeight')] == [image.width, image.height]
    assert 0 < frame_data['width'] <= image.width and 0 < frame_data['height'] <= image.height
    assert 0 <= frame_data['trimX'] <= image.width - frame_data['width']
    assert 0 <= frame_data['trimY'] <= image.height - frame_data['height']
    layer = masters[key]
    raw = layer.topil().convert('RGBA')
    raw.putalpha(layer.composite(viewport=layer.bbox, force=True).getchannel('A'))
    assert np.array_equal(np.array(raw), np.array(image)), key
definitions = {item['id']: item for item in cfg['items']}
rows = {row['id']: row for row in report['layers']}
for item_id, binding in bindings.items():
    assert binding['assetKey'] == definitions[item_id]['assetKey'] == rows[item_id]['assetKey']
    node = prefab[binding['node']['__id__']]
    sprite = next(prefab[c['__id__']] for c in node['_components'] if prefab[c['__id__']]['__type__'] == 'cc.Sprite')
    assert sprite['_spriteFrame']['__uuid__'] == assets[binding['assetKey']]['spriteFrame']
    size_entry = next(item for item in policy['items'] if item['id'] == item_id)
    reference_layer = layers[size_entry['index']]
    actual_size = Image.open(R / size_entry['runtimePNG']).size
    if actual_size != (reference_layer.width, reference_layer.height):
        reference_size_differences.append(dict(id=item_id, currentPNG=list(actual_size),
                                              originalPSD=[reference_layer.width, reference_layer.height],
                                              disposition='existing used artwork preserved during unused-asset cleanup'))
    assert definitions[item_id]['shape'] == rows[item_id]['shape']
for removed in inventory['removedFiles']:
    assert not (R / removed['path']).exists()
    assert not (R / removed['meta']).exists()
ledger = read(R / 'configs/campaigns/human-unclaimed-v2/assets.json')['entries']
ledger_paths = {entry.get('path') for entry in ledger}
assert not ({entry['path'] for entry in inventory['removedFiles']} & ledger_paths)
production = read(R / 'configs/campaigns/human-unclaimed-v2/levels/level-002/props.json')
assert {item['id'] for item in production['instances']} == set(bindings)
result = dict(passed=True, authority='current-scene-prefab', activeProps=len(bindings),
              runtimePNGs=len(assets), unusedRuntimeProps=0, prefabConfigIDsMatch=True,
              stock=dict(stock), demand=dict(demand), sourcePNGPixelParity=len(assets),
              originalPSDSizeReferencesMatched=len(bindings) - len(reference_size_differences),
              existingSizeDifferencesPreserved=reference_size_differences, prefabUnmodified=True,
              removedUnusedPNGs=len(inventory['removedFiles']),
              textureBytes=sum(path.stat().st_size for path in B.rglob('*.png')))
for path in (R / 'docs/generated/restaurant-asset-check.json', R / 'outputs/Level002_预设资源清理/资源清理校验.json'):
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(json.dumps(result, ensure_ascii=False))
