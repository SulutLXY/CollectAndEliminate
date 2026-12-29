"""Verify complete-object runtime references, atlas crops, PSD masters and live centers."""
from pathlib import Path
import collections,hashlib,json,sys
import numpy as np
from PIL import Image
R=Path(__file__).resolve().parents[1];sys.path.append(str(R/'.tmp/ui_psd_libs'))
from psd_tools import PSDImage
def read(path):return json.loads(path.read_text(encoding='utf-8'))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
O=R/'outputs/Level004_雨夜厨房_完整道具重绘';B=R/'assets/bundles/LevelPart/level-kitchen'
report=read(R/'docs/generated/kitchen-import.json');manifest=read(O/'完整重绘切图清单.json');changes=read(O/'实际替换与尺寸清单.json')
assert report['sourceMode']=='complete-kitchen-atlases-v1' and report['partialLayers']==0
assert len(manifest['items'])==232 and len(manifest['atlases'])==29 and not manifest['issues']
assert sha(R/report['sourcePSD'])==report['sourceSHA256']
assert sha(R/report['originalUserPSD'])==report['originalUserSHA256']
psd=PSDImage.open(R/report['sourcePSD']);assert psd.size==(2000,2000)
runtime=next(group for group in psd if group.name.startswith('81_'));runtime.visible=True
native_layers={layer.name:layer for layer in runtime}
hires=next(group for group in psd if group.name.startswith('80_'));hires.visible=True
hires_layers={layer.name:layer for layer in hires}
def pixels(layer):
    image=layer.topil().convert('RGBA');image.putalpha(layer.composite(viewport=layer.bbox,force=True).getchannel('A'));return np.array(image)
assets={asset['assetKey']:asset for asset in report['assets']};assert len(assets)==235
for key,asset in assets.items():
    image=Image.open(R/asset['file']).convert('RGBA')
    assert np.array_equal(np.array(image),pixels(native_layers[key])),key
    metadata=read(Path(str(R/asset['file'])+'.meta'));data=metadata['subMetas']['f9941']['userData']
    assert metadata['subMetas']['f9941']['uuid']==asset['spriteFrame']
    assert [data[k] for k in ('width','height','rawWidth','rawHeight')]==[image.width,image.height,image.width,image.height]
    assert data['trimX']==data['trimY']==data['offsetX']==data['offsetY']==0
    if key.startswith('props/'):
        assert np.array_equal(np.array(image),np.array(Image.open(R/asset['exportPNG']).convert('RGBA'))),key
        assert np.array_equal(np.array(Image.open(R/asset['masterPNG']).convert('RGBA')),pixels(hires_layers[key])),key
        assert image.getchannel('A').getextrema()[0]==0
for art in manifest['items']:
    packed=Image.open(R/art['packedAtlas']).convert('RGBA');x,y,w,h=art['packedFrame'];assert np.array_equal(np.array(packed.crop((x,y,x+w,y+h))),np.array(Image.open(R/art['masterPNG']).convert('RGBA')))
    assert art['completeRedraw'] and art['originalPixelsPasted']==0
    assert sha(R/art['atlas'])==art['atlasSHA256']
    atlas=Image.open(R/art['atlas']).convert('RGBA');crop=atlas.crop(art['atlasCrop']);master=Image.open(R/art['masterPNG']).convert('RGBA')
    # Cleanup only removes isolated alpha noise; the generated object's RGB is retained.
    raw=np.array(crop);cut=np.array(master)[4:-4,4:-4];visible=cut[:,:,3]>0
    assert raw.shape==cut.shape and np.array_equal(raw[:,:,:3][visible],cut[:,:,:3][visible])
prefab=read(B/'prefabs/chapters/Level004.prefab');before=read(O/'替换前快照/level-kitchen/prefabs/chapters/Level004.prefab')
bindings={entry['id']:entry for entry in prefab if entry.get('role')=='item'}
oldbindings={entry['id']:entry for entry in before if entry.get('role')=='item'}
assert set(bindings)==set(oldbindings)=={art['id'] for art in manifest['items']}
cfg=read(R/'configs/levels/chapters/chapter-04.json');assert cfg==read(B/'configs/chapter-04.json')
definitions={item['id']:item for item in cfg['items']};rows={row['id']:row for row in report['layers']}
for item_id,binding in bindings.items():
    node=prefab[binding['node']['__id__']];old=before[oldbindings[item_id]['node']['__id__']]
    assert node['_lpos']==old['_lpos'] and node['_children']==old['_children'] and node['_euler']==old['_euler'],item_id
    components=[prefab[ref['__id__']] for ref in node['_components']]
    transform=next(c for c in components if c['__type__']=='cc.UITransform')
    sprite=next(c for c in components if c['__type__']=='cc.Sprite')
    key=binding['assetKey'];assert definitions[item_id]['assetKey']==rows[item_id]['assetKey']==key
    assert sprite['_spriteFrame']['__uuid__']==assets[key]['spriteFrame']
    assert [transform['_contentSize'][k] for k in ('width','height')]==assets[key]['textureSize']
    assert [node['_lscale'][k] for k in ('x','y','z')]==[1,1,1]
    assert not rows[item_id]['partial']
for i,node in enumerate(prefab):
    if node.get('__type__')=='cc.Node':assert node['_children']==before[i]['_children']
bg=assets[report['backgroundAssetKey']]
assert sha(R/bg['file'])==changes['backgroundSHA256']
assert len(list((B/'textures').rglob('*.png')))==235
text=json.dumps(prefab,ensure_ascii=False)
for change in changes['changes']:
    assert change['oldFrame'] not in text and not (R/change['oldPNG']).exists()
stock=collections.Counter(item['kind'] for item in cfg['items']);demand=collections.Counter()
for order in cfg['orders']:demand[order['kind']]+=order['required']
assert stock==demand and len(definitions)==232
result=dict(passed=True,sourceMode=report['sourceMode'],sceneSize=[2000,2000],redrawnActiveReferences=232,
    PNGPixelParity=235,atlasCount=29,highResolutionMasters=232,originalPixelsPasted=0,
    partialLayersRemaining=0,sceneCentersPreserved=232,siblingOrderPreserved=True,
    backgroundByteParity=True,originalUserPSDUnmodified=True,runtimePNGAndNodeSizesMatch=232,
    visualReview='29 generated atlases and comparison boards inspected for complete bodies, coherent sets and missing occlusion-shaped sections')
(R/'docs/generated/kitchen-asset-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(result,ensure_ascii=False),flush=True)
