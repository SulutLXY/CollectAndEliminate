"""Move current props to the approved 11 categories, preserving image UUIDs and placement."""
from pathlib import Path
import copy,hashlib,json,shutil,subprocess,uuid
R=Path(__file__).resolve().parents[1];B=R/'assets/bundles/LevelPart/level-restaurant'
PF=B/'prefabs/chapters/Level002.prefab';NS=uuid.UUID('30fed8bb-4754-497d-866b-c8a5a3782467')
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def write(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p):return p.relative_to(R).as_posix()
manifest=read(R/'configs/levels/restaurant-classification.json');cfg=read(R/'configs/levels/chapters/chapter-02.json');prefab=read(PF);original=PF.read_bytes()
lookup={ident:c['kind'] for c in manifest['categories'] for ident in c['items']};assert len(lookup)==sum(len(c['items']) for c in manifest['categories'])
decor={d['id']:d for d in manifest['furniture']}
bindings={o['id']:o for o in prefab if o.get('role') in ('item','furniture')}
assert set(bindings)==set(lookup)|set(decor), 'Review the classification manifest after adding/removing scene objects.'
by_frame={}
for p in (B/'textures').rglob('*.png.meta'):
    m=read(p)
    if 'f9941' in m.get('subMetas',{}):by_frame[m['subMetas']['f9941']['uuid']]=Path(str(p)[:-5])
known={i['id']:i for i in cfg['items']};moves={};newkeys={}
for ident,b in bindings.items():
    n=prefab[b['node']['__id__']];sprite=next(prefab[c['__id__']] for c in n['_components'] if prefab[c['__id__']]['__type__']=='cc.Sprite');source=by_frame[sprite['_spriteFrame']['__uuid__']]
    if ident in decor:key=decor[ident]['assetKey'];b['role']='furniture'
    else:
        old=source.relative_to(B/'textures');key='/'.join(['props',lookup[ident],*old.parts[2:]])[:-4]
    target=B/'textures'/f'{key}.png';assert source.resolve().is_relative_to((B/'textures').resolve()) and target.resolve().is_relative_to((B/'textures').resolve())
    if source in moves:assert moves[source]==target
    moves[source]=target;b['assetKey']=key;newkeys[ident]=key
items=[dict(i,kind=lookup[i['id']],assetKey=newkeys[i['id']]) for i in cfg['items'] if i['id'] in lookup];assert set(i['id'] for i in items)==set(lookup)
policy=read(R/'configs/levels/restaurant-collection.json');policy['categories']=[{k:c[k] for k in ('kind','name')} for c in manifest['categories']];policy['orderBatchSizeOverrides']=manifest['orderBatchSizeOverrides']
orders=[]
for category in manifest['categories']:
    kind=category['kind'];count=len(category['items']);maximum=policy['orderBatchSizeOverrides'].get(kind,policy['orderBatchSize'])['max'];batches=(count+maximum-1)//maximum
    orders.extend(dict(id=f'restaurant-{kind}-{i+1}',kind=kind,required=count//batches+(i<count%batches)) for i in range(batches))
priority=['waste_paper','dish','cookware','cloth','glove','carton','meal_box','cleaning','bag','condiment','electronics']
# Prefer the already verified schedule if quantities/categories match it; otherwise solve afresh.
previous=cfg['orders']
if {o['id']:(o['kind'],o['required']) for o in previous}=={o['id']:(o['kind'],o['required']) for o in orders}:orders=previous
result=subprocess.run(['node',str(R/'tools/lib/collection-prefab-layout.cjs')],input=json.dumps(dict(prefab=prefab,items=items,orders=orders,priority=priority)),text=True,encoding='utf-8',capture_output=True,check=True)
solution=json.loads(result.stdout);cfg.update(items=items,orders=solution['orders'])
policy.update(orderPriority=priority,orderQuantities={c['kind']:[o['required'] for o in cfg['orders'] if o['kind']==c['kind']] for c in manifest['categories']},classificationManifest='configs/levels/restaurant-classification.json')
assert PF.read_bytes()==original,'Prefab changed during scan; save and retry.'
snapshot=R/'.tmp/restaurant-eleven-categories'/hashlib.sha256(original).hexdigest()[:12]
for p in (PF,R/'configs/levels/chapters/chapter-02.json',R/'configs/levels/restaurant-collection.json'):
    target=snapshot/p.relative_to(R);target.parent.mkdir(parents=True,exist_ok=True)
    if not target.exists():shutil.copy2(p,target)
changed=[]
for source,target in moves.items():
    if source==target:continue
    assert not target.exists() and not Path(str(target)+'.meta').exists(), target
    changed.append(dict(old=rel(source),file=rel(target),sha256=digest(source),uuid=read(Path(str(source)+'.meta'))['uuid']))
    target.parent.mkdir(parents=True,exist_ok=True)
    for d in (target.parent,target.parent.parent):
        meta=Path(str(d)+'.meta')
        if not meta.exists():write(meta,dict(ver='1.2.0',importer='directory',imported=True,uuid=str(uuid.uuid5(NS,rel(d))),files=[],subMetas={},userData={}))
    source.rename(target);Path(str(source)+'.meta').rename(Path(str(target)+'.meta'))
write(PF,prefab);write(R/'configs/levels/chapters/chapter-02.json',cfg);write(R/'configs/levels/restaurant-collection.json',policy)
subprocess.run(['python',str(R/'tools/sync-restaurant-prefab.py')],check=True)
write(R/'docs/generated/restaurant-category-migration.json',dict(categories=policy['categories'],collectibles=len(items),furniture=list(decor.values()),moved=changed,imageUUIDsPreserved=True,layoutPreserved=True,peakTray=solution['peakTray']))
print(f'PASS {len(items)} collectibles in 11 categories; clipboard retained as furniture; {len(changed)} image/meta pairs moved with UUIDs intact.')
