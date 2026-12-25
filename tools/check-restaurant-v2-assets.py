"""Verify actual resized-PSD pixels, references, coordinates and native scale."""
from pathlib import Path
import sys,json,hashlib
import numpy as np
from PIL import Image
R=Path(__file__).resolve().parents[1];sys.path.append(str(R/'.tmp/ui_psd_libs'))
from psd_tools import PSDImage
def read(p):return json.loads(p.read_text(encoding='utf-8'))
r=read(R/'docs/generated/restaurant-import.json');B=R/r['scenePrefab'];B=B.parents[2];source=R/r['sourcePSD'];assert hashlib.sha256(source.read_bytes()).hexdigest()==r['sourceSHA256'];psd=PSDImage.open(source);assert psd.size==(1600,1600);ls={l.name:l for l in psd.descendants() if not l.is_group()};pf=read(R/r['scenePrefab']);bindings={o['id']:o for o in pf if o.get('role')=='item'};assert len(bindings)==84==r['collectibleInstances'];root=pf[pf[0]['data']['__id__']];assert [root['_lscale'][k] for k in ['x','y','z']]==[1,1,1]
assets={a['assetKey']:a for a in r['assets']};images={}
for key,a in assets.items():
 layer=ls[a['nativePsdLayer']];raw=layer.topil().convert('RGBA');raw.putalpha(layer.composite(viewport=layer.bbox,force=True).getchannel('A'));im=Image.open(B/(a['path']+'.png')).convert('RGBA');assert np.array_equal(np.array(raw),np.array(im)),key;images[key]=im
 if key.startswith('props/'):assert max(im.size)<=512
assert len(list(B.rglob('*.png')))==len(assets)==85
canvas=images['backgrounds/restaurant_v2_1600'].copy()
for row in r['layers']:
 b=bindings[row['id']];n=pf[b['node']['__id__']];cs=[pf[c['__id__']] for c in n['_components']];ui=next(c for c in cs if c['__type__']=='cc.UITransform');sprite=next(c for c in cs if c['__type__']=='cc.Sprite');x,y,w,h=row['box'];assert b['assetKey']==row['assetKey'];assert sprite['_spriteFrame']['__uuid__']==assets[row['assetKey']]['spriteFrame'];assert ui['_contentSize']['width']==w and ui['_contentSize']['height']==h;assert n['_lpos']['x']==x+w/2-800 and n['_lpos']['y']==800-y-h/2;assert [n['_lscale'][k] for k in ['x','y','z']]==[1,1,1];assert list(ls[row['nativePsdLayer']].bbox)==[x,y,x+w,y+h];canvas.alpha_composite(images[row['assetKey']],(x,y))
O=R/'outputs/Level002_新版餐厅_1600项目入库';canvas.convert('RGB').save(O/'1600_项目PNG实际引用拼回.png');expected=np.array(psd.composite(ignore_preview=True).convert('RGB'));error=np.abs(expected.astype(int)-np.array(canvas.convert('RGB')).astype(int));assert error.mean()<.5,(error.mean(),error.max());cfg=read(R/'configs/levels/chapters/chapter-02.json');assert cfg==read(B/'configs/chapter-02.json')
old=read(O/'替换前快照/docs/generated/restaurant-import.json');serialized=json.dumps(pf);assert all(a['spriteFrame'] not in serialized for a in old['assets'])
result=dict(passed=True,sceneSize=[1600,1600],PNGPixelParity=85,actualNewReferences=84,oldReferencesRemaining=0,nativeCoordinateChecks=84,nativeScale=1,sourcePSDUnmodified=True,backgroundPixelParity=True,partialArtworkCount=r['partialLayers'],scenePixelMeanError=float(error.mean()),scenePixelMaxError=int(error.max()));(R/'docs/generated/restaurant-asset-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps(result))
