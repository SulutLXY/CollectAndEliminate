"""Visually reviewed bag/textile subtypes; do not change gameplay kinds or layouts."""
from pathlib import Path
import argparse,collections,copy,hashlib,json,os,shutil,uuid
R=Path(__file__).resolve().parents[1];CAT=R/'configs/assets/prop-catalog.json';TMP=R/'.tmp/prop-subtypes';TMP.mkdir(parents=True,exist_ok=True)
def read(p):return json.loads(p.read_text('utf8'))
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf8')
def rel(p):return p.relative_to(R).as_posix()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def backup(p):
    dest=TMP/'before'/p.relative_to(R);dest.parent.mkdir(parents=True,exist_ok=True)
    if not dest.exists():shutil.copy2(p,dest)
types={'paper_bag':'纸袋','cloth_bag':'布袋/帆布袋','drawstring_bag':'束口袋','wallet':'钱包','pouch':'拉链收纳包','handbag':'手提包','shoulder_bag':'单肩包/斜挎包','backpack':'双肩背包','travel_bag':'旅行包','carry_case':'手提箱','bag_accessory':'包带配件','blanket':'毯子','quilt':'棉被','pillow':'枕头','towel':'毛巾/方巾','dishcloth':'抹布'}
# IDs, rather than misleading old names, are the classification authority.
groups={
'paper_bag':'ba58b1fd b507728c c0317886 4bc1d9e0 7813e53c f92b991d 6310f960 0194e2e2 02958b88 dc139390 dc9d0b04',
'cloth_bag':'4e089b67 cf8c8574 024fdba4 2dfb5e8d 79952f9e add1df0c f42a25af dfc436ce',
'drawstring_bag':'4b825831 9d468cbf 90a7d76d',
'wallet':'74e17913 e2e63426',
'pouch':'a9a252f1 0a9a94e2 c14814bf 3d6c563f 8eb28c42 32f785dc ed881ec5',
'handbag':'2b375319 a77bf8c3 10ddc8c9 de4ba033 3619002c 4659617b 709a7f19',
'shoulder_bag':'3caf5f51 46e8567a c73e3c14','backpack':'19f683a4','travel_bag':'9158295b 3ea12b9e','carry_case':'f16b75b7','bag_accessory':'a610759b',
'scarf':'a531c238 550aebc7 5c3e8fd4 198ceb0e 2f934f52',
'pillow':'566ebdb5 1344cda6 6955f305','quilt':'1f5e5e26 a8b54a61 734e25e8',
'blanket':'1e7d6787 f36e7b5a dc7a70cf 75ddfff0 3449c297 5a12a9f9 233b02df 52516021 b80083a9 99a09945 3bdaf3d0 3ea6ac7e a076e187 e389c241 84309ddb aef3c206 3a956b43 6cc24271 3200f9de 69ed8779 7fdf336a 4c92c121 2d21936f 476920a2 4814b0bb 124cc64a b5525764',
'towel':'207ef323 6c62820e 8b5cde8e a78f4cb7 542384b3 bcde18b0 d6ab2244 fd42e299 1126253b b0952dd4 dd3d2eb7 330be430 c01e8146 02f91bbe 6735de5d 13582a1a 39dbb32c 7b79813b 83d455dd 049704f1 aeabd1c8',
'dishcloth':'ea6b3a2d 140f2441 80c475a3 5e69ea19 6633f04c 645e83d4 f0fb9f7e',
'storage':'bfc3ad6b','clothes':'679cab46'}
renames={'a531c238':'右后箱上红色流苏围巾','550aebc7':'沙发右扶手粉格围巾','5c3e8fd4':'沙发左座粉格围巾','198ceb0e':'粉色流苏围巾_床沿','2f934f52':'粉色针织围巾_右桌下','bfc3ad6b':'白色带盖收纳盒_中上','679cab46':'小熊婴儿背心_中间','ed881ec5':'蓝色云朵拉链收纳包_右桌','709a7f19':'黄色手提包_中右','74e17913':'沙发侧深蓝花纹零钱包','e2e63426':'前景深蓝花纹长钱包','734e25e8':'米色格纹棉被_前中'}
arg=argparse.ArgumentParser();arg.add_argument('--apply',action='store_true');args=arg.parse_args();c=read(CAT)
if c.get('subtypeRevision')=='bag-textile-v1':raise SystemExit('Already applied; inspect docs/generated/prop-subtype-refinement.json.')
active=[a for a in c['assets'] if not a['retired']];by_prefix={a['id'][:8]:a for a in active};assert len(by_prefix)==len(active)
assignment={};rename_by_id={}
for kind,prefixes in groups.items():
    for prefix in prefixes.split():
        a=by_prefix[prefix];assert a['id'] not in assignment;assignment[a['id']]=kind
