"""Verify live Level003 inventory, the two independent garments and deletion safety."""
from pathlib import Path
import collections,copy,hashlib,json,sys
import cv2,numpy as np
from PIL import Image
R=Path(__file__).resolve().parents[1];sys.path.append(str(R/'.tmp/ui_psd_libs'))
from psd_tools import PSDImage
B=R/'assets/bundles/LevelPart/level-livestream';O=R/'outputs/Level003_预设清理与衣物拆分'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def same(a,b):return np.array_equal(np.array(a.convert('RGBA')),np.array(b.convert('RGBA')))
inv=read(O/'当前预设与素材清单.json');split=read(O/'拆分衣物清单.json');change=read(O/'资源删除与衣物拆分记录.json');report=read(R/'docs/generated/livestream-import.json');snapshot=R/inv['snapshot'];before=read(snapshot/'level-livestream/prefabs/chapters/Level003.prefab');pf=read(B/'prefabs/chapters/Level003.prefab')
assert report['sourceMode']==split['version']=='prefab-authority-livingroom-clothes-v4'
assert len(pf)==len(before)+8 and change['oldCollectibles']==97 and change['newCollectibles']==98
assert sha(R/report['sourcePSD'])==report['sourceSHA256'] and sha(R/report['previousArtworkPSD'])==report['previousArtworkSHA256'] and sha(R/report['originalUserPSD'])==report['originalUserSHA256']
# Remove precisely the intended changes and compare all original serialized objects.
normal=copy.deepcopy(pf[:len(before)]);oldnode=change['oldClothingNode'];newnode=change['newClothingNode'];parent=change['parentNode'];normal[parent]['_children']=[r for r in normal[parent]['_children'] if r['__id__']!=newnode];normal[oldnode]['_name']=before[oldnode]['_name']
oldbinding=next(b for b in normal if b.get('id')=='level003-023');oldbinding['assetKey']=split['oldAssetKey'];sprite=next(normal[c['__id__']] for c in normal[oldnode]['_components'] if normal[c['__id__']]['__type__']=='cc.Sprite');sprite['_spriteFrame']['__uuid__']=split['oldFrame'];assert normal==before,'Unrelated prefab data changed.'
for k in ('_lpos','_lrot','_lscale','_euler','_active','_parent'):assert pf[newnode][k]==before[oldnode][k]
private={int(v) for v in change['appendedPrefabMapping'].values()};oldfileids={o['fileId'] for o in before if o.get('fileId')}
for i in private:
    obj=pf[i]
    if obj.get('fileId'):assert obj['fileId'] not in oldfileids
    if obj.get('node'):assert obj['node']['__id__']==newnode
seen=set();bindings={}
def walk(i):
    assert i not in seen;seen.add(i);n=pf[i]
    for c in n['_components']:
        b=pf[c['__id__']]
        if b.get('role')=='item':assert b['id'] not in bindings;bindings[b['id']]=b
    for child in n['_children']:walk(child['__id__'])
walk(pf[0]['data']['__id__']);assert len(bindings)==98 and len(seen)==inv['reachableNodes']+1
cfg=read(R/'configs/levels/chapters/chapter-03.json');assert cfg==read(B/'configs/chapter-03.json');assert cfg['items']==read(B/'configs/scene-items.json')['items'];defs={i['id']:i for i in cfg['items']};assert set(defs)==set(bindings)=={r['id'] for r in report['layers']}
assets={a['assetKey']:a for a in report['assets']};assert len(assets)==99 and set(a['file'] for a in assets.values())==set(p.relative_to(R).as_posix() for p in (B/'textures').rglob('*.png'))
psd=PSDImage.open(R/report['sourcePSD']);assert list(psd.size)==report['designSize']==inv['sceneSize']==[2000,2000];runtime=next(g for g in psd if g.name.startswith('81_'));runtime.visible=True;layers={l.name:l for l in runtime};assert len(layers)==99
hi=next(g for g in psd if g.name.startswith('80_'));hi.visible=True;masters={l.name:l for l in hi};assert len(masters)==98
def pixels(l):
    im=l.topil().convert('RGBA');im.putalpha(l.composite(viewport=l.bbox,force=True).getchannel('A'));return im
newkeys={i['assetKey'] for i in split['items']};unchanged=0
for key,a in assets.items():
    p=R/a['file'];im=Image.open(p).convert('RGBA');assert list(im.size)==a['textureSize'] and same(im,pixels(layers[key])),key;assert hashlib.sha256(im.tobytes()).hexdigest()==a['pixelSHA256']
    m=read(Path(str(p)+'.meta'));sf=m['subMetas']['f9941'];data=sf['userData'];assert sf['uuid']==a['spriteFrame'] and not data['packable'];assert [data[k] for k in ('width','height','rawWidth','rawHeight')]==[im.width,im.height]*2
    assert data['offsetX']==data['offsetY']==data['trimX']==data['trimY']==0
    if key not in newkeys:
        saved=snapshot/'level-livestream'/p.relative_to(B);assert sha(p)==sha(saved) and sha(Path(str(p)+'.meta'))==sha(Path(str(saved)+'.meta')),key
        if key.startswith('props/'):unchanged+=1
    else:assert same(im,Image.open(R/a['exportPNG'])) and im.getchannel('A').getextrema()[0]==0
    if key.startswith('props/'):assert same(Image.open(R/a['masterPNG']),pixels(masters[key]))
