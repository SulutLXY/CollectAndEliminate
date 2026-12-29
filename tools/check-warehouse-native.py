from pathlib import Path
import json,sys,hashlib,math
ROOT=Path(__file__).resolve().parents[1];sys.path.append(str(ROOT/'.tmp/ui_psd_libs'))
from PIL import Image
import numpy as np
from psd_tools import PSDImage
def read(p):return json.loads(p.read_text(encoding='utf-8'))
if read(ROOT/'configs/levels/warehouse-collection.json').get('layoutRevision')=='saved-prefab':
 import runpy
 runpy.run_path(str(ROOT/'tools/check-warehouse-live-assets.py'),run_name='__main__');sys.exit(0)
r=read(ROOT/'docs/generated/warehouse-import.json');b=ROOT/'assets/bundles/LevelPart/level-warehouse'
psd=PSDImage.open(ROOT/r['sourcePSD']);g=next(g for g in psd if g.name.startswith('90_'));g.visible=True
layers={l.name:l for l in g.descendants() if not l.is_group()}
for group in psd:
 if group.name.startswith('80_'):
  group.visible=True;layers.update({l.name:l for l in group.descendants() if not l.is_group()})
prefab=read(ROOT/r['scenePrefab']);nodes={n['_name']:n for n in prefab if n.get('__type__')=='cc.Node'}
assert prefab[prefab[0]['data']['__id__']]['_lscale']=={'__type__':'cc.Vec3','x':1,'y':1,'z':1}
asset_map={a['assetKey']:a for a in r['assets']};frames={}
for a in r['assets']:
 png=b/(a['path']+'.png');image=Image.open(png).convert('RGBA');layer=layers[a['nativePsdLayer']]
 source=layer.topil().convert('RGBA');source.putalpha(layer.composite(viewport=layer.bbox,force=True).getchannel('A'))
 assert image.size==source.size==tuple(a['textureSize'])
 assert np.array_equal(np.array(image),np.array(source)),a['assetKey']
 assert image.getchannel('A').getbbox()
 if a['assetKey'].startswith('props/'):assert image.getchannel('A').getextrema()[0]==0,'lost PSD transparency'
 assert a['spriteFrame'] not in frames;frames[a['spriteFrame']]=a['assetKey']
for row in r['layers']:
 node=nodes[row['name']];x,y,w,h=row['box'];scale=[node['_lscale'][axis] for axis in ['x','y','z']]
 assert scale==row['nodeScale'] and all(math.isfinite(v) and v!=0 for v in scale),('invalid authored node scale',row['name'])
 assert abs(node['_lpos']['x']-(x+w/2-627))<.001
 assert abs(node['_lpos']['y']-(627-y-h/2))<.001
 components=[prefab[c['__id__']] for c in node['_components']];size=next(c for c in components if c['__type__']=='cc.UITransform')['_contentSize']
 assert [size['width'],size['height']]==[w,h]
 sprite=next(c for c in components if c['__type__']=='cc.Sprite')
 assert sprite['_spriteFrame']['__uuid__']==asset_map[row['assetKey']]['spriteFrame']
 if r.get('spriteRevision') and row['assetKey'].startswith('props/'):
  assert abs(node['_euler']['z']-row['rotationDegrees'])<.001
  half=math.radians(row['rotationDegrees'])/2
  assert abs(node['_lrot']['z']-math.sin(half))<.00001 and abs(node['_lrot']['w']-math.cos(half))<.00001
assert len(asset_map)==r['sharedStyles']
cleanup=read(ROOT/'docs/generated/warehouse-resource-cleanup.json')
retained=cleanup.get('retained',[]) if cleanup.get('classificationAuthority')=='texture-folder' else []
ledger=read(ROOT/'configs/campaigns/human-unclaimed-v2/assets.json')['entries']
for entry in retained:
 assert entry.get('aliases'),('unexplained retained texture',entry)
 for alias in entry['aliases']:
  asset=next(a for a in ledger if a['id']==alias)
  assert asset['path']==(b/entry['path']).relative_to(ROOT).as_posix(),('retained alias path mismatch',alias)
expected={a['path']+'.png' for a in r['assets']}|{a['path'] for a in retained}
actual={p.relative_to(b).as_posix() for p in (b/'textures').rglob('*.png')}
assert actual==expected,('unregistered or missing runtime textures',actual^expected)
registry=read(ROOT/'configs/levels/registry.json');level=next(l for l in registry['levels'] if l.get('progressId')==1)
assert level['scenePresentation']=='native-pan' and level['designSize']==[1254,1254]
report={'passed':True,'canvas':[1254,1254],'sceneScale':1,'pngCount':len(asset_map),'sceneInstances':len(r['layers']),
    'pngPixelsMatchNativePsdLayers':True,'alphaVerified':True,'allNativeInstanceBoundsVerified':True,
    'onePngPerStyle':True,'authoredMirrorsPreserved':sum(row['nodeScale'][0]<0 for row in r['layers']),'authoredTransformsPreserved':True,'markerRotationsVerified':r['stock'].get('marker',0),'originalPsdSHA256':hashlib.sha256((ROOT/r['sourcePSD']).read_bytes()).hexdigest()}
(ROOT/'docs/generated/warehouse-native-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps(report,ensure_ascii=False))
