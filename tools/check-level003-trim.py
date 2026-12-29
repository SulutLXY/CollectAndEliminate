"""Verify tight crops against saved originals and actual prefab transforms."""
from pathlib import Path
import json,sys,hashlib,math,copy
import numpy as np
from PIL import Image
R=Path(__file__).resolve().parents[1];sys.path.append(str(R/'.tmp/ui_psd_libs'))
from psd_tools import PSDImage
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
O=R/'outputs/Level003_当前素材紧边裁切';change=read(O/'裁切与位置补偿校验.json');snapshot=R/change['snapshot'];report=read(R/'docs/generated/livestream-import.json');PF=R/report['scenePrefab'];B=PF.parents[2];pf=read(PF);old=read(snapshot/'level-livestream/prefabs/chapters/Level003.prefab');cfg=read(R/'configs/levels/chapters/chapter-03.json');oldcfg=read(snapshot/'configs/levels/chapters/chapter-03.json');assert cfg['orders']==oldcfg['orders'];assert cfg==read(B/'configs/chapter-03.json');assert cfg['items']==read(B/'configs/scene-items.json')['items'];assert len(cfg['items'])==98 and len(report['assets'])==99;assert sha(R/report['sourcePSD'])==report['sourceSHA256'];assert sha(R/report['previousTrimSourcePSD'])==report['previousTrimSourceSHA256'];source=PSDImage.open(R/report['sourcePSD']);assert source.size==(2000,2000);group=next(g for g in source if g.name.startswith('81_'));group.visible=True;ls={l.name:l for l in group};changes={c['assetKey']:c for c in change['changes']};assets={a['assetKey']:a for a in report['assets']};maxerror=0
for key,a in assets.items():
 path=R/a['file'];im=Image.open(path).convert('RGBA');layer=ls[key];raw=layer.topil().convert('RGBA');raw.putalpha(layer.composite(viewport=layer.bbox,force=True).getchannel('A'));assert np.array_equal(np.array(im),np.array(raw));assert hashlib.sha256(im.tobytes()).hexdigest()==a['pixelSHA256'];prior=snapshot/'level-livestream'/path.relative_to(B)
 if key in changes:
  c=changes[key];assert np.array_equal(np.array(im),np.array(Image.open(prior).convert('RGBA').crop(c['crop'])));bb=im.getchannel('A').getbbox();assert max(bb[0],bb[1],im.width-bb[2],im.height-bb[3])<=2
 else:assert sha(path)==sha(prior)
 meta=read(Path(str(path)+'.meta'));sf=meta['subMetas']['f9941'];u=sf['userData'];assert sf['uuid']==a['spriteFrame'] and [u[k] for k in ['width','height','rawWidth','rawHeight']]==[im.width,im.height]*2
def point(n,t,px,py,size):
 w,h=[t['_contentSize'][k] for k in ['width','height']];ax,ay=[t['_anchorPoint'][k] for k in ['x','y']];x=(px/size[0]-ax)*w*n['_lscale']['x'];y=(1-py/size[1]-ay)*h*n['_lscale']['y'];a=math.radians(n['_euler']['z']);return np.array([n['_lpos']['x']+math.cos(a)*x-math.sin(a)*y,n['_lpos']['y']+math.sin(a)*x+math.cos(a)*y])
for b in [o for o in pf if o.get('role')=='item']:
 idx=b['node']['__id__'];n=pf[idx];prior=old[idx];ti=next(c['__id__'] for c in n['_components'] if pf[c['__id__']]['__type__']=='cc.UITransform');c=changes[b['assetKey']];L,T,_,_=c['crop']
 for x,y in [(0,0),(c['newSize'][0],0),(0,c['newSize'][1]),c['newSize']]:
  error=float(np.abs(point(n,pf[ti],x,y,c['newSize'])-point(prior,old[ti],x+L,y+T,c['oldSize'])).max());maxerror=max(maxerror,error);assert error<1e-8
for i,n in enumerate(pf):
 if n.get('__type__')=='cc.Node':
  a=copy.deepcopy(n);v=copy.deepcopy(old[i]);a['_lpos']=v['_lpos'];assert a==v
assert len(list(B.rglob('*.png')))==99
result=dict(passed=True,sceneSize=[2000,2000],sprites=98,runtimePNGs=99,croppedSprites=change['trimmedProps'],maximumBlankBorderPixels=2,losslessPixelsVerified=98,PSDPNGParity=99,pixelToSceneMaxError=maxerror,backgroundByteParity=True,UUIDsPreserved=True,nodeRotationScaleHierarchyPreserved=True,ordersUnmodified=True,pixelAreaSaved=change['oldPixelArea']-change['newPixelArea']);(R/'docs/generated/livestream-asset-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps(result))
