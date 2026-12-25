"""Validate the complete redraw against its cuts, PSD, prefab and production tables."""
from pathlib import Path
import filecmp
import hashlib
import json
import math
import sys

import numpy as np
from PIL import Image

R = Path(__file__).resolve().parents[1]
sys.path.append(str(R / '.tmp/ui_psd_libs'))
from psd_tools import PSDImage


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


O = R / 'outputs/Level002_新版餐厅_全道具重绘'
B = R / 'assets/bundles/LevelPart/level-restaurant'
snapshot = O / '替换前快照'
report = read(R / 'docs/generated/restaurant-import.json')
cuts = read(O / '完整对象切图清单.json')
replacement = read(O / '实际替换清单.json')
assert report['sourceMode'] == 'redesigned-restaurant-complete-atlases'
assert len(cuts['items']) == len(replacement['changes']) == 84 and not cuts['issues']
assert report['partialLayers'] == 0
source = R / report['sourcePSD']
assert hashlib.sha256(source.read_bytes()).hexdigest() == report['sourceSHA256']
psd = PSDImage.open(source)
assert psd.size == (1600, 1600)
masters = psd[0]
masters.visible = True
layers = {layer.name: layer for layer in masters}
assets = {a['assetKey']: a for a in report['assets']}
assert len(assets) == len(layers) == len(list(B.rglob('*.png'))) == 85
prefab = read(R / report['scenePrefab'])
old_prefab = read(snapshot / 'level-restaurant/prefabs/chapters/Level002.prefab')
bindings = {obj['id']: obj for obj in prefab if obj.get('role') == 'item'}
old_bindings = {obj['id']: obj for obj in old_prefab if obj.get('role') == 'item'}
cfg = read(R / 'configs/levels/chapters/chapter-02.json')
assert cfg == read(B / 'configs/chapter-02.json')
assert cfg['items'] == read(B / 'configs/scene-items.json')['items']
definitions = {item['id']: item for item in cfg['items']}
rows = {row['id']: row for row in report['layers']}
assert set(bindings) == set(old_bindings) == set(definitions) == set(rows)
assert set(bindings) == {cut['id'] for cut in cuts['items']}
assert len(bindings) == report['collectibleInstances'] == 84
images = {}
for key, asset in assets.items():
    path = B / (asset['path'] + '.png')
    image = Image.open(path).convert('RGBA')
    layer = layers[asset['nativePsdLayer']]
    raw = layer.topil().convert('RGBA')
    raw.putalpha(layer.composite(viewport=layer.bbox, force=True).getchannel('A'))
    assert np.array_equal(np.array(image), np.array(raw)), key
    assert list(image.size) == asset['textureSize']
    meta = read(Path(str(path) + '.meta'))
    frame = meta['subMetas']['f9941']
    assert frame['uuid'] == asset['spriteFrame']
    assert frame['userData']['rawWidth'] == frame['userData']['width'] == image.width
    assert frame['userData']['rawHeight'] == frame['userData']['height'] == image.height
    if key.startswith('props/'):
        assert max(image.size) <= 512 and not frame['userData']['packable']
        box = image.getchannel('A').getbbox()
        assert box and min(box[0], box[1], image.width - box[2], image.height - box[3]) >= 3, key
    images[key] = image

