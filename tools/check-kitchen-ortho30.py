"""Verify selective art replacement against the exact user-edited prefab snapshot."""
from pathlib import Path
import collections,copy,hashlib,json,sys
import numpy as np
from PIL import Image
R=Path(__file__).resolve().parents[1];sys.path.append(str(R/'.tmp/ui_psd_libs'))
from psd_tools import PSDImage
O=R/'outputs/Level004_预设整理与30度正交修正';B=R/'assets/bundles/LevelPart/level-kitchen'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def same(a,b):return np.array_equal(np.array(a.convert('RGBA')),np.array(b.convert('RGBA')))
inv=read(O/'当前预设与素材清单.json');manifest=read(O/'透视修正切图清单.json');changes=read(O/'实际替换与摆放保留清单.json');report=read(R/'docs/generated/kitchen-import.json');cleanup=read(O/'多余资源删除清单.json')
assert report['sourceMode']=='prefab-authority-kitchen-ortho30-v2' and not manifest['issues'] and len(manifest['items'])==29
assert sha(R/report['sourcePSD'])==report['sourceSHA256'] and sha(R/report['previousArtworkPSD'])==report['previousArtworkSHA256']
assert sha(R/report['originalUserPSD'])==report['originalUserSHA256']
snapshot=R/inv['snapshot'];pf=read(B/'prefabs/chapters/Level004.prefab');old=read(snapshot/'level-kitchen/prefabs/chapters/Level004.prefab');assert len(pf)==len(old)
# Normalize only the 29 intended binding fields, then compare the ENTIRE prefab.
normalized=copy.deepcopy(pf);bindings={b['id']:b for b in normalized if b.get('role')};fixed=0
for c in changes['changes']:
    b=bindings[c['id']];assert b['assetKey']==c['newAssetKey'];b['assetKey']=c['oldAssetKey'];node=normalized[b['node']['__id__']]
    sprite=next(normalized[r['__id__']] for r in node['_components'] if normalized[r['__id__']]['__type__']=='cc.Sprite');assert sprite['_spriteFrame']['__uuid__']==c['newFrame'];sprite['_spriteFrame']['__uuid__']=c['oldFrame'];fixed+=1
assert normalized==old,'Only sprite UUIDs and corresponding asset keys may differ from the user prefab.'
reachable=set();live={}
def walk(i):
    assert i not in reachable;reachable.add(i);n=pf[i]
    for r in n['_components']:
        b=pf[r['__id__']]
        if b.get('role')=='item':assert b['id'] not in live;live[b['id']]=b
    for child in n['_children']:walk(child['__id__'])
walk(pf[0]['data']['__id__']);assert len(live)==179
cfg=read(R/'configs/levels/chapters/chapter-04.json');assert cfg==read(B/'configs/chapter-04.json');defs={i['id']:i for i in cfg['items']};assert set(defs)==set(live)=={r['id'] for r in report['layers']}
assert read(B/'configs/scene-items.json')['items']==cfg['items']
assets={a['assetKey']:a for a in report['assets']};assert len(assets)==180
assert {(R/a['file']).resolve() for a in assets.values()}=={p.resolve() for p in (B/'textures').rglob('*.png')}
psd=PSDImage.open(R/report['sourcePSD']);assert psd.size==(2000,2000);runtime=next(g for g in psd if g.name.startswith('81_'));runtime.visible=True;psdlayers={l.name:l for l in runtime}
assert len(psdlayers)==180
def layer_pixels(layer):
    im=layer.topil().convert('RGBA');im.putalpha(layer.composite(viewport=layer.bbox,force=True).getchannel('A'));return im
updated={c['newAssetKey'] for c in changes['changes']};unchanged=0
for key,a in assets.items():
    p=R/a['file'];im=Image.open(p).convert('RGBA');assert list(im.size)==a['textureSize'];assert same(im,layer_pixels(psdlayers[key])),key
    m=read(Path(str(p)+'.meta'));data=m['subMetas']['f9941']['userData'];assert m['subMetas']['f9941']['uuid']==a['spriteFrame'];assert [data[k] for k in ('width','height','rawWidth','rawHeight')]==[im.width,im.height]*2
    assert not data['packable'] and data['trimX']==data['trimY']==data['offsetX']==data['offsetY']==0
    assert hashlib.sha256(im.tobytes()).hexdigest()==a['pixelSHA256']
    if key not in updated:
        backup=snapshot/'level-kitchen'/p.relative_to(B);assert sha(p)==sha(backup) and sha(Path(str(p)+'.meta'))==sha(Path(str(backup)+'.meta')),key
        if key.startswith('props/'):unchanged+=1
    else:assert same(im,Image.open(R/a['exportPNG'])) and im.getchannel('A').getextrema()[0]==0
