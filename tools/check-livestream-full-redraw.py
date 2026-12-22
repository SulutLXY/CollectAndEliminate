"""Verify actual complete-art runtime references, PSD masters and preserved layout."""
from pathlib import Path
import json,sys,hashlib,math
import numpy as np
from PIL import Image
R=Path(__file__).resolve().parents[1];sys.path.append(str(R/'.tmp/ui_psd_libs'))
from psd_tools import PSDImage
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
B=R/'assets/bundles/LevelPart/level-livestream';O=R/'outputs/Level003_完整道具重绘';r=read(R/'docs/generated/livestream-import.json');m=read(O/'完整重绘切图清单.json');before=read(O/'重绘前快照/level-livestream/prefabs/chapters/Level003.prefab');pf=read(B/'prefabs/chapters/Level003.prefab');old=read(O/'重绘前快照/livestream-import.json');changes=read(O/'实际替换与引用清单.json')
assert len(m['items'])==119 and not m['issues'] and changes['replaced']==119
source=R/r['sourcePSD'];assert sha(source)==r['sourceSHA256'];assert sha(R/old['sourcePSD'])==old['sourceSHA256'],'User source PSD changed'
p=PSDImage.open(source);assert p.size==(1800,1800);expected=np.array(p.composite(ignore_preview=True).convert('RGB'));masters=next(g for g in p if g.name.startswith('80_'));masters.visible=True;ls={l.name:l for l in masters};images={}
assert len(r['assets'])==120==len(list(B.rglob('*.png')))
for a in r['assets']:
 im=Image.open(B/(a['path']+'.png')).convert('RGBA');l=ls[a['assetKey']];raw=l.topil().convert('RGBA');raw.putalpha(l.composite(viewport=l.bbox,force=True).getchannel('A'));assert np.array_equal(np.array(raw),np.array(im)),a['assetKey'];images[a['assetKey']]=im
 if a['assetKey'].startswith('props/'):
  assert max(im.size)<=512 and min(im.getchannel('A').getextrema())==0
bg='textures/backgrounds/直播客厅_背景.png';assert sha(B/bg)==sha(O/'重绘前快照/level-livestream'/bg)
root=pf[pf[0]['data']['__id__']];ui=next(pf[c['__id__']] for c in root['_components'] if pf[c['__id__']]['__type__']=='cc.UITransform');assert [ui['_contentSize'][k] for k in ['width','height']]==[1800,1800]
for i,n in enumerate(pf):
 if n.get('__type__')=='cc.Node':assert n['_lpos']==before[i]['_lpos'] and n['_children']==before[i]['_children'] and n['_lscale']==before[i]['_lscale'],n['_name']
bindings={o['id']:o for o in pf if o.get('role')=='item'};assert len(bindings)==119;cfg=read(R/'configs/levels/chapters/chapter-03.json');assert cfg==read(B/'configs/chapter-03.json');items={i['id']:i for i in cfg['items']};arts={a['id']:a for a in m['items']};assets={a['assetKey']:a for a in r['assets']};canvas=images['backgrounds/直播客厅_背景'].copy()
for row in r['layers']:
 key=row['assetKey'];b=bindings[row['id']];n=pf[b['node']['__id__']];cs=[pf[c['__id__']] for c in n['_components']];ui=next(c for c in cs if c['__type__']=='cc.UITransform');sprite=next(c for c in cs if c['__type__']=='cc.Sprite');assert b['assetKey']==items[row['id']]['assetKey']==key and sprite['_spriteFrame']['__uuid__']==assets[key]['spriteFrame'];im=images[key];w,h=ui['_contentSize']['width'],ui['_contentSize']['height'];assert math.isclose(w/im.width,h/im.height,rel_tol=1e-9),'Art stretched';x,y,rw,rh=row['box'];assert math.isclose(x+w/2-900,n['_lpos']['x'],abs_tol=1e-8) and math.isclose(900-y-h/2,n['_lpos']['y'],abs_tol=1e-8)
 art=arts[row['id']];assert sha(R/art['atlas'])==art['atlasSHA256'] and np.array_equal(np.array(Image.open(R/art['png']).convert('RGBA')),np.array(im));assert not row['partial'] and row['artStatus']=='complete-redraw';raster=im.resize((max(1,round(w)),max(1,round(h))),Image.Resampling.LANCZOS)
 if row['rotationDegrees']:raster=raster.rotate(row['rotationDegrees'],Image.Resampling.BICUBIC,expand=True)
 canvas.alpha_composite(raster,(round(x+(w-raster.width)/2),round(y+(h-raster.height)/2)))
assert all(c['oldFrame'] not in json.dumps(pf) and not (B/c['oldPNG']).exists() for c in changes['changes'])
canvas.convert('RGB').save(O/'项目PNG实际引用拼回.png');diff=np.abs(np.array(canvas.convert('RGB')).astype(int)-expected.astype(int));assert diff.mean()<.5,('PSD scene parity',diff.mean())
result=dict(passed=True,sourceMode=r['sourceMode'],sceneSize=[1800,1800],PNGPixelParity=120,redrawnActiveReferences=119,oldReferencesRemaining=0,sceneCentersPreserved=119,siblingOrderPreserved=True,backgroundByteParity=True,originalSourcePSDUnmodified=True,uniformArtScaleVerified=119,maximumSpriteSize=512,partialLayersRemaining=0,scenePixelMeanError=float(diff.mean()),scenePixelMaxError=int(diff.max()),visualReview='15 before/after boards reviewed; pixel checks verify import, not semantic completeness')
(R/'docs/generated/livestream-asset-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps(result))