for prefix,name in renames.items():rename_by_id[by_prefix[prefix]['id']]=name
assert all(a['id'] in assignment for a in active if a['type'] in ('bag','bedding')),'Unreviewed bag/bedding'
by_pixel=collections.defaultdict(list)
for a in active:by_pixel[a['pixelSHA256']].append(a)
for rows in by_pixel.values():
    choices={assignment[a['id']] for a in rows if a['id'] in assignment};assert len(choices)<=1,'Same pixels got different types'
    if choices:
        kind=next(iter(choices))
        for a in rows:assignment[a['id']]=kind
present={a['id']:(R/a['file']).exists() for a in active};missing=[dict(id=a['id'],name=a['name'],file=a['file'],placedCount=a['placedCount'],instanceIDs=a['instanceIDs']) for a in active if not present[a['id']]]
planned=[dict(id=a['id'],name=a['name'],oldType=a['type'],type=assignment[a['id']],present=present[a['id']]) for a in active if a['id'] in assignment and a['type']!=assignment[a['id']]]
if not args.apply:
    write(TMP/'plan.json',dict(types=types,changes=planned,missingBefore=missing));print(json.dumps(dict(changes=len(planned),presentImagesMoved=sum(x['present'] for x in planned),types=collections.Counter(x['type'] for x in planned),missingBefore=missing),ensure_ascii=False));raise SystemExit(0)
assert not ({rel(p) for p in (R/'assets/Props').rglob('*.png')}-{a['file'] for a in active}),'Uncatalogued library images need review'
backup(CAT);c['types'].update(types);c['types']['cloth']='布料';c['types']['scarf']='围巾/围脖'
by_id={a['id']:a for a in active};by_frame={a['spriteFrame']:a for a in active};maps={};changes=[];overrides_file=R/'configs/assets/prop-type-overrides.json';backup(overrides_file);overrides=read(overrides_file)
for item in planned:
    a=by_id[item['id']];old=R/a['file'];kind=item['type'];new=R/'assets/Props'/kind/(kind+'_'+a['id'].replace('-','')[:12]+'.png');assert not new.exists();old_file=a['file'];old_key=a['assetKey'];new_key='props/'+kind+'/'+new.stem
    if present[a['id']]:
        assert sha(old)==a['fileSHA256'],'Image changed since visual review: '+a['name'];new.parent.mkdir(parents=True,exist_ok=True);m=Path(str(new.parent)+'.meta')
        if not m.exists():write(m,dict(ver='1.2.0',importer='directory',imported=True,uuid=str(uuid.uuid5(uuid.NAMESPACE_URL,'shared-prop-subtype/'+rel(new.parent))),files=[],subMetas={},userData={}))
        old.rename(new);Path(str(old)+'.meta').rename(Path(str(new)+'.meta'));meta=read(Path(str(new)+'.meta'))
        for sub in meta.get('subMetas',{}).values():
            if 'displayName' in sub:sub['displayName']=new.stem
        write(Path(str(new)+'.meta'),meta)
    for suffix in ['', '.meta']:maps[old_file+suffix]=rel(new)+suffix
    maps[old_key]=new_key
    for suffix in ['', '.png']:
        maps['../../../Props/'+old.parent.name+'/'+old.stem+suffix]='../../../Props/'+kind+'/'+new.stem+suffix
    a['aliases']=list(dict.fromkeys([*a['aliases'],old_file]));a.update(type=kind,typeName=c['types'][kind],file=rel(new),assetKey=new_key)
    changes.append(dict(item,oldFile=old_file,file=a['file'],oldAssetKey=old_key,assetKey=new_key))