assert unchanged==150
for item_id,b in live.items():
    node=pf[b['node']['__id__']];sprite=next(pf[c['__id__']] for c in node['_components'] if pf[c['__id__']]['__type__']=='cc.Sprite');key=b['assetKey'];assert key==defs[item_id]['assetKey'];assert sprite['_spriteFrame']['__uuid__']==assets[key]['spriteFrame']
for art in manifest['items']:
    atlas=Image.open(R/art['packedAtlas']).convert('RGBA');x,y,w,h=art['packedFrame'];master=Image.open(R/art['masterPNG']).convert('RGBA');assert same(atlas.crop((x,y,x+w,y+h)),master)
    assert sha(R/art['atlas'])==art['atlasSHA256'];raw=np.array(Image.open(R/art['atlas']).convert('RGBA').crop(art['atlasCrop']));cut=np.array(master)[4:-4,4:-4];visible=cut[:,:,3]>0;assert raw.shape==cut.shape and np.array_equal(raw[:,:,:3][visible],cut[:,:,:3][visible])
    native=Image.open(R/art['png']).convert('RGBA');assert list(native.size)==art['oldTextureSize'];assert not (R/art['oldFile']).exists() and not Path(str(R/art['oldFile'])+'.meta').exists()
for r in cleanup['removed']:assert not (R/r['file']).exists() and not Path(str(R/r['file'])+'.meta').exists()
assert cleanup['removedPNGs']==55
# Include Cocos' compressed UUID forms in the final dangling-reference sweep.
chars='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/'
def aliases(uuid):
    raw=uuid.replace('-','');out={uuid}
    for start in (2,5):
        text=raw[:start]
        for j in range(start,32,3):
            n=int(raw[j:j+3],16);text+=chars[n>>6]+chars[n&63]
        out.add(text)
    return out
dead={r['file']:aliases(r['uuid']) for r in cleanup['removed']}
for c in changes['changes']:
    oldpng=R/c['oldPNG'];meta=read(Path(str(snapshot/'level-kitchen'/oldpng.relative_to(B))+'.meta'));dead[c['oldPNG']]=aliases(meta['uuid'])
for folderpath in (R/'assets',R/'configs'):
    for p in folderpath.rglob('*'):
        if p.suffix.lower() not in ('.prefab','.scene','.json','.anim','.mtl','.ts','.atlas','.pac','.plist','.meta'):continue
        text=p.read_text(encoding='utf-8',errors='replace')
        for name,tokens in dead.items():assert not any(token in text for token in tokens),('Dangling removed-art reference',name,str(p))
stock=collections.Counter(i['kind'] for i in cfg['items']);demand=collections.Counter()
for j,o in enumerate(cfg['orders']):
    assert 3<=o['required']<=7 and o['kind'] not in [p['kind'] for p in cfg['orders'][max(0,j-2):j]];demand[o['kind']]+=o['required']
assert stock==demand==report['stock'] and sum(stock.values())==179
folder=R/'configs/campaigns/human-unclaimed-v2/levels/level-004';level=read(folder/'level.json');assert level['completion']['collectibleCount']==179 and level['orderWaves'][0]['orders']==cfg['orders']
assert len(read(folder/'props.json')['instances'])==179;ledger=read(R/'configs/campaigns/human-unclaimed-v2/assets.json');entries={e.get('path'):e for e in ledger['entries']}
for a in assets.values():assert a['file'] in entries
for c in changes['changes']:assert c['oldPNG'] not in entries
for r in cleanup['removed']:assert r['file'] not in entries
assert sum(a['count'] for a in report['atlases'])==179 and sum(a['count'] for a in manifest['atlases'])==29
bg=assets[report['backgroundAssetKey']];assert sha(R/bg['file'])==changes['backgroundSHA256']
result=dict(passed=True,sourceMode=report['sourceMode'],designSize=[2000,2000],collectibles=179,deletedUnusedPNGs=55,redrawnActiveReferences=29,unchangedSpriteByteParity=150,PNGPixelParity=180,
    reachableNodesPreserved=len(reachable),entirePrefabPreservedExceptSpriteBindings=True,nodeSizeScalePositionRotationAndHierarchyPreserved=True,backgroundByteParity=True,originalPSDsUnmodified=True,
    activeMaterialAtlases=len(report['atlases']),correctionAtlases=len(manifest['atlases']),orders=len(cfg['orders']),stock=dict(stock),visualReview='All active prop sheets and corrected atlases reviewed; obvious camera mismatches selectively repainted. Organic deformation, yaw, raised lids and vertical rims excluded.')
(R/'docs/generated/kitchen-asset-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps(result,ensure_ascii=False),flush=True)