assert unchanged==96
for item_id,b in bindings.items():
    node=pf[b['node']['__id__']];sp=next(pf[c['__id__']] for c in node['_components'] if pf[c['__id__']]['__type__']=='cc.Sprite');assert b['assetKey']==defs[item_id]['assetKey'];assert sp['_spriteFrame']['__uuid__']==assets[b['assetKey']]['spriteFrame']
for art in split['items']:
    atlas=Image.open(R/split['atlas']).convert('RGBA');x,y,w,h=art['atlasFrame'];master=Image.open(R/art['masterPNG']).convert('RGBA');assert same(atlas.crop((x,y,x+w,y+h)),master);assert sha(R/art['source'])==art['sourceSHA256']
    raw=np.array(Image.open(R/art['source']).convert('RGBA').crop(art['sourceCrop']));cut=np.array(master)[4:-4,4:-4];visible=cut[:,:,3]>0;assert raw.shape==cut.shape and np.array_equal(raw[:,:,:3][visible],cut[:,:,:3][visible]);n,_,stats,_=cv2.connectedComponentsWithStats(np.uint8(np.array(master.getchannel('A'))>90),8);assert sum(stats[1:,cv2.CC_STAT_AREA]>100)==1
    assert defs[art['id']]['kind']=='textile';assert list(Image.open(R/art['png']).size)==[244,238]
assert split['oldAssetKey'] not in assets and change['removedUnusedPNGs']==20 and change['removedSupersededPNGs']==1
chars='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/'
def aliases(uuid):
    raw=uuid.replace('-','');out={uuid}
    for start in (2,5):
        text=raw[:start]
        for j in range(start,32,3):
            n=int(raw[j:j+3],16);text+=chars[n>>6]+chars[n&63]
        out.add(text)
    return out
dead={}
for a in change['removed']:
    assert not (R/a['file']).exists() and not Path(str(R/a['file'])+'.meta').exists();dead[a['file']]=aliases(a['uuid'])|{a['assetKey']}
for folder in (R/'assets',R/'configs'):
    for p in folder.rglob('*'):
        if p.suffix.lower() not in ('.prefab','.scene','.json','.anim','.mtl','.ts','.atlas','.pac','.plist','.meta'):continue
        text=p.read_text(encoding='utf-8',errors='replace')
        for name,tokens in dead.items():assert not any(t in text for t in tokens),('Dangling reference',name,str(p))
stock=collections.Counter(i['kind'] for i in cfg['items']);demand=collections.Counter()
for j,o in enumerate(cfg['orders']):assert 3<=o['required']<=7 and o['kind'] not in [x['kind'] for x in cfg['orders'][max(0,j-2):j]];demand[o['kind']]+=o['required']
assert stock==demand==report['stock'] and sum(stock.values())==98 and len(cfg['orders'])==17
folder=R/'configs/campaigns/human-unclaimed-v2/levels/level-003';level=read(folder/'level.json');assert level['completion']['collectibleCount']==98 and level['orderWaves'][0]['orders']==cfg['orders'];assert len(read(folder/'props.json')['instances'])==98
ledger=read(R/'configs/campaigns/human-unclaimed-v2/assets.json');entries={e.get('path'):e for e in ledger['entries']}
for a in assets.values():assert a['file'] in entries
for a in change['removed']:assert a['file'] not in entries
assert sha(R/assets[report['backgroundAssetKey']]['file'])==change['backgroundSHA256']
result=dict(passed=True,sourceMode=split['version'],designSize=[2000,2000],collectibles=98,runtimePNGs=99,deletedUnusedPNGs=20,deletedSupersededStackPNGs=1,deletedMetaFiles=21,independentGarments=[i['id'] for i in split['items']],unchangedSpriteByteParity=96,backgroundByteParity=True,
    originalPrefabPreservedExceptClothesSplit=True,allOriginalNodeTransformsAndUISizesPreserved=True,originalSiblingOrderPreserved=True,newIndependentNodeCount=1,PNGPixelParity=99,highResolutionMasters=98,compressedUUIDReferencesVerified=True,orders=17,stock=dict(stock),originalPSDsUnmodified=True)
(R/'docs/generated/livestream-asset-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps(result,ensure_ascii=True),flush=True)
