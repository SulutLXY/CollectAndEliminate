"""Check kitchen native pixels, PSD coordinates, fixed furniture and inventory."""
from pathlib import Path
import collections,hashlib,json,math,sys
import numpy as np
from PIL import Image
R=Path(__file__).resolve().parents[1];sys.path.append(str(R/'.tmp/ui_psd_libs'))
from psd_tools import PSDImage
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
report=read(R/'docs/generated/kitchen-import.json');source=R/report['sourcePSD'];assert sha(source)==report['sourceSHA256']
if report.get('sourceMode')=='prefab-authority-kitchen-ortho30-v2':
    import runpy
    runpy.run_path(str(R/'tools/check-kitchen-ortho30.py'),run_name='__main__');raise SystemExit(0)
if report.get('sourceMode')=='complete-kitchen-atlases-v1':
    import runpy
    runpy.run_path(str(R/'tools/check-kitchen-complete-v1.py'),run_name='__main__');raise SystemExit(0)
psd=PSDImage.open(source);W,H=psd.size;assert [W,H]==report['designSize']==[2000,2000]
layers={l.name:l for l in psd.descendants() if not l.is_group()};B=R/'assets/bundles/LevelPart/level-kitchen'
data=read(R/report['scenePrefab']);root=data[data[0]['data']['__id__']]
component=lambda node,kind:next(data[r['__id__']] for r in node['_components'] if data[r['__id__']]['__type__']==kind)
assert [component(root,'cc.UITransform')['_contentSize'][k] for k in ('width','height')]==[W,H]
assert [root['_lscale'][k] for k in ('x','y','z')]==[1,1,1]
cfg=read(R/'configs/levels/chapters/chapter-04.json');assert cfg==read(B/'configs/chapter-04.json')
assets={a['assetKey']:a for a in report['assets']};images={}
for key,a in assets.items():
    path=R/a['file'];image=Image.open(path).convert('RGBA');layer=layers[a['nativePsdLayer']]
    native=layer.topil().convert('RGBA');native.putalpha(layer.composite(viewport=layer.bbox,force=True).getchannel('A'));native=native.crop(native.getchannel('A').getbbox())
    assert image.size==native.size==tuple(a['textureSize'])
    assert np.array_equal(np.array(image),np.array(native)),key
    assert hashlib.sha256(image.tobytes()).hexdigest()==a['pixelSHA256']
    m=read(Path(str(path)+'.meta'));frame=m['subMetas']['f9941'];d=frame['userData']
    assert frame['uuid']==a['spriteFrame'] and not d['packable']
    assert [d[k] for k in ('width','height','rawWidth','rawHeight')]==[image.width,image.height]*2
    assert d['trimX']==d['trimY']==d['offsetX']==d['offsetY']==0
    images[key]=image
bindings={o['id']:o for o in data if o.get('role') in ('item','furniture')};items={i['id']:i for i in cfg['items']}
assert {k for k,b in bindings.items() if b['role']=='item'}==set(items)=={r['id'] for r in report['layers']}
assert len(report['furniture'])==2
canvas=images[report['backgroundAssetKey']].copy()
for row in report['furniture']+report['layers']:
    b=bindings[row['id']];node=data[b['node']['__id__']];x,y,w,h=row['box'];key=row['assetKey']
    assert b['assetKey']==key and b['role']==row['role']
    assert component(node,'cc.Sprite')['_spriteFrame']['__uuid__']==assets[key]['spriteFrame']
    assert [component(node,'cc.UITransform')['_contentSize'][k] for k in ('width','height')]==[w,h]
    assert math.isclose(node['_lpos']['x'],x+w/2-W/2,abs_tol=1e-9)
    assert math.isclose(node['_lpos']['y'],H/2-y-h/2,abs_tol=1e-9)
    assert [node['_lscale'][k] for k in ('x','y','z')]==[1,1,1]
    assert list(layers[row['sourceLayer']].bbox)==row['sourceBounds']
    if row['role']=='item':assert items[row['id']]['shape']==row['shape'] and items[row['id']]['assetKey']==key
    else:assert row['id'] not in items and data[node['_parent']['__id__']]['_name']=='Furniture'
    canvas.alpha_composite(images[key],(x,y))
expected=np.array(psd.composite(ignore_preview=True).convert('RGB'));diff=np.abs(np.array(canvas.convert('RGB')).astype(int)-expected.astype(int));assert diff.mean()<.7
O=R/report['outputDirectory'];canvas.convert('RGB').save(O/'项目实际引用PNG拼回.png')
assert np.array_equal(np.array(images[report['backgroundAssetKey']].convert('RGB')),np.array(Image.open(O/'图1_空场景2000.png').convert('RGB')))
sourceRGB=np.array(Image.open(O/'图2_堆叠2000.png').convert('RGB'))
for row in report['furniture']+report['layers']:
    x,y,w,h=row['box'];im=np.array(images[row['assetKey']]);mask=im[:,:,3]>0
    assert np.array_equal(im[:,:,:3][mask],sourceRGB[y:y+h,x:x+w][mask]),row['id']
runtime={p.resolve() for p in (B/'textures').rglob('*.png')};assert runtime=={(R/a['file']).resolve() for a in assets.values()}
stock=collections.Counter(i['kind'] for i in cfg['items']);demand=collections.Counter()
for i,o in enumerate(cfg['orders']):
    assert 3<=o['required']<=7 and o['kind'] not in [p['kind'] for p in cfg['orders'][max(0,i-2):i]]
    demand[o['kind']]+=o['required']
assert stock==demand==report['stock'] and sum(stock.values())==report['collectibleInstances']
entry=next(e for e in read(R/'configs/levels/registry.json')['levels'] if e['id']=='chapter-04');assert entry['designSize']==[W,H] and entry['scenePresentation']=='cover-pan'
folder=R/'configs/campaigns/human-unclaimed-v2/levels/level-004';level=read(folder/'level.json')
assert level['completion']['collectibleCount']==len(items) and level['orderWaves'][0]['orders']==cfg['orders']
assert len(read(folder/'props.json')['instances'])==len(items) and read(folder/'scene.json')['designSize']==[W,H]
result=dict(passed=True,designSize=[W,H],PNGPixelParity=len(images),nativeSourceRGBParity=len(bindings),authoredCoordinatesVerified=len(bindings),
    collectibles=len(items),fixedFurniture=len(report['furniture']),backgroundPixelParity=True,additionalScaling=False,
    partialProps=report['partialLayers'],hiddenPartsRedrawn=False,sceneMeanError=float(diff.mean()),orders=len(cfg['orders']),stock=dict(stock))
(R/'docs/generated/kitchen-asset-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(result,ensure_ascii=False),flush=True)
