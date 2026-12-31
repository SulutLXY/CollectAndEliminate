"""Validate current PSD pixels, native prefab geometry and sixth-level integration."""
from pathlib import Path
import collections,hashlib,json,math,sys
import numpy as np
from PIL import Image
R=Path(__file__).resolve().parents[1];sys.path.append(str(R/'.tmp/ui_psd_libs'))
from psd_tools import PSDImage
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
report=read(R/'docs/generated/maternity-import.json')
if report.get('sourceMode')=='complete-maternity-atlases-v2':
    import runpy
    runpy.run_path(str(R/'tools/check-maternity-complete-v2.py'),run_name='__main__')
    raise SystemExit(0)
source=R/report['sourcePSD'];assert sha(source)==report['sourceSHA256'];assert sha(Path(report['upstreamSourcePSD']))==report['upstreamSourceSHA256']==report['sourceSHA256'];psd=PSDImage.open(source);assert list(psd.size)==report['designSize']==[2000,2000];W,H=psd.size
B=R/'assets/bundles/LevelPart/level-maternity';prefab=read(R/report['scenePrefab']);root=prefab[prefab[0]['data']['__id__']];cfg=read(R/'configs/levels/chapters/chapter-06.json');assert cfg==read(B/'configs/chapter-06.json');assert read(B/'configs/scene-items.json')['items']==cfg['items']
component=lambda n,t:next(prefab[c['__id__']] for c in n['_components'] if prefab[c['__id__']]['__type__']==t)
assert [component(root,'cc.UITransform')['_contentSize'][k] for k in ('width','height')]==[W,H] and [root['_lscale'][k] for k in ('x','y','z')]==[1,1,1]
layers={l.name:l for l in psd.descendants() if not l.is_group()};foreground=next(g for g in psd if g.name==report['sourceForegroundGroup']);live=[]
def source_walk(l,active=True):
    active=active and l.visible
    if l.is_group():
        for c in l:source_walk(c,active)
    elif active:live.append(l.name)
source_walk(foreground);assert live==[r['sourceLayer'] for r in report['layers']]
assets={a['assetKey']:a for a in report['assets']};assert len(assets)==len(live)+1
assert {p.resolve() for p in (B/'textures').rglob('*.png')}=={(R/a['file']).resolve() for a in assets.values()}
images={}
for key,a in assets.items():
    im=Image.open(R/a['file']).convert('RGBA');l=layers[a['nativePsdLayer']];raw=l.topil().convert('RGBA');raw.putalpha(l.composite(viewport=l.bbox,force=True).getchannel('A'));raw=raw.crop(raw.getchannel('A').getbbox());assert np.array_equal(np.array(im),np.array(raw)),key
    assert im.size==tuple(a['textureSize']) and hashlib.sha256(im.tobytes()).hexdigest()==a['pixelSHA256'];assert np.array_equal(np.array(im),np.array(Image.open(R/a['exportPNG']).convert('RGBA')))
    m=read(Path(str(R/a['file'])+'.meta'));sf=m['subMetas']['f9941'];d=sf['userData'];assert sf['uuid']==a['spriteFrame'] and not d['packable'];assert [d[k] for k in ('width','height','rawWidth','rawHeight')]==[im.width,im.height]*2;assert d['trimX']==d['trimY']==d['offsetX']==d['offsetY']==0;images[key]=im
seen=set();bindings={};order=[]
def walk(i):
    assert i not in seen;seen.add(i);n=prefab[i]
    for ref in n['_components']:
        b=prefab[ref['__id__']]
        if b.get('role')=='item':assert b['id'] not in bindings;bindings[b['id']]=b;order.append(b['id'])
    for child in n['_children']:walk(child['__id__'])
walk(prefab[0]['data']['__id__']);definitions={i['id']:i for i in cfg['items']};assert set(bindings)==set(definitions)=={r['id'] for r in report['layers']};assert order==[r['id'] for r in report['layers']]
canvas=images[report['backgroundAssetKey']].copy()
for r in report['layers']:
    b=bindings[r['id']];n=prefab[b['node']['__id__']];x,y,w,h=r['box'];key=r['assetKey'];assert definitions[r['id']]['assetKey']==b['assetKey']==key;assert definitions[r['id']]['shape']==r['shape'];assert component(n,'cc.Sprite')['_spriteFrame']['__uuid__']==assets[key]['spriteFrame'];assert [component(n,'cc.UITransform')['_contentSize'][k] for k in ('width','height')]==[w,h]
    assert math.isclose(n['_lpos']['x'],x+w/2-W/2,abs_tol=1e-9) and math.isclose(n['_lpos']['y'],H/2-y-h/2,abs_tol=1e-9);assert [n['_lscale'][k] for k in ('x','y','z')]==[1,1,1];assert n['_euler']['z']==0;canvas.alpha_composite(images[key],(x,y))
