"""Verify Level003 against the current user PSD, native exports and active bindings."""
from pathlib import Path
import collections,hashlib,json,math,sys
import numpy as np
from PIL import Image
R=Path(__file__).resolve().parents[1];sys.path.append(str(R/'.tmp/ui_psd_libs'))
from psd_tools import PSDImage
def read(path):return json.loads(path.read_text(encoding='utf-8-sig'))
report=read(R/'docs/generated/livestream-import.json')
assert report['sourceMode']=='native-livingroom-psd-v2'
source=R/report['sourcePSD'];source_hash=hashlib.sha256(source.read_bytes()).hexdigest()
assert source_hash==report['sourceSHA256']
psd=PSDImage.open(source);W,H=psd.size;assert [W,H]==report['designSize']
layers={layer.name:layer for layer in psd.descendants() if not layer.is_group()}
B=R/'assets/bundles/LevelPart/level-livestream';prefab=read(B/'prefabs/chapters/Level003.prefab')
cfg=read(R/'configs/levels/chapters/chapter-03.json');assert cfg==read(B/'configs/chapter-03.json')
root=prefab[prefab[0]['data']['__id__']]
def component(node,kind):return next(prefab[c['__id__']] for c in node['_components'] if prefab[c['__id__']]['__type__']==kind)
assert [component(root,'cc.UITransform')['_contentSize'][k] for k in ('width','height')]==[W,H]
assert [root['_lscale'][k] for k in ('x','y','z')]==[1,1,1]
assets={asset['assetKey']:asset for asset in report['assets']};images={}
for key,asset in assets.items():
    path=R/asset['file'];image=Image.open(path).convert('RGBA');layer=layers[asset['nativePsdLayer']]
    native=layer.topil().convert('RGBA');native.putalpha(layer.composite(viewport=layer.bbox,force=True).getchannel('A'))
    crop=native.getchannel('A').getbbox();native=native.crop(crop)
    assert image.size==tuple(asset['textureSize'])==native.size
    assert np.array_equal(np.array(image),np.array(native)),key
    assert np.array_equal(np.array(image),np.array(Image.open(R/asset['exportPNG']).convert('RGBA'))),key
    metadata=read(Path(str(path)+'.meta'));frame=metadata['subMetas']['f9941'];data=frame['userData']
    assert frame['uuid']==asset['spriteFrame']
    assert [data[k] for k in ('width','height','rawWidth','rawHeight')]==[image.width,image.height,image.width,image.height]
    assert data['trimX']==data['trimY']==data['offsetX']==data['offsetY']==0
    assert not data['packable'];images[key]=image
bindings={entry['id']:entry for entry in prefab if entry.get('role')=='item'}
items={item['id']:item for item in cfg['items']}
assert set(bindings)==set(items)=={row['id'] for row in report['layers']}
assert len(bindings)==report['collectibleInstances']
bgkey=report['backgroundAssetKey'];canvas=images[bgkey].copy()
order=[]
def walk(node):
    for ref in node['_components']:
        c=prefab[ref['__id__']]
        if c.get('role')=='item':order.append(c['id'])
    for ref in node['_children']:walk(prefab[ref['__id__']])
walk(root);assert order==[row['id'] for row in report['layers']]
for row in report['layers']:
    binding=bindings[row['id']];node=prefab[binding['node']['__id__']]
    key=row['assetKey'];assert binding['assetKey']==items[row['id']]['assetKey']==key
    assert component(node,'cc.Sprite')['_spriteFrame']['__uuid__']==assets[key]['spriteFrame']
    x,y,w,h=row['box'];assert [component(node,'cc.UITransform')['_contentSize'][k] for k in ('width','height')]==[w,h]
    assert math.isclose(node['_lpos']['x'],x+w/2-W/2,abs_tol=1e-9)
    assert math.isclose(node['_lpos']['y'],H/2-y-h/2,abs_tol=1e-9)
    assert [node['_lscale'][k] for k in ('x','y','z')]==[1,1,1] and node['_euler']['z']==0
    layer=layers[row['sourceLayer']];assert list(layer.bbox)==row['sourceBounds']
    crop=row['alphaCrop'];assert x==layer.left+crop[0] and y==layer.top+crop[1]
    canvas.alpha_composite(images[key],(x,y))
scene=np.array(canvas.convert('RGB'));expected=np.array(psd.composite(ignore_preview=True).convert('RGB'))
diff=np.abs(scene.astype(int)-expected.astype(int));assert diff.mean()<.6
O=R/report['outputDirectory'];canvas.convert('RGB').save(O/'项目实际引用PNG拼回.png')
for path in report['removedOldTextureFiles']:
    assert not (R/path).exists() and not Path(str(R/path)+'.meta').exists()
runtime_files={path.resolve() for pattern in ('*.png','*.jpg','*.jpeg') for path in (B/'textures').rglob(pattern)}
expected_files={(R/asset['file']).resolve() for asset in assets.values()}|{(R/path).resolve() for path in report['retainedSharedTextureFiles']}
assert runtime_files==expected_files
registry=read(R/'configs/levels/registry.json');entry=next(e for e in registry['levels'] if e['id']=='chapter-03')
assert entry['designSize']==[W,H]
policy=read(R/'configs/levels/livestream-collection.json');assert policy['sceneSize']==[W,H]
stock=collections.Counter(item['kind'] for item in cfg['items']);demand=collections.Counter()
for order in cfg['orders']:demand[order['kind']]+=order['required']
assert stock==demand==report['stock']
folder=R/'configs/campaigns/human-unclaimed-v2/levels/level-003'
assert read(folder/'scene.json')['designSize']==[W,H]
assert read(folder/'level.json')['completion']['collectibleCount']==len(items)
assert read(folder/'level.json')['orderWaves'][0]['orders']==cfg['orders']
assert len(read(folder/'props.json')['instances'])==len(items)
assert read(B/'configs/scene-items.json')['items']==cfg['items']
result=dict(passed=True,sourceMode=report['sourceMode'],sceneSize=[W,H],scenePresentation=entry['scenePresentation'],
    PNGPixelParity=len(images),authoredLayerCoordinatesVerified=len(items),prefabBoundItems=len(items),
    additionalTextureScaling=False,backgroundPixelParity=True,sourcePSDUnmodified=True,
    sourcePartialLayerCount=report['partialLayers'],hiddenPartsRedrawn=False,
    removedOldTextureCount=len(report['removedOldTextureFiles']),retainedSharedTextureCount=len(report['retainedSharedTextureFiles']),
    activeTextureCount=len(runtime_files),scenePixelMeanError=float(diff.mean()),scenePixelMaxError=int(diff.max()),stock=dict(stock))
(R/'docs/generated/livestream-asset-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(result,ensure_ascii=False),flush=True)
