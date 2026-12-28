"""Check runtime PNG/native scene sizes directly against the untouched user PSD."""
from pathlib import Path
import filecmp
import hashlib
import json
import re
import sys

import numpy as np
from PIL import Image

R = Path(__file__).resolve().parents[1]
sys.path.append(str(R / '.tmp/ui_psd_libs'))
from psd_tools import PSDImage


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


report = read(R / 'docs/generated/restaurant-import.json')
assert report['sourceMode'] == 'complete-redraw-sized-from-reference-psd'
policy = read(R / report['sizingManifest'])
override_file = R / 'configs/art/restaurant-prop-art-overrides.json'
overrides = {item['id']: item for item in read(override_file)['items']} if override_file.exists() else {}
assert policy['artworkChanged'] == bool(overrides) and report['newArtworkApplied'] == len(overrides)
reference_path = R / policy['referencePSD']
assert digest(reference_path) == policy['referenceSHA256'] == report['sizeReferenceSHA256']
reference = PSDImage.open(reference_path)
reference_layers = {int(layer.name[:3]): layer for layer in reference.descendants()
                    if not layer.is_group() and re.match(r'^\d{3}_', layer.name)}
assert len(reference_layers) == len(policy['items']) == 84
B = R / 'assets/bundles/LevelPart/level-restaurant'
O = R / report['artDeliveryDirectory']
snapshot = O / '替换前快照'
prefab = read(B / 'prefabs/chapters/Level002.prefab')
before = read(snapshot / 'level-restaurant/prefabs/chapters/Level002.prefab')
bindings = {obj['id']: obj for obj in prefab if obj.get('role') == 'item'}
old_bindings = {obj['id']: obj for obj in before if obj.get('role') == 'item'}
assert set(bindings) == set(old_bindings) and len(prefab) == len(before)
for index, node in enumerate(prefab):
    if node.get('__type__') == 'cc.Node':
        for field in ('_name', '_lpos', '_lscale', '_lrot', '_euler', '_parent', '_children', '_active'):
            if field == '_name' and any(binding['node']['__id__'] == index and item_id in overrides
                                        for item_id, binding in bindings.items()):
                continue
            assert node[field] == before[index][field], (index, field)
source = R / report['sourcePSD']
assert digest(source) == report['sourceSHA256']
psd = PSDImage.open(source)
assert psd.size == reference.size == (1600, 1600)
psd[0].visible = True
masters = {layer.name: layer for layer in psd[0]}
assets = {asset['assetKey']: asset for asset in report['assets']}
rows = {row['id']: row for row in report['layers']}
cfg = read(R / 'configs/levels/chapters/chapter-02.json')
assert cfg == read(B / 'configs/chapter-02.json')
assert cfg['items'] == read(B / 'configs/scene-items.json')['items']
assert cfg['orders'] == read(snapshot / 'configs/levels/chapters/chapter-02.json')['orders']
definitions = {item['id']: item for item in cfg['items']}
assert len(assets) == len(masters) == len(list(B.rglob('*.png'))) == 85
for entry in policy['items']:
    layer = reference_layers[entry['index']]
    x, y, right, bottom = layer.bbox
    width, height = right - x, bottom - y
    assert entry['referenceBox'] == [x, y, width, height]
    assert entry['afterPNGSize'] == [width, height]
    path = R / entry['runtimePNG']
    image = Image.open(path).convert('RGBA')
    assert image.size == (width, height)
    assert np.array_equal(np.array(image), np.array(Image.open(R / entry['png']).convert('RGBA')))
    # Rebuild from immutable artwork, or from an explicitly approved replacement.
    override = overrides.get(entry['id'])
    source_path = R / override['sourcePNG'] if override else snapshot / 'level-restaurant' / path.relative_to(B)
    if override:
        assert digest(source_path) == override['sourceSHA256']
    source_image = Image.open(source_path).convert('RGBA')
    factor = min(width / source_image.width, height / source_image.height)
    assert factor == entry['sourceUniformScale']
    target_size = (max(1, round(source_image.width * factor)), max(1, round(source_image.height * factor)))
    expected = Image.new('RGBA', (width, height))
    expected.alpha_composite(source_image.resize(target_size, Image.Resampling.LANCZOS),
                             ((width - target_size[0]) // 2, (height - target_size[1]) // 2))
    assert np.array_equal(np.array(image), np.array(expected)), entry['id']
    metadata = read(Path(str(path) + '.meta'))
    old_metadata = read(Path(str(snapshot / 'level-restaurant' / path.relative_to(B)) + '.meta'))
    frame = metadata['subMetas']['f9941']
    assert metadata['uuid'] == old_metadata['uuid']
    assert frame['uuid'] == old_metadata['subMetas']['f9941']['uuid'] == entry['spriteFrame']
    assert [frame['userData'][key] for key in ('width', 'height', 'rawWidth', 'rawHeight')] == [width, height, width, height]
    row = rows[entry['id']]
    asset = assets[row['assetKey']]
    master = masters[asset['nativePsdLayer']]
    raw = master.topil().convert('RGBA')
    raw.putalpha(master.composite(viewport=master.bbox, force=True).getchannel('A'))
    assert np.array_equal(np.array(raw), np.array(image)), entry['id']
    assert definitions[entry['id']]['shape'] == row['shape']
    if entry['id'] in bindings:
        binding = bindings[entry['id']]
        node = prefab[binding['node']['__id__']]
        components = [prefab[c['__id__']] for c in node['_components']]
        transform = next(c for c in components if c['__type__'] == 'cc.UITransform')
        sprite = next(c for c in components if c['__type__'] == 'cc.Sprite')
        assert [transform['_contentSize'][key] for key in ('width', 'height')] == [width, height]
        assert [node['_lscale'][key] for key in ('x', 'y', 'z')] == [1, 1, 1]
        assert sprite['_spriteFrame']['__uuid__'] == frame['uuid']
        assert entry['actualSceneBox'] == row['box']
background = next(asset for key, asset in assets.items() if key.startswith('backgrounds/'))
assert filecmp.cmp(B / (background['path'] + '.png'),
                   snapshot / 'level-restaurant' / (background['path'] + '.png'), shallow=False)
result = dict(passed=True, scope='PNG and existing prefab sizes against original PSD',
              referencePSD=policy['referencePSD'], referencePSDUnmodified=True,
              referenceCanvas=list(reference.size), PNGSizesMatchedToPSD=84,
              actualPrefabSizesMatchedToPSD=len(bindings), runtimePixelToScene=1,
              originalArtworkOnly=not bool(overrides), approvedArtworkEdits=list(overrides),
              backgroundUnmodified=True,
              existingNodePositionsAndHierarchyPreserved=True,
              existingUnplacedConfigIDs=report['existingUnplacedConfigIDs'],
              textureBytes=sum(path.stat().st_size for path in B.rglob('*.png')))
for path in (R / 'docs/generated/restaurant-asset-check.json', O / '原PSD尺寸校验.json'):
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(json.dumps(result, ensure_ascii=False))
