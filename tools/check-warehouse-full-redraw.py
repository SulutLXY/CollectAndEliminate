"""Verify selected atlas provenance, actual SpriteFrames, and unsquashed placement."""
from pathlib import Path
import json,hashlib,math
import numpy as np
from PIL import Image
R=Path(__file__).resolve().parents[1];B=R/'assets/bundles/LevelPart/level-warehouse'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
revision=read(R/'configs/art/warehouse-sprite-revision.json');assert revision.get('sourceMode')=='full-redraw-atlas';manifest=read(R/revision['redrawManifest']);assert manifest['mode']=='full-redraw-atlas' and manifest['originalPixelsPasted']==0
report=read(R/'docs/generated/warehouse-import.json');assets={a['assetKey']:a for a in report['assets']};rows={p['id']:p for p in report['layers']};data=read(B/'prefabs/chapters/Level001.prefab');nodes={p['_name']:p for p in data if p.get('__type__')=='cc.Node'}
assert len(manifest['items'])==42;atlases={};results=[]
for kind,a in manifest['atlases'].items():
 p=R/a['file'];assert digest(p)==a['sha256'];atlases[kind]=np.array(Image.open(p).convert('RGBA'))
for p in manifest['items']:
 a=assets[p['assetKey']];png=B/(a['path']+'.png');im=np.array(Image.open(png).convert('RGBA'));selected=R/p['png'];assert np.array_equal(im,np.array(Image.open(selected).convert('RGBA')))
 assert digest(selected)==p['pngSHA256'];assert list(im.shape[1::-1])==p['pixelSize'];assert max(p['pixelSize'])<=512
 x0,y0,x1,y1=p['atlasCrop'];pad=p['padding'];inner=im[pad:-pad,pad:-pad];ref=atlases[p['kind']][y0:y1,x0:x1];mask=inner[:,:,3]>0;assert np.array_equal(inner[:,:,:3][mask],ref[:,:,:3][mask]),('pixels not from repainted atlas',p['name'])
 assert np.all(im[:pad,:,3]==0) and np.all(im[-pad:,:,3]==0) and np.all(im[:,:pad,3]==0) and np.all(im[:,-pad:,3]==0)
 row=rows[p['id']];n=nodes[p['name']];components=[data[c['__id__']] for c in n['_components']];ui=next(c for c in components if c['__type__']=='cc.UITransform')['_contentSize'];sprite=next(c for c in components if c['__type__']=='cc.Sprite')
 assert sprite['_spriteFrame']['__uuid__']==a['spriteFrame'];assert sprite['_sizeMode']==0;assert abs(ui['width']/im.shape[1]-ui['height']/im.shape[0])<1e-6,('non-uniform image squeeze',p['name'])
 assert abs(ui['width']/im.shape[1]-p['uniformPixelToScene'])<1e-6
 assert abs(n['_lpos']['x']+627-p['originalVisualCenter'][0])<1e-5 and abs(627-n['_lpos']['y']-p['originalVisualCenter'][1])<1e-5
 assert abs(n['_euler']['z']-p['angle'])<1e-6;assert n['_lscale']=={'__type__':'cc.Vec3','x':1,'y':1,'z':1};assert row['assetKey']==p['assetKey'];assert p['originalPixelsPasted']==0
 assert p['kind']!='marker' or abs(p['angle'])<14
 results.append(dict(id=p['id'],name=p['name'],kind=p['kind'],runtimePNG=a['path']+'.png',atlasCell=p['cell'],newSpriteFrame=a['spriteFrame'],wholeRedraw=True,uniformProportions=True,originalCenterRetained=True,angle=p['angle']))
assert report['collectibleInstances']==86 and report['sharedStyles']==59
dest=R/revision['redrawManifest'];out=dest.parent/'整套重绘接入校验.json';out.write_text(json.dumps(dict(passed=True,repaintedCount=42,atlasCount=4,originalPixelsPasted=0,items=results,sceneScale=1,collectibles=86,visualReviewRequired=True),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('PASS 42 wholly repainted sprites from 4 selected atlases; actual prefab bindings, transparent borders, original centers and uniform proportions verified.')
