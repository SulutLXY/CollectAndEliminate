"""Refresh inventory counts from saved prefabs without changing scenes or orders."""
from pathlib import Path
import copy,hashlib,json
R=Path(__file__).resolve().parents[1]
def read(p):return json.loads(p.read_text('utf8'))
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf8')
file=R/'configs/assets/prop-catalog.json';c=read(file);c.setdefault('inventoryBeforeUsageRefresh',copy.deepcopy(c['levels']));assets=[a for a in c['assets'] if not a['retired']];frames={a['spriteFrame']:a for a in assets};records=[]
for a in assets:a['placedCount']=0;a['instanceIDs']=[];a['present']=(R/a['file']).exists();a['missing']=not a['present']
for l in c['levels']:
    if l['retired']:continue
    pf=R/l['prefab'];p=read(pf);cfg=read(R/f'configs/levels/chapters/chapter-{l["level"]:02d}.json');defs={x['id']:x for x in cfg['items']};ids=set()
    for b in p:
        if b.get('role')!='item':continue
        n=p[b['node']['__id__']];sp=next(p[v['__id__']] for v in n['_components'] if p[v['__id__']]['__type__']=='cc.Sprite');a=frames[sp['_spriteFrame']['__uuid__']];a['placedCount']+=1;a['instanceIDs'].append(b['id']);ids.add(b['id']);records.append(dict(level=l['level'],bundle=l['bundle'],node=n['_name'],nodeFileId=p[n['_prefab']['__id__']]['fileId'],id=b['id'],assetID=a['id'],spriteFrame=a['spriteFrame'],type=a['type'],gameplayKind=defs.get(b['id'],{}).get('kind'),assetKey=b['assetKey'],role='item'))
    l.update(instances=len(ids),configItems=len(cfg['items']),missingItems=[dict(id=i['id'],name=i['name'],kind=i['kind']) for i in cfg['items'] if i['id'] not in ids],lastReviewedPrefabSHA256=hashlib.sha256(pf.read_bytes()).hexdigest())
for a in assets:a['unused']=a['placedCount']==0
c['instanceRecords']=[i for i in c['instanceRecords'] if i['level']==5]+records;c['missingAssets']=[dict(id=a['id'],name=a['name'],file=a['file'],placedCount=a['placedCount'],instanceIDs=a['instanceIDs']) for a in assets if a['missing']];write(file,c)
print(json.dumps(dict(currentSceneNodes=len(records),presentImages=sum(a['present'] for a in assets),missingImages=len(c['missingAssets']),missingSceneNodes=sum(a['placedCount'] for a in assets if a['missing']),sceneConfigGaps={l['level']:len(l['missingItems']) for l in c['levels'] if not l['retired']}),ensure_ascii=False))
