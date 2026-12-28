"""Export existing complete props at the original PSD's native pixel sizes."""
from pathlib import Path
import copy
import hashlib
import json
import re
import shutil

import cv2
import numpy as np

R = Path(__file__).resolve().parents[1]
exec(compile((R / 'tools/import-ui-psd.py').read_text(encoding='utf-8').split('\nPAGES=')[0],
             str(R / 'tools/import-ui-psd.py'), 'exec'))
from psd_tools.api.layers import Group, PixelLayer

O = R / 'outputs/Level002_按原PSD尺寸校正_20261225'
B = bundle_dir('level-restaurant')
SNAPSHOT = O / '替换前快照'


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


override_file = R / 'configs/art/restaurant-prop-art-overrides.json'
overrides = {item['id']: item for item in read(override_file)['items']} if override_file.exists() else {}
O.mkdir(parents=True, exist_ok=True)
if not SNAPSHOT.exists():
    # Subsequent runs always use this immutable input, never resample an export.
    SNAPSHOT.mkdir()
    shutil.copytree(B, SNAPSHOT / 'level-restaurant')
    for relative in ('docs/generated/restaurant-import.json',
                     'configs/levels/chapters/chapter-02.json',
                     'configs/levels/restaurant-collection.json',
                     'configs/art/restaurant-sprite-revision.json',
                     'configs/campaigns/human-unclaimed-v2/assets.json'):
        target = SNAPSHOT / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(R / relative, target)
    shutil.copytree(R / 'configs/campaigns/human-unclaimed-v2/levels/level-002',
                    SNAPSHOT / 'production-level-002')

prefab_authority = (R / 'configs/art/restaurant-prefab-inventory.json').exists()
report = read(R / 'docs/generated/restaurant-import.json') if prefab_authority else read(SNAPSHOT / 'docs/generated/restaurant-import.json')
reference_path = R / report['originalUserPSD']
reference_hash = digest(reference_path)
reference = PSDImage.open(reference_path)
assert reference.size == (1600, 1600)
reference_layers = {}
for layer in reference.descendants():
    match = re.match(r'^(\d{3})_', layer.name)
    if match and not layer.is_group():
        index = int(match[1])
        assert index not in reference_layers
        reference_layers[index] = layer
assert len(reference_layers) == 84
assets = {a['assetKey']: a for a in report['assets']}
data = read(B / 'prefabs/chapters/Level002.prefab') if prefab_authority else read(SNAPSHOT / 'level-restaurant/prefabs/chapters/Level002.prefab')
before = copy.deepcopy(data)
bindings = {b['id']: b for b in data if b.get('role') == 'item'}
cfg = read(R / 'configs/levels/chapters/chapter-02.json') if prefab_authority else read(SNAPSHOT / 'configs/levels/chapters/chapter-02.json')
definitions = {i['id']: i for i in cfg['items']}
if prefab_authority:
    report['layers'] = [row for row in report['layers'] if row['id'] in bindings]
images, changes = {}, []
background_key = next(key for key in assets if key.startswith('backgrounds/'))
images[background_key] = Image.open(SNAPSHOT / 'level-restaurant' /
                                    (assets[background_key]['path'] + '.png')).convert('RGBA')