preview=R/'outputs/Level006_产科失物招领_PSD导入/原PSD合成预览.png';assert sha(preview)==report['sourcePreviewSHA256'];expected=np.array(Image.open(preview).convert('RGB'));error=float(np.abs(np.array(canvas.convert('RGB')).astype(int)-expected.astype(int)).mean());assert error<.7;canvas.convert('RGB').save(R/report['outputDirectory']/'项目实际引用PNG拼回.png')
deleted={r['id'] for r in report['deletedFromOriginalPSD']};assert not deleted&set(bindings);assert [r['name'] for r in report['hiddenLayersExcluded']]==['图二原始堆叠参考（隐藏）'];assert not {f'level006-{i:03d}' for i in report['missingOriginalNumbers']}&set(bindings)
stock=collections.Counter(i['kind'] for i in cfg['items']);demand=collections.Counter()
for j,o in enumerate(cfg['orders']):assert 3<=o['required']<=7 and o['kind'] not in [p['kind'] for p in cfg['orders'][max(0,j-2):j]];demand[o['kind']]+=o['required']
assert stock==demand==report['stock'];assert sum(stock.values())==report['collectibleInstances'];reg=read(R/'configs/levels/registry.json');entry=next(e for e in reg['levels'] if e['id']=='chapter-06');assert entry['scene']==dict(bundle='level-maternity',path='prefabs/chapters/Level006');assert entry['config']==dict(bundle='level-maternity',path='configs/chapter-06') and entry['slotId']==entry['progressId']==6 and entry['scenePresentation']=='native-pan';assert reg==read(R/'assets/bundles/LevelPart/level-config/configs/levels.json')
folder=R/'configs/campaigns/human-unclaimed-v2/levels/level-006';level=read(folder/'level.json');assert level['completion']['collectibleCount']==len(bindings) and level['orderWaves'][0]['orders']==cfg['orders'];assert len(read(folder/'props.json')['instances'])==len(bindings);assert read(folder/'scene.json')['designSize']==[W,H]
assert set(read(folder/'scene.json')['requiredRoots'])=={prefab[c['__id__']]['_name'] for c in root['_children']};ledger=read(R/'configs/campaigns/human-unclaimed-v2/assets.json');entries={e.get('path'):e for e in ledger['entries']}
for a in assets.values():assert entries[a['file']]['status']=='imported' and entries[a['file']]['spriteFrame']==a['spriteFrame']
for platform in ('web-mobile','bytedance-mini-game'):assert any(b['name']=='level-maternity' for b in read(R/f'configs/build/{platform}.json')['bundleConfigs'])
# Registering level six may update the shared catalog, preserving levels one to five.
snapshot=R/report['backupDirectory'];locks=read(snapshot/'existing-level-assets-SHA256.json')
for file,digest in locks.items():assert (R/file).exists() and sha(R/file)==digest,('Other level asset changed',file)
oldreg=read(snapshot/'configs/levels/registry.json');assert [e for e in reg['levels'] if e['id']!='chapter-06']==[e for e in oldreg['levels'] if e['id']!='chapter-06']
result=dict(passed=True,sourceMode=report['sourceMode'],sourceSHA256=report['sourceSHA256'],scenePresentation=entry['scenePresentation'],missingOriginalNumbers=report['missingOriginalNumbers'],hiddenReferenceLayersExcluded=len(report['hiddenLayersExcluded']),sceneSize=[W,H],collectibles=len(bindings),runtimePNGs=len(assets),PNGPixelParity=len(assets),authoredCoordinatesVerified=len(bindings),deletedPSDObjectsExcluded=len(deleted),scenePixelMeanError=error,orders=len(cfg['orders']),stock=dict(stock),nativeScale=1,sourcePSDUnmodified=True,otherLevelFilesBytePreserved=len(locks),partialLayers=report['partialLayers'],hiddenPartsRedrawn=False)
(R/'docs/generated/maternity-asset-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps(result,ensure_ascii=True),flush=True)
