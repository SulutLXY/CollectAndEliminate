"""Check actual authored 1800px PSD exports, transforms and reconstructed scene."""
from pathlib import Path
import json,sys,hashlib
import numpy as np
from PIL import Image
R=Path(__file__).resolve().parents[1];sys.path.append(str(R/'.tmp/ui_psd_libs'))
if json.loads((R/'docs/generated/livestream-import.json').read_text(encoding='utf-8')).get('sourceMode')=='approved-prefab-gameplay-v6':
 import runpy
 runpy.run_path(str(R/'tools/check-livestream-configured-assets.py'),run_name='__main__');sys.exit(0)
if json.loads((R/'docs/generated/livestream-import.json').read_text(encoding='utf-8')).get('sourceMode')=='prefab-authority-tight-alpha-v5':
 import runpy
 runpy.run_path(str(R/'tools/check-level003-trim.py'),run_name='__main__');sys.exit(0)
if json.loads((R/'docs/generated/livestream-import.json').read_text(encoding='utf-8')).get('sourceMode')=='prefab-authority-livingroom-clothes-v4':
 import runpy
 runpy.run_path(str(R/'tools/check-livestream-live-assets.py'),run_name='__main__');sys.exit(0)
if json.loads((R/'docs/generated/livestream-import.json').read_text(encoding='utf-8')).get('sourceMode')=='complete-livingroom-atlases-v3':
 import runpy
 runpy.run_path(str(R/'tools/check-livingroom-complete-v3.py'),run_name='__main__');sys.exit(0)
if json.loads((R/'docs/generated/livestream-import.json').read_text(encoding='utf-8')).get('sourceMode')=='native-livingroom-psd-v2':
 import runpy
 runpy.run_path(str(R/'tools/check-livestream-native-v2.py'),run_name='__main__');sys.exit(0)
if json.loads((R/'docs/generated/livestream-import.json').read_text(encoding='utf-8')).get('sourceMode')=='full-redraw-atlases':
 import runpy
 runpy.run_path(str(R/'tools/check-livestream-full-redraw.py'),run_name='__main__');sys.exit(0)
from psd_tools import PSDImage
def read(p):return json.loads(p.read_text(encoding='utf-8'))
r=read(R/'docs/generated/livestream-import.json');source=R/r['sourcePSD'];assert r['sourceSHA256']==hashlib.sha256(source.read_bytes()).hexdigest();p=PSDImage.open(source);assert p.size==(1800,1800)
ls={l.name:l for l in p.descendants() if not l.is_group()};B=R/'assets/bundles/LevelPart/level-livestream';images={}
for a in r['assets']:
 l=ls[a['nativePsdLayer']];im=Image.open(B/(a['path']+'.png')).convert('RGBA');raw=l.topil().convert('RGBA');raw.putalpha(l.composite(viewport=l.bbox,force=True).getchannel('A'));assert np.array_equal(np.array(im),np.array(raw)),l.name;images[a['assetKey']]=im
assert len(images)==120==len(list(B.rglob('*.png')))
prefab=read(B/'prefabs/chapters/Level003.prefab');root=prefab[prefab[0]['data']['__id__']];size=prefab[root['_components'][0]['__id__']]['_contentSize'];assert [size['width'],size['height']]==[1800,1800];assert [root['_lscale'][k] for k in ['x','y','z']]==[1,1,1]
bindings={c['id']:c for c in prefab if c.get('role')=='item'};canvas=images['backgrounds/直播客厅_背景'].copy()
for row in r['layers']:
 l=ls[row['sourceLayer']];x,y,w,h=row['box'];assert list(l.bbox)==[x,y,x+w,y+h];b=bindings[row['id']];n=prefab[b['node']['__id__']];assert n['_lpos']['x']==x+w/2-900 and n['_lpos']['y']==900-y-h/2
 ui=next(prefab[c['__id__']] for c in n['_components'] if prefab[c['__id__']]['__type__']=='cc.UITransform');assert [ui['_contentSize']['width'],ui['_contentSize']['height']]==[w,h];assert n['_lscale']['x']==n['_lscale']['y']==1;canvas.alpha_composite(images[row['assetKey']],(x,y))
O=R/'outputs/Level003_1800入库';canvas.convert('RGB').save(O/'项目PNG还原1800拼图.png');expected=np.array(p.composite(ignore_preview=True).convert('RGB'));diff=np.abs(np.array(canvas.convert('RGB')).astype(int)-expected.astype(int));assert diff.mean()<.5,('PSD/PNG reconstruction differs',diff.mean(),diff.max())
cfg=read(R/'configs/levels/chapters/chapter-03.json');assert cfg==read(B/'configs/chapter-03.json') and len(bindings)==len(cfg['items'])==119
result=dict(passed=True,sceneSize=[1800,1800],nativeScale=1,PNGPixelParity=len(images),authoredLayerCoordinatesVerified=119,scenePixelMeanError=float(diff.mean()),scenePixelMaxError=int(diff.max()),backgroundPixelParity=True,sourcePSDUnmodified=True,sourcePartialLayerCount=r['partialLayers'],hiddenPartsRedrawn=False)
(R/'docs/generated/livestream-asset-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps(result))