atlas_hashes = {}
for cut in cuts['items']:
    key = cut['newAssetKey']
    image = images[key]
    assert np.array_equal(np.array(image), np.array(Image.open(R / cut['png']).convert('RGBA'))), key
    atlas = cut['atlas']
    if atlas not in atlas_hashes:
        atlas_hashes[atlas] = hashlib.sha256((R / atlas).read_bytes()).hexdigest()
    assert atlas_hashes[atlas] == cut['atlasSHA256']
    binding = bindings[cut['id']]
    node = prefab[binding['node']['__id__']]
    old_node = old_prefab[old_bindings[cut['id']]['node']['__id__']]
    for field in ('_lpos', '_lscale', '_lrot', '_euler', '_parent', '_children'):
        assert node[field] == old_node[field], (cut['id'], field)
    components = [prefab[c['__id__']] for c in node['_components']]
    size = next(c for c in components if c['__type__'] == 'cc.UITransform')['_contentSize']
    sprite = next(c for c in components if c['__type__'] == 'cc.Sprite')
    assert binding['assetKey'] == definitions[cut['id']]['assetKey'] == rows[cut['id']]['assetKey'] == key
    assert sprite['_spriteFrame']['__uuid__'] == assets[key]['spriteFrame']
    assert definitions[cut['id']]['kind'] == rows[cut['id']]['kind'] == cut['kind']
    assert definitions[cut['id']]['shape'] == rows[cut['id']]['shape']
    assert all(len(poly) >= 6 and len(poly) % 2 == 0 and all(0 <= v <= 1 for v in poly)
               for poly in definitions[cut['id']]['shape'])
    assert math.isclose(size['width'] / image.width, size['height'] / image.height, abs_tol=1e-7)
    x, y, w, h = rows[cut['id']]['box']
    assert math.isclose(w, size['width']) and math.isclose(h, size['height'])
    assert math.isclose(x + w / 2 - 800, node['_lpos']['x'], abs_tol=1e-7)
    assert math.isclose(800 - y - h / 2, node['_lpos']['y'], abs_tol=1e-7)
    assert rows[cut['id']]['partial'] is False

for index, node in enumerate(prefab):
    if node.get('__type__') == 'cc.Node':
        for field in ('_children', '_parent', '_lpos', '_lscale', '_lrot', '_euler'):
            assert node[field] == old_prefab[index][field], (index, field)
all_references = '\n'.join(path.read_text(encoding='utf-8')
                           for suffix in ('*.prefab', '*.scene') for path in (R / 'assets').rglob(suffix))
for change in replacement['changes']:
    assert change['oldFrame'] not in all_references
    assert not (B / change['oldPNG']).exists()
    assert not Path(str(B / change['oldPNG']) + '.meta').exists()
background = assets['backgrounds/restaurant_v2_1600']
assert filecmp.cmp(B / (background['path'] + '.png'),
                   snapshot / 'level-restaurant' / (background['path'] + '.png'), shallow=False)
ledger = read(R / 'configs/campaigns/human-unclaimed-v2/assets.json')['entries']
for asset in assets.values():
    expected = (B / (asset['path'] + '.png')).relative_to(R).as_posix()
    assert sum(entry.get('path') == expected for entry in ledger) == 1, expected
production = read(R / 'configs/campaigns/human-unclaimed-v2/levels/level-002/props.json')
assert {i['id']: i['assetKey'] for i in production['instances']} == {i: b['assetKey'] for i, b in bindings.items()}
assert read(R / 'configs/levels/restaurant-collection.json')['partialArtworkCount'] == 0

canvas = images['backgrounds/restaurant_v2_1600'].copy()
for row in report['layers']:
    x, y, w, h = row['box']
    raster = images[row['assetKey']].resize((max(1, round(w)), max(1, round(h))), Image.Resampling.LANCZOS)
    if row['rotationDegrees']:
        raster = raster.rotate(row['rotationDegrees'], Image.Resampling.BICUBIC, expand=True)
    canvas.alpha_composite(raster, (round(x + (w - raster.width) / 2), round(y + (h - raster.height) / 2)))
masters.visible = False
expected = np.array(psd.composite(ignore_preview=True).convert('RGB')).astype(int)
error = np.abs(expected - np.array(canvas.convert('RGB')).astype(int))
assert error.mean() < .5, float(error.mean())
canvas.convert('RGB').save(O / '项目实际引用拼回.png')
result = dict(passed=True, sceneSize=[1600, 1600], masterPNGPixelParity=85,
              completeCutPixelParity=84, actualNewReferences=84, oldReferencesRemaining=0,
              centersPreserved=84, hierarchyPreserved=True, collectionIDsPreserved=84,
              uniformProportionInstances=84, partialArtworkCount=0,
              backgroundPixelParity=True, sourceHashMatches=True,
              scenePixelMeanError=float(error.mean()),
              textureBytes=sum(path.stat().st_size for path in B.rglob('*.png')))
write(R / 'docs/generated/restaurant-asset-check.json', result)
write(O / '入库校验.json', result)
print(json.dumps(result, ensure_ascii=False))
