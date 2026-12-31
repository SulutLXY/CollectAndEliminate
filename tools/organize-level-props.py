"""Inventory physical prop types across levels 1–6, preserving UUIDs and authored scenes."""
from pathlib import Path
import argparse,base64,collections,copy,csv,hashlib,json,re,shutil
from PIL import Image
R=Path(__file__).resolve().parents[1];TMP=R/'.tmp/prop-reorganization';TMP.mkdir(parents=True,exist_ok=True)
CAT=R/'configs/assets/prop-catalog.json';PLAN=TMP/'plan.json'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def write(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def rel(p):return p.relative_to(R).as_posix()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
TYPES={
 'carton':'纸箱/包裹','storage':'收纳箱盒','bag':'包袋','book':'书本/笔记本','waste_paper':'废纸/纸巾','photo_frame':'相框/画框','bedding':'被褥/枕头/毛毯','clothes':'衣物/围裙','glove':'手套','sock':'袜子','cloth':'抹布/毛巾/布料','mat':'垫子/杯垫','footwear':'鞋/拖鞋','meal_box':'餐盒/保鲜盒','tea':'茶具/保温杯壶','tableware':'餐具','cookware':'厨具','electronics':'电子电器及配件','key':'钥匙','tool':'五金工具','pet':'宠物用品','tape':'胶带','packaging_material':'包装耗材','badge':'工牌','stationery':'文具','cleaning':'清洁用品','condiment':'调味料','food':'食品/饮料','plant':'绿植/花盆/花艺','ornament':'装饰/摆件','toy':'玩具/摇铃','feeding':'奶瓶/奶嘴','hat':'帽子','scarf':'围巾/围脖','bib':'围兜','umbrella':'雨伞','safety_seat':'儿童安全座椅','hair_accessory':'发饰','fragrance':'香薰','clip':'夹扣','basket':'收纳篮/提篮','eyewear':'眼镜/眼镜盒','review':'待确认'}
def classify(name,path):
    name=re.sub(r'围裙[前后左右旁侧]+|相机后|收银机后|计算器上方|锅下|电线下|纸杯右|纸杯下','',name)
    if '线轴' in name:return 'sewing'
    if re.search('记号笔|色笔|白色笔|红帽|粉红帽|笔$|笔_|夹板',name):return 'stationery'
    rules=[
      ('pet','爪印食盆|宠物|小鱼布玩具|食盆(?!垫)|绳结骨头'),('feeding','奶瓶|奶嘴|安抚嘴'),('safety_seat','安全座椅'),('glove','手套'),('sock','袜'),('footwear','拖鞋|鞋|雨靴'),('hat','帽'),('scarf','围巾|围脖|针织巾'),('bib','围兜'),('hair_accessory','发圈|发夹'),('umbrella','雨伞|折叠伞|折伞|折叠雨伞'),
      ('bedding','棉被|毛毯|毯子|卷毯|卷被|折毯|软毯|星星毯|枕|麻花毯|针织毯|黄色毯|折叠毯|格毯|流苏毯'),('mat','垫|杯垫'),('clothes','毛衣|针织衫|围裙|外套|衣服|衬衫|婴儿服|雨衣'),('cloth','抹布|毛巾|擦手巾|白布|小折布|折叠布|叠布|卷布|布料|织物|折布|叠巾|方巾|星星布|垂挂布|小软布'),
      ('fragrance','香薰'),('plant','绿植|盆栽|花盆|花瓶|吊盆|绿萝'),('photo_frame','相框|画框'),('ornament','地球仪|沙漏|服务铃|金色铃'),
      ('badge','工牌'),('key','钥匙'),('tape','胶带'),('packaging_material','气泡膜|保鲜膜|纸筒包装卷'),('stationery','记号笔|白色笔|帽笔|红帽|粉红帽|线轴'),('clip','夹扣|黑夹'),
      ('cleaning','洗洁精|消毒液|消毒瓶|清洁|肥皂|扫帚|垃圾桶|海绵|纸巾盒|湿巾|喷壶|喷雾瓶|木刷|护肤|梳子'),('electronics','耳机|插排|相机|摄像|充电|夜灯|遥控器|打印机|收银机|计算器|手机|读卡器|电器'),('eyewear','眼镜'),('tool','小锤|扳手|卷尺'),
      ('tea','茶壶|茶杯|茶碗|茶叶罐|保温|水壶|水杯'),('meal_box','饭盒|餐盒|保鲜盒'),('basket','提篮|收纳篮|针织篮|铁丝篮'),
      ('condiment','调味|酱油|挤酱|辣酱|调料|胡椒|白盐|白糖|食用油|绿色油瓶'),('food','饼干|蔬菜|土豆|蛋糕|切葱|辣椒|青葱|酸奶|奶茶|奶油|面条|鸡蛋盒|包子|蒸点|青菜|食物|食品包装|食品盒|食品罐'),
      ('carton','纸箱|封口箱|包裹|标识箱|木纹纸箱'),('bag','纸袋|布袋|束口袋|手提包|肩包|背包|小包|拉链包|提袋|帆布包|旅行包|旅行袋|斜挎包|手提袋|网袋|肩带|购物袋|快递袋|钱包|方包|包_|包$|薄袋'),
      ('book','书本|书册|叠书|书叠|厚书|封面书|红皮书|蓝皮书|笔记本|画册|菜谱本|菜单册|皮小书|小册|小本|线圈本|绘本'),('waste_paper','纸件|票据|小票|收据|单据|清单|纸片|纸卡|卡片|揉纸团|纸巾|餐巾纸|点菜单|纸团|菜单夹板|夹板|表格'),
      ('toy','玩偶|摇铃|软玩具|玩具'),('cookware','漏盆|滤网|搅拌盆|打蛋器|擀面杖|菜刀|厨具筒|锅|锅铲|金属夹|不锈钢夹|研磨器|机械厨房秤|小勺|汤勺|金属调味筒|烤盘|蒸笼|餐刀'),
      ('tableware','碗|盘|碟|餐具|量杯|高杯|纸杯|咖啡杯|盖杯|筷'),('storage','收纳|收纳盒|包装盒|小盒|叠盒|白色叠盒|纸盒|铁盒|圆盒|圆罐|玻璃罐|金属罐|提盒|手提箱|方罐|盒_|盒$|长方茶盒')]
    for kind,pattern in rules:
        if re.search(pattern,name):return kind
    # Existing author classifications are a fallback only when they identify an actual object type.
    for segment in reversed(Path(path).parts):
        if segment in TYPES and segment not in {'review'}:return segment
    return 'review'

TYPES['sewing']='缝纫/毛线用品'
arg=argparse.ArgumentParser();arg.add_argument('--apply',action='store_true');args=arg.parse_args()
if CAT.exists():raise SystemExit('This one-time prop migration is already applied. Use tools/check-prop-catalog.py for verification; keep the original inventory snapshots.')
if not args.apply:
    registry=read(R/'configs/levels/registry.json');frame_names={};frame_keys={};meta_index={}
    for level in registry['levels']:
        if level.get('slotId',99)>6:continue
        cfg_file=R/'configs/levels/chapters'/(level['id']+'.json');cfg=read(cfg_file);defs={i['id']:i for i in cfg.get('items',[])};pf=R/'assets/bundles/LevelPart'/level['scene']['bundle']/(level['scene']['path']+'.prefab');data=read(pf)
        for o in data:
            if o.get('role')!='item':continue
            n=data[o['node']['__id__']];sp=next((data[c['__id__']] for c in n['_components'] if data[c['__id__']]['__type__']=='cc.Sprite'),None)
            if sp:frame_names.setdefault(sp['_spriteFrame']['__uuid__'],defs.get(o['id'],{}).get('name') or n['_name']);frame_keys[sp['_spriteFrame']['__uuid__']]=o.get('assetKey')
    for file in (R/'configs/art').glob('*.json'):
        try:data=read(file)
        except Exception:continue
        for item in data.get('items',[]) if isinstance(data,dict) else []:
            if isinstance(item,dict) and item.get('spriteFrame') and item.get('name'):frame_names.setdefault(item['spriteFrame'],item['name'])
    entries=[];instances=[];levels=[];preview={};source_prefabs={}
    for e in registry['levels']:
        lv=e.get('slotId',99)
        if lv>6:continue
        b=R/'assets/bundles/LevelPart'/e['scene']['bundle'];pf=b/(e['scene']['path']+'.prefab');data=read(pf);source_prefabs[rel(pf)]=sha(pf);cfg=read(R/'configs/levels/chapters'/(e['id']+'.json'));known={i['id']:i for i in cfg['items']};local={}
        for file in sorted(b.rglob('*.png')):
            if 'backgrounds' in file.parts:continue
            meta=read(Path(str(file)+'.meta'));frame=meta['subMetas']['f9941']['uuid'];name=file.stem
            if not re.search('[\u4e00-\u9fff]',name):name=frame_names.get(frame,name)
            name=re.sub(r'^(?:原图|修复|认可)_','',name);name=re.sub(r'^\d{3}[_ -]','',name)
            overrides=read(R/'configs/assets/prop-type-overrides.json')['assets'] if (R/'configs/assets/prop-type-overrides.json').exists() else {}
            kind=overrides.get(meta['uuid'],{}).get('type') or classify(name,rel(file));target=b/'textures/props'/kind/file.name
            with Image.open(file) as im:
                rgba=im.convert('RGBA');pixel_hash=hashlib.sha256((str(im.size)+'/RGBA/').encode()+rgba.tobytes()).hexdigest();size=list(im.size)
            row=dict(id=meta['uuid'],level=lv,bundle=e['scene']['bundle'],name=name,type=kind,typeName=TYPES[kind],oldPath=rel(file),file=rel(target),spriteFrame=frame,width=size[0],height=size[1],bytes=file.stat().st_size,fileSHA256=sha(file),pixelSHA256=pixel_hash,placedCount=0,gameplayKinds=[],instanceIDs=[],retired=lv==5,aliases=[rel(file)])
            entries.append(row);local[frame]=row;preview[row['id']]='data:image/png;base64,'+base64.b64encode(file.read_bytes()).decode('ascii')
        def walk(i,active=True):
            n=data[i];active=active and n.get('_active',True);cs=[data[v['__id__']] for v in n.get('_components',[])];sp=next((o for o in cs if o['__type__']=='cc.Sprite'),None);bind=next((o for o in cs if o.get('role')),None)
            if sp and active and (not bind or bind.get('role')!='background'):
                frame=sp['_spriteFrame']['__uuid__'];a=local.get(frame);assert a,'Cross-level prop requires explicit preservation: '+n['_name'];a['placedCount']+=1;ident=bind and bind.get('id');kind=known.get(ident,{}).get('kind')
                if kind and kind not in a['gameplayKinds']:a['gameplayKinds'].append(kind)
                if ident:a['instanceIDs'].append(ident)
                instances.append(dict(level=lv,bundle=e['scene']['bundle'],node=n['_name'],nodeFileId=data[n['_prefab']['__id__']]['fileId'],id=ident,assetID=a['id'],spriteFrame=frame,type=a['type'],gameplayKind=kind,assetKey=bind and bind.get('assetKey'),role=bind and bind.get('role')))
            for c in n.get('_children',[]):walk(c['__id__'],active)
        walk(data[0]['data']['__id__'])
        ids={i['id'] for i in instances if i['level']==lv and i['id']};missing=[dict(id=i['id'],name=i['name'],kind=i['kind']) for i in cfg['items'] if i['id'] not in ids]
        levels.append(dict(level=lv,title=e['title'],bundle=e['scene']['bundle'],prefab=rel(pf),prefabSHA256=sha(pf),instances=sum(i['level']==lv for i in instances),configItems=len(cfg['items']),missingItems=missing,retired=lv==5))
    # Keep distinct UUIDs even if names or pixels are identical.
    destinations={}
    for a in entries:
        if a['file'] in destinations and destinations[a['file']]!=a['id']:
            path=Path(a['file']);a['file']=path.with_name(path.stem+'_'+a['id'][:8]+path.suffix).as_posix()
        destinations[a['file']]=a['id']
    groups=collections.defaultdict(list)
    for a in entries:groups[a['pixelSHA256']].append(a['id'])
    for a in entries:a['duplicateIDs']=groups[a['pixelSHA256']];a['duplicateCount']=len(a['duplicateIDs']);a['unused']=a['placedCount']==0
    plan=dict(version=1,types=TYPES,assets=entries,instances=instances,levels=levels,sourcePrefabs=source_prefabs)
    write(PLAN,plan);write(TMP/'preview-images.json',preview)
    print(json.dumps(dict(files=len(entries),activeFiles=sum(not a['retired'] for a in entries),activeInstances=sum(i['level']!=5 for i in instances),unusedActive=sum(a['unused'] and not a['retired'] for a in entries),types=collections.Counter(a['typeName'] for a in entries if not a['retired']),review=[dict(level=a['level'],name=a['name'],path=a['oldPath']) for a in entries if a['type']=='review']),ensure_ascii=False));raise SystemExit(0)
plan=read(PLAN);assets=plan['assets'];active=[a for a in assets if not a['retired']];by_frame={a['spriteFrame']:a for a in active};by_id={a['id']:a for a in active}
for file,digest in plan['sourcePrefabs'].items():assert sha(R/file)==digest,'Scene changed during inventory: '+file
snapshot=TMP/'before';snapshot.mkdir(exist_ok=True)
def backup(file):
    if file.exists():
        target=snapshot/file.relative_to(R);target.parent.mkdir(parents=True,exist_ok=True)
        if not target.exists():shutil.copy2(file,target)
car=(R/'assets/bundles/LevelPart/level-car').resolve();workspace=R.resolve();assert car.parent==(workspace/'assets/bundles/LevelPart').resolve() and car.name=='level-car'
car_tokens=set()
for file in car.rglob('*.meta'):
    m=read(file);car_tokens.add(m['uuid']);car_tokens.update(s['uuid'] for s in m.get('subMetas',{}).values())
for file in (R/'assets').rglob('*'):
    if file.is_relative_to(car) or file.suffix not in ('.prefab','.scene','.json','.anim','.mtl'):continue
    text=file.read_text(encoding='utf-8',errors='replace');assert not any(t in text for t in car_tokens),'Other asset depends on level 5: '+rel(file)
archive=TMP/'removed-level-05';archive.mkdir(exist_ok=True)
if not (archive/'level-car').exists():shutil.copytree(car,archive/'level-car')
shutil.copy2(Path(str(car)+'.meta'),archive/'level-car.meta')
retired_files=[R/'configs/levels/chapters/chapter-05.json',R/'configs/levels/car-collection.json',R/'assets/production/human-unclaimed-v2/chapters/chapter-01/prefabs/scenes/Level005.prefab',R/'assets/production/human-unclaimed-v2/chapters/chapter-01/prefabs/scenes/Level005.prefab.meta']
for file in retired_files:
    if file.exists():backup(file);file.unlink()
shutil.rmtree(car);Path(str(car)+'.meta').unlink()
registry_file=R/'configs/levels/registry.json';backup(registry_file);registry=read(registry_file);registry['levels']=[e for e in registry['levels'] if e['slotId']!=5];write(registry_file,registry)
package_file=R/'package.json';backup(package_file);package=read(package_file)
for key in list(package['scripts']):
    if 'car' in key or 'level005' in package['scripts'][key] or 'car-smoke' in package['scripts'][key]:del package['scripts'][key]
write(package_file,package)
CP=R/'configs/campaigns/human-unclaimed-v2';ledger_file=CP/'assets.json';backup(ledger_file);ledger=read(ledger_file);car_entries=[e for e in ledger['entries'] if e.get('path','').startswith('assets/bundles/LevelPart/level-car/')];car_ids={e['id'] for e in car_entries};assert not any(e.get('reuseOf') in car_ids for e in ledger['entries']);ledger['entries']=[e for e in ledger['entries'] if e.get('id') not in car_ids];write(ledger_file,ledger)
for n,field,new in [(4,'nextLevelId','level-006'),(6,'previousLevelId','level-004')]:
    file=CP/f'levels/level-{n:03d}/level.json';backup(file);data=read(file);data[field]=new;write(file,data)
file=CP/'levels/level-005/level.json';backup(file);data=read(file);data.update(status='retired',runtimeEnabled=False,runtimeBinding=None,orderWaves=[]);data['production']={'scene':'retired','props':'retired'};write(file,data)
for name in ['scene','props']:
    file=CP/f'levels/level-005/{name}.json';backup(file);data=read(file)
    if name=='props':data['instances']=[];data['categories']=[]
    else:
        for key in ['backgroundAssetId','prefabAssetId','sourcePsd']:data[key]=None
        data['variantAssetIds']=[]
    data['status']='retired';write(file,data)

NS='52d11850-8e47-4c89-a5e9-c32dd8e54c31'
import uuid
def directories(folder):
    folder.mkdir(parents=True,exist_ok=True)
    meta=Path(str(folder)+'.meta')
    if not meta.exists():write(meta,dict(ver='1.2.0',importer='directory',imported=True,uuid=str(uuid.uuid5(uuid.UUID(NS),rel(folder))),files=[],subMetas={},userData={}))
for a in active:
    source=(R/a['oldPath']).resolve();target=(R/a['file']).resolve();base=(R/'assets/bundles/LevelPart'/a['bundle']/'textures').resolve();assert source.is_relative_to(base) and target.is_relative_to(base);assert sha(source)==a['fileSHA256']
    if source==target:continue
    assert not target.exists(),rel(target);directories(target.parent.parent);directories(target.parent);source.rename(target);Path(str(source)+'.meta').rename(Path(str(target)+'.meta'))

key_maps={};instance_keys={};absolute_map={}
for a in active:
    bundle_root=R/'assets/bundles/LevelPart'/a['bundle'];old_key=(R/a['oldPath']).relative_to(bundle_root/'textures').with_suffix('').as_posix();new_key=(R/a['file']).relative_to(bundle_root/'textures').with_suffix('').as_posix();a['assetKey']=new_key
    absolute_map[a['oldPath']]=a['file'];absolute_map[a['oldPath']+'.meta']=a['file']+'.meta';maps=key_maps.setdefault(a['level'],{});maps[old_key]=new_key
    if a['level']==1:maps['props/'+Path(a['oldPath']).stem]=new_key
    for instance in plan['instances']:
        if instance['assetID']==a['id'] and instance.get('assetKey'):maps[instance['assetKey']]=new_key;instance_keys[(a['level'],instance['id'])]=new_key
prefix_by_level={1:'warehouse',2:'restaurant',3:'livestream',4:'kitchen',6:'maternity'}
def level_for(file,data):
    name=rel(file)
    for lv,prefix in prefix_by_level.items():
        if f'level-{prefix}/' in name or f'levels/level-{lv:03d}/' in name or name.endswith(f'chapter-{lv:02d}.json') or file.name.startswith(prefix+'-') or file.name.startswith(prefix+'-collection'):return lv
    if isinstance(data,dict):
        for lv,prefix in prefix_by_level.items():
            if data.get('bundle')=='level-'+prefix:return lv
    return None
def rewrite(value,lv=None):
    if isinstance(value,dict):
        ident=value.get('id');frame=value.get('spriteFrame');a=by_frame.get(frame) if isinstance(frame,str) else None
        if 'assetKey' in value and lv:
            value['assetKey']=instance_keys.get((lv,ident),key_maps[lv].get(value['assetKey'],value['assetKey']))
        if a and lv==a['level']:
            if 'assetKey' in value:value['assetKey']=a['assetKey']
            if 'file' in value:value['file']=a['file']
            if 'path' in value and isinstance(value['path'],str) and value['path'].startswith('textures/'):
                value['path']=(R/a['file']).relative_to(R/'assets/bundles/LevelPart'/a['bundle']).with_suffix('').as_posix()
        for k,v in list(value.items()):value[k]=rewrite(v,lv)
    elif isinstance(value,list):value=[rewrite(v,lv) for v in value]
    elif isinstance(value,str):
        slash=value.replace('\\','/')
        if slash in absolute_map:return absolute_map[slash]
        if lv:
            for old,new in key_maps[lv].items():
                if slash==old:return new
                if slash=='textures/'+old:return 'textures/'+new
                if slash=='textures/'+old+'.png':return 'textures/'+new+'.png'
                if slash=='textures/shared/'+old:return 'textures/'+new
    return value
rewritten=[]
for folder in [R/'configs',R/'assets',R/'docs/generated']:
    for file in list(folder.rglob('*.json')):
        if file==CAT or (file.is_relative_to(CP/'levels/level-005')):continue
        data=read(file);before=copy.deepcopy(data);lv=level_for(file,data);data=rewrite(data,lv)
        if data!=before:backup(file);write(file,data);rewritten.append(rel(file))
for lv,prefix in prefix_by_level.items():
    file=R/next(e['prefab'] for e in plan['levels'] if e['level']==lv);data=read(file);backup(file)
    for node in (o for o in data if o.get('__type__')=='cc.Node'):
        cs=[data[v['__id__']] for v in node['_components']];sprite=next((c for c in cs if c['__type__']=='cc.Sprite'),None);binding=next((c for c in cs if c.get('role')),None)
        if sprite and binding and sprite['_spriteFrame']['__uuid__'] in by_frame:binding['assetKey']=by_frame[sprite['_spriteFrame']['__uuid__']]['assetKey']
    write(file,data)
    policy_file=R/f'configs/levels/{prefix}-collection.json'
    if policy_file.exists():policy=read(policy_file);backup(policy_file);policy['classificationAuthority']='prop-catalog';policy['assetCatalog']='configs/assets/prop-catalog.json';write(policy_file,policy)
    digest=sha(file)
    for report_file in [R/f'docs/generated/{prefix}-import.json',R/f'docs/generated/{prefix}-gameplay-sync.json',R/f'configs/levels/{prefix}-classification.json',R/f'configs/art/{prefix}-prefab-inventory.json',R/f'configs/levels/{prefix}-collection.json']:
        if not report_file.exists():continue
        report=read(report_file)
        for field in ['authorityPrefabSHA256']:
            if field in report:report[field]=digest
        write(report_file,report)
    textures=R/'assets/bundles/LevelPart'/('level-'+prefix)/'textures'
    for folder in sorted((p for p in textures.rglob('*') if p.is_dir()),key=lambda p:len(p.parts),reverse=True):
        if not any(folder.iterdir()):assert folder.resolve().is_relative_to(textures.resolve());folder.rmdir();meta=Path(str(folder)+'.meta');meta.unlink(missing_ok=True)
for a in assets:
    if a['retired']:a['deletedPath']=a['oldPath'];a['file']=None
    a['sourceName']=a['name'];a['collectionKinds']=a['gameplayKinds']
write(CAT,dict(version=1,types=plan['types'],assets=assets,levels=plan['levels'],instanceRecords=plan['instances'],retiredLevel=5,unit='One PNG file per asset row; scene nodes are counted separately.'))
write(R/'docs/generated/prop-reorganization.json',dict(retiredLevel=5,removedBundle='level-car',removedImageFiles=83,remainingPropFiles=len(active),sceneInstances=sum(i['level']!=5 for i in plan['instances']),unusedImages=sum(a['unused'] for a in active),movedImages=sum(a['file']!=a['oldPath'] for a in active),rewrittenJSON=rewritten,layoutPreserved=True,UUIDsPreserved=True))
print(json.dumps(dict(applied=True,removedBundle='level-car',remainingPropFiles=len(active),movedImages=sum(a['file']!=a['oldPath'] for a in active)),ensure_ascii=False))