for a in active:
    a['present']=present[a['id']];a['missing']=not a['present'];a['typeName']=c['types'][a['type']]
    if a['id'] in rename_by_id:a.setdefault('sourceName',a['name']);a['name']=rename_by_id[a['id']]
    if a['id'] in assignment:overrides['assets'][a['id']]=dict(name=a['name'],type=a['type'],authority='user-confirmed-wallet' if a['type']=='wallet' else 'visual-object-review')
def rewrite(v):
    if isinstance(v,str):return maps.get(v,v)
    if isinstance(v,list):return [rewrite(x) for x in v]
    if isinstance(v,dict):return {rewrite(k):rewrite(x) for k,x in v.items()}
    return v
history={'prop-reorganization.json','shared-prop-library-migration.json','prop-subtype-refinement.json'}
for base in ['configs','docs/generated','assets/bundles/LevelPart']:
    for p in (R/base).rglob('*'):
        if p in [CAT,overrides_file] or p.name in history or p.suffix not in ('.json','.prefab'):continue
        before=read(p);after=rewrite(before)
        if after!=before:backup(p);write(p,after)
for row in c['instanceRecords']:
    a=by_frame.get(row['spriteFrame'])
    if a:row.update(type=a['type'],assetKey=a['assetKey'])
for l in c['levels']:
    if l['retired']:continue
    pf=R/l['prefab'];data=read(pf)
    for o in data:
        if o.get('role')!='item':continue
        n=data[o['node']['__id__']];s=next(data[x['__id__']] for x in n['_components'] if data[x['__id__']]['__type__']=='cc.Sprite');o['assetKey']=by_frame[s['_spriteFrame']['__uuid__']]['assetKey']
    backup(pf);write(pf,data);digest=sha(pf);prefix={1:'warehouse',2:'restaurant',3:'livestream',4:'kitchen',6:'maternity'}[l['level']]
    for base in ['configs/art','configs/levels','docs/generated']:
        for p in (R/base).glob(prefix+'-*.json'):
            value=read(p)
            if isinstance(value,dict) and 'authorityPrefabSHA256' in value:value['authorityPrefabSHA256']=digest;write(p,value)
c.update(subtypeRevision='bag-textile-v1',missingAssets=[dict(id=a['id'],name=a['name'],file=a['file'],placedCount=a['placedCount'],instanceIDs=a['instanceIDs']) for a in active if a['missing']]);write(CAT,c);write(overrides_file,overrides)
for folder in (R/'assets/Props').iterdir():
    if folder.is_dir() and not any(folder.iterdir()):folder.rmdir();Path(str(folder)+'.meta').unlink(missing_ok=True)
counts=collections.Counter(a['type'] for a in active if a['present']);report=dict(revision=c['subtypeRevision'],movedImages=sum(x['present'] for x in changes),changedRecords=len(changes),presentPropImages=sum(present.values()),physicalTypes=len(counts),subtypes={k:dict(name=c['types'][k],files=counts[k],instances=sum(a['placedCount'] for a in active if a['present'] and a['type']==k)) for k in [*types,'scarf','cloth','storage','clothes'] if counts[k]},changes=changes,missingBefore=missing,missingNow=c['missingAssets'],imageBytesPreserved=True,spriteUUIDsPreserved=True,gameplayKindsAndOrdersUnchanged=True,walletDecision='User confirmed both blue floral zipper bags are coin/long wallets.')
write(R/'docs/generated/prop-subtype-refinement.json',report);write(R/'configs/assets/prop-subtypes.json',dict(version=1,types=types,decisions={a['id']:dict(type=a['type'],name=a['name']) for a in active if a['id'] in assignment},walletDecision=report['walletDecision']))
print(json.dumps({k:report[k] for k in ['movedImages','changedRecords','presentPropImages','physicalTypes','subtypes']},ensure_ascii=False))
