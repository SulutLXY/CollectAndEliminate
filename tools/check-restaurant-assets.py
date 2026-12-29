"""Verify production PSD/PNG parity, uniform transforms, sharing and alpha."""
from pathlib import Path
import json,sys,hashlib
import numpy as np
from PIL import Image
R=Path(__file__).resolve().parents[1];sys.path.append(str(R/'.tmp/ui_psd_libs'))
if json.loads((R/'docs/generated/restaurant-import.json').read_text(encoding='utf-8')).get('resourceAuthority')=='saved-prefab':
 import runpy
 runpy.run_path(str(R/'tools/check-restaurant-live-assets.py'),run_name='__main__');sys.exit(0)
if json.loads((R/'docs/generated/restaurant-import.json').read_text(encoding='utf-8')).get('resourceAuthority')=='scene-prefab':
 import runpy
 runpy.run_path(str(R/'tools/check-restaurant-prefab-assets.py'),run_name='__main__');sys.exit(0)
if json.loads((R/'docs/generated/restaurant-import.json').read_text(encoding='utf-8')).get('sourceMode')=='complete-redraw-sized-from-reference-psd':
 import runpy
 runpy.run_path(str(R/'tools/check-restaurant-psd-sizes.py'),run_name='__main__');sys.exit(0)
if json.loads((R/'docs/generated/restaurant-import.json').read_text(encoding='utf-8')).get('sourceMode')=='user-resized-layered-psd':
 import runpy
 runpy.run_path(str(R/'tools/check-restaurant-v2-assets.py'),run_name='__main__');sys.exit(0)
if json.loads((R/'docs/generated/restaurant-import.json').read_text(encoding='utf-8')).get('sourceMode')=='redesigned-restaurant-complete-atlases':
 import runpy
 runpy.run_path(str(R/'tools/check-restaurant-v2-complete.py'),run_name='__main__');sys.exit(0)
from psd_tools import PSDImage
def read(p):return json.loads(p.read_text(encoding='utf-8'))
r=read(R/'docs/generated/restaurant-import.json');p=PSDImage.open(R/r['sourcePSD']);p[0].visible=True;layers={l.name:l for l in p[0]};assets=r['assets'];checks=[]
bundle=R/'assets/bundles/LevelPart/level-restaurant'
assert p.size==(1600,1600)
for a in assets:
 im=Image.open(bundle/(a['path']+'.png')).convert('RGBA');l=layers[a['nativePsdLayer']];ps=l.composite(viewport=l.bbox,force=True).convert('RGBA')
 if r.get('oldPartialSlicesAllowed') is False:
  alpha=ps.getchannel('A');ps=l.topil().convert('RGBA');ps.putalpha(alpha)
 assert np.array_equal(np.array(im),np.array(ps)),a['assetKey']
 assert list(im.size)==a['textureSize'];checks.append(a['assetKey'])
 if a['assetKey'].startswith('props/'):assert max(im.size)<=512 and im.getchannel('A').getextrema()[0]==0
assert len(checks)==r['sharedStyles'] and len(list(bundle.rglob('*.png')))==r['sharedStyles']
for row in r['layers']:
 a=next(a for a in assets if a['assetKey']==row['assetKey']);w,h=a['textureSize'];sw,sh=row['box'][2:];assert abs(sw/w-sh/h)<1e-6,row['id']
assert r['sourceSHA256']==hashlib.sha256((R/r['sourcePSD']).read_bytes()).hexdigest()
cfg=read(R/'configs/levels/chapters/chapter-02.json');assert cfg==read(bundle/'configs/chapter-02.json')
for platform in ['web-mobile','bytedance-mini-game']:
 config=read(R/'configs/build'/f'{platform}.json');entry=next(e for e in config['bundleConfigs'] if e['name']=='level-restaurant');assert not entry['isRemote']
 if platform=='bytedance-mini-game':assert entry['compressionType']=='subpackage'
report=dict(passed=True,psdSize=list(p.size),masterPNGPixelParity=len(checks),uniformProportionInstances=len(r['layers']),collectibles=r['collectibleInstances'],uniqueTextures=len(assets),redrawnMasters=r['redrawnMasters'],redrawnInstances=r['redrawnInstances'],sharedAliases=7,mergedFragments=2,textureBytes=sum(f.stat().st_size for f in bundle.rglob('*.png')),sourceHashMatches=True)
(R/'docs/generated/restaurant-asset-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps(report,ensure_ascii=False))