for row in report['layers']:
    layer = reference_layers[row['index']]
    x, y, right, bottom = layer.bbox
    width, height = right - x, bottom - y
    asset = assets[row['assetKey']]
    override = overrides.get(row['id'])
    input_path = R / override['sourcePNG'] if override else SNAPSHOT / 'level-restaurant' / (asset['path'] + '.png')
    if override:
        assert digest(input_path) == override['sourceSHA256']
        row.update(displayName=override['name'], name=f'{row["index"]:03d}_{override["name"]}')
        definitions[row['id']]['name'] = override['name']
    source = Image.open(input_path).convert('RGBA')
    factor = min(width / source.width, height / source.height)
    scaled_size = (max(1, round(source.width * factor)), max(1, round(source.height * factor)))
    scaled = source.resize(scaled_size, Image.Resampling.LANCZOS)
    offset = ((width - scaled.width) // 2, (height - scaled.height) // 2)
    image = Image.new('RGBA', (width, height))
    image.alpha_composite(scaled, offset)
    output = O / '按PSD尺寸PNG' / row['kind'] / f'{row["index"]:03d}.png'
    output.parent.mkdir(parents=True, exist_ok=True)
    image.save(output, optimize=True)
    path = B / (asset['path'] + '.png')
    image.save(path, optimize=True)
    metadata_path = Path(str(path) + '.meta')
    metadata = read(metadata_path)
    frame = metadata['subMetas']['f9941']['userData']
    frame.update(width=width, height=height, rawWidth=width, rawHeight=height,
                 trimX=0, trimY=0, offsetX=0, offsetY=0, trimType='custom', packable=False)
    write(metadata_path, metadata)
    # Preserve the user's current placement/deletions; this task changes sizes.
    binding = bindings.get(row['id'])
    previous_node_size = None
    scene_x, scene_y = x, y
    if binding:
        node = data[binding['node']['__id__']]
        if override:
            node['_name'] = row['name']
        components = [data[c['__id__']] for c in node['_components']]
        transform = next(c for c in components if c['__type__'] == 'cc.UITransform')
        previous_node_size = [transform['_contentSize'][key] for key in ('width', 'height')]
        transform['_contentSize'].update(width=width, height=height)
        scene_x, scene_y = node['_lpos']['x'] + 800 - width / 2, 800 - node['_lpos']['y'] - height / 2
        assert [node['_lscale'][key] for key in ('x', 'y', 'z')] == [1, 1, 1]
    # Click geometry follows the actual exported pixels, including letterboxing.
    contours, _ = cv2.findContours(np.uint8(np.array(image.getchannel('A')) > 90),
                                   cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    polygons = [cv2.approxPolyDP(c, .5, True).reshape(-1, 2)
                for c in contours if cv2.contourArea(c) > 1]
    shape = [[round(float(value), 7) for px, py in polygon
              for value in (px / width, py / height)] for polygon in polygons if len(polygon) >= 3]
    assert shape, row['id']
    definitions[row['id']]['shape'] = shape
    row.update(box=[scene_x, scene_y, width, height], shape=shape, uniformPixelToScene=1,
               referencePSDLayer=layer.name, nativePsdLayer=row['assetKey'], placed=bool(binding))
    asset.update(textureSize=[width, height], nativePsdLayer=row['assetKey'])
    images[row['assetKey']] = image
    changes.append(dict(id=row['id'], index=row['index'], name=row['displayName'],
                        referenceLayer=layer.name, referenceBox=[x, y, width, height],
                        beforePNGSize=list(source.size), afterPNGSize=[width, height],
                        sourceUniformScale=factor, sourceResizedSize=list(scaled_size),
                        transparentPaddingOffset=list(offset), png=output.relative_to(R).as_posix(),
                        runtimePNG=path.relative_to(R).as_posix(),
                        beforeNodeSize=previous_node_size, placed=bool(binding),
                        actualSceneBox=[scene_x, scene_y, width, height],
                        spriteFrame=asset['spriteFrame']))

for index, node in enumerate(data):
    if node.get('__type__') == 'cc.Node':
        for field in ('_lpos', '_lscale', '_lrot', '_euler', '_parent', '_children'):
            assert node[field] == before[index][field], (node['_name'], field)

source = O / 'Level002_1600_原PSD尺寸校正.psd'
psd = PSDImage.new('RGB', (1600, 1600))
masters = Group.new(psd, '80_运行PNG母版_原PSD尺寸_隐藏')
masters.visible = False
for key, image in images.items():
    PixelLayer.frompil(image, masters, name=key)
scene = Group.new(psd, '90_按原PSD坐标和尺寸拼回')
PixelLayer.frompil(images[background_key], scene, name='000_背景_未修改')
canvas = images[background_key].copy()
for row in report['layers']:
    if not row['placed']:
        continue
    x, y, width, height = row['box']
    image = images[row['assetKey']]
    PixelLayer.frompil(image, scene, name=row['name'], left=round(x), top=round(y))
    canvas.alpha_composite(image, (round(x), round(y)))
for layer in psd.descendants():
    layer.name = layer.name
psd.save(source)
canvas.convert('RGB').save(O / '按原PSD尺寸_项目实际引用拼回.png')
source_path = source.relative_to(R).as_posix()
source_hash = digest(source)
reference_relative = reference_path.relative_to(R).as_posix()
size_policy = dict(version='restaurant-psd-size-v4',
                   referencePSD=reference_relative, referenceSHA256=reference_hash,
                   referenceCanvas=[1600, 1600], algorithm='uniform-fit-original-PSD-layer-canvas',
                   runtimePixelToScene=1, artworkChanged=bool(overrides),
                   approvedArtworkEdits=list(overrides), items=changes)
write(R / 'configs/art/restaurant-size-reference.json', size_policy)
write(O / '原PSD尺寸对照清单.json', size_policy)
report.update(sourcePSD=source_path, sourceSHA256=source_hash,
              sourceMode='complete-redraw-sized-from-reference-psd',
              sizeReferencePSD=reference_relative, sizeReferenceSHA256=reference_hash,
              sizingManifest='configs/art/restaurant-size-reference.json',
              runtimePixelToScene=1, artDeliveryDirectory=O.relative_to(R).as_posix(),
              placedInstances=len(bindings),
              existingUnplacedConfigIDs=[row['id'] for row in report['layers'] if not row['placed']],
              newArtworkApplied=len(overrides), assets=list(assets.values()),
              textureBytes=sum(path.stat().st_size for path in B.rglob('*.png')))
data[data[0]['data']['__id__']]['__editorExtras__'].update(
    sourcePSD=source_path, sourceSHA256=source_hash, restaurantSpriteRevision='restaurant-psd-size-v4')
write(B / 'prefabs/chapters/Level002.prefab', data)
write(R / 'configs/levels/chapters/chapter-02.json', cfg)
write(B / 'configs/chapter-02.json', cfg)
scene_items = read(B / 'configs/scene-items.json')
scene_items['items'] = cfg['items']
write(B / 'configs/scene-items.json', scene_items)
write(R / 'docs/generated/restaurant-import.json', report)
if prefab_authority:
    inventory_path = R / 'configs/art/restaurant-prefab-inventory.json'
    inventory = read(inventory_path)
    inventory['authorityPrefabSHA256'] = digest(B / 'prefabs/chapters/Level002.prefab')
    write(inventory_path, inventory)
policy = read(R / 'configs/levels/restaurant-collection.json')
policy['sourcePSD'] = source_path
write(R / 'configs/levels/restaurant-collection.json', policy)
write(R / 'configs/art/restaurant-sprite-revision.json',
      dict(version='restaurant-psd-size-v4', sourcePSD=source_path, sourceSHA256=source_hash,
           sourceMode=report['sourceMode'], sizeReferencePSD=reference_relative,
           sizeReferenceSHA256=reference_hash, sizingManifest=report['sizingManifest'],
           runtimePixelToScene=1, redrawnMasters=len(changes), newlyRedrawnThisPass=len(overrides),
           partialOriginalSlicesAllowed=False))
campaign = R / 'configs/campaigns/human-unclaimed-v2'
ledger = read(campaign / 'assets.json')
runtime_paths = {change['runtimePNG'] for change in changes}
for entry in ledger['entries']:
    if entry.get('path') in runtime_paths or entry.get('path') == (B / (assets[background_key]['path'] + '.png')).relative_to(R).as_posix():
        entry.update(sourcePsd=source_path, reviewStatus='complete-redraw-PSD-size-matched')
write(campaign / 'assets.json', ledger)
production = campaign / 'levels/level-002'
props = read(production / 'props.json')
for instance in props['instances']:
    instance['shape'] = definitions[instance['id']]['shape']
write(production / 'props.json', props)
production_scene = read(production / 'scene.json')
production_scene['sourcePsd'] = source_path
write(production / 'scene.json', production_scene)
assert digest(reference_path) == reference_hash
print(json.dumps(dict(resizedProps=len(changes), referenceCanvas=list(reference.size),
                      originalPSDUnmodified=True, runtimePixelToScene=1,
                      largestProp=max(max(row['afterPNGSize']) for row in changes),
                      artworkChanged=bool(overrides), textureBytes=report['textureBytes'])))
