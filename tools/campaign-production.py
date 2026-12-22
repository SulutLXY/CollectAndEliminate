"""Seed editable 100-level production configs; audit assets without publishing drafts.

scaffold never overwrites authored configs, prefab layouts or ledger entries.
tables/audit read the current files, not the original outline.
"""
from pathlib import Path
import argparse, csv, hashlib, json, re, uuid, collections

ROOT = Path(__file__).resolve().parents[1]
CAMPAIGN = 'human-unclaimed-v2'
BASE = ROOT / 'configs/campaigns' / CAMPAIGN
ART = ROOT / 'assets/production' / CAMPAIGN
REPORT = ROOT / 'docs/generated/campaign-100'
NS = uuid.UUID('93faebf1-851c-4729-b647-84ab332334ef')
PHASES = ['opening', 'during', 'discovery', 'ending', 'failure']
CORE = ['主角', '牛头', '马面', '年糕']
ALIASES = {'主角':'player','玩家':'player','牛头':'bull-head','马面':'horse-face','年糕':'niangao',
           '被押送的年糕':'niangao','陆衡':'lu-heng','城隍':'city-god','钟馗':'zhong-kui',
           '孟婆':'meng-po','土地公':'earth-god','月老':'matchmaker','画皮妖':'painted-skin',
           '画皮':'painted-skin','黄皮子':'weasel','两位门神':'door-gods','门神':'door-gods',
           '探灵主播':'streamer','安全主播':'streamer','旧运输员':'old-carrier',
           '特效化妆师女孩':'makeup-artist','狐仙红娘':'fox-matchmaker',
           '面馆老板儿子':'noodle-son','纸扎店儿子':'paper-son','环卫奶奶':'sanitation-granny',
           '地铁司机亡魂':'metro-driver','系统守卫':'system-guard','普通外勤':'field-worker',
           '年轻女子亡魂':'woman-0413','女子亡魂':'woman-0413'}
BATTLES = {10,21,42,53,67,74,87,96,97,98}
UNITS = [(1,1),(2,2),(3,4),(5,6),(7,7),(8,10),(11,13),(14,15),(16,16),(17,18),
         (19,20),(21,21),(22,24),(25,25),(26,28),(29,31),(32,33),(34,35),(36,36),
         (37,39),(40,42),(43,44),(45,45),(46,48),(49,49),(50,50),(51,53),(54,55),
         (56,57),(58,58),(59,60),(61,62),(63,64),(65,67),(68,68),(69,74),(75,75),
         (76,77),(78,80),(81,82),(83,84),(85,87),(88,88),(89,90),(91,92),(93,93),
         (94,95),(96,98),(99,99),(100,100)]

def rel(p): return p.relative_to(ROOT).as_posix()
def read(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def write(p, data):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
def seed(p, data):
    if not p.exists(): write(p, data)
def key(text): return hashlib.sha256(text.encode('utf-8')).hexdigest()[:12]
def uid(text): return str(uuid.uuid5(NS, text))
def meta(p, importer, version):
    seed(Path(str(p)+'.meta'), {'ver':version,'importer':importer,'imported':True,
         'uuid':uid(rel(p)), 'files':[], 'subMetas':{}, 'userData':{}})
def directory(p):
    p.mkdir(parents=True, exist_ok=True)
    if (ROOT/'assets') in p.parents:
        for d in [p, *p.parents]:
            if d == ROOT/'assets': break
            meta(d, 'directory', '1.2.0')

def prefab(name, nodes):
    data=[{'__type__':'cc.Prefab','_name':name,'_objFlags':0,'_native':'',
           'data':{'__id__':1},'optimizationPolicy':0,'persistent':False}]
    for label in [name, *nodes]:
        i=len(data); parent=None if i==1 else 1
        data.append({'__type__':'cc.Node','_name':label,'_objFlags':0,'__editorExtras__':{},
            '_parent':None if parent is None else {'__id__':parent},'_children':[],
            '_active':True,'_components':[{'__id__':i+1}], '_prefab':{'__id__':i+2},
            '_lpos':{'__type__':'cc.Vec3','x':0,'y':0,'z':0},
            '_lrot':{'__type__':'cc.Quat','x':0,'y':0,'z':0,'w':1},
            '_lscale':{'__type__':'cc.Vec3','x':1,'y':1,'z':1},'_mobility':0,
            '_layer':33554432,'_euler':{'__type__':'cc.Vec3','x':0,'y':0,'z':0},'_id':''})
        data.append({'__type__':'cc.UITransform','_name':'','_objFlags':0,'node':{'__id__':i},
            '_enabled':True,'__prefab':None,'_id':'','_contentSize':{'__type__':'cc.Size','width':750,'height':1048},
            '_anchorPoint':{'__type__':'cc.Vec2','x':.5,'y':.5}})
        data.append({'__type__':'cc.PrefabInfo','root':{'__id__':1},'asset':{'__id__':0},
            'fileId':uid(name+label).replace('-','')[:22],'instance':None,'targetOverrides':None,
            'nestedPrefabInstanceRoots':None})
        if parent: data[1]['_children'].append({'__id__':i})
    return data

def outline():
    source=ROOT/'docs/story/拾遗司_100关剧情大纲_V2.0.md'
    text=source.read_text(encoding='utf-8-sig')
    matches=list(re.finditer(r'^### 第\s*(\d+)\s*关｜(.+)$',text,re.M));result=[]
    for i,m in enumerate(matches):
        end=matches[i+1].start() if i+1<len(matches) else text.index('\n---',m.end())
        fields={k:v.strip() for k,v in re.findall(r'^- \*\*(.+?)：\*\*(.*)$',text[m.end():end],re.M)}
        result.append((int(m[1]),m[2].strip(),fields))
    assert [x[0] for x in result]==list(range(1,101))
    return source, result

def scaffold():
    source, rows=outline(); assets={}; catalog=[]; characters={}; usages=collections.defaultdict(set)
    prior_assets={a['id']:a for a in read(BASE/'assets.json')['entries']} if (BASE/'assets.json').exists() else {}
    def asset(ident, kind, label, path, **extra):
        assets.setdefault(ident, {'id':ident,'kind':kind,'name':label,'path':rel(path),
            'status':'planned','required':True,'reuseOf':None,'reviewStatus':'unreviewed',**extra})
        directory(path.parent)
        if extra.get('sourcePsd'):(ROOT/extra['sourcePsd']).parent.mkdir(parents=True,exist_ok=True)
        if extra.get('sourceProject'):(ROOT/extra['sourceProject']).mkdir(parents=True,exist_ok=True)
        return ident
    # Existing masters are referenced in place; no image copying or speculative approval.
    existing=[]
    for a in read(ROOT/'docs/generated/dorm-shared-assets.json')['assets']:
        p=ROOT/'assets/bundles/level-dorm'/(a['path']+'.png');ident='existing-dorm-'+key(a['assetKey'])
        if not p.is_file():continue
        asset(ident,'existing-texture',a['assetKey'],p,status='imported',required=False,spriteFrame=a['spriteFrame'])
        existing.append(ident)
    char_config=read(ROOT/'assets/bundles/characters/configs/characters.json')['characters']
    for cid,c in char_config.items():
        for expression,a in {**c.get('expressions',{}),**c.get('portraits',{})}.items():
            ident='existing-character-'+key(cid+'/'+expression)
            asset(ident,'existing-portrait',c['name']+'/'+expression,ROOT/'assets/bundles/characters'/(a['path']+'.png'),
                  status='imported',required=False,spriteFrame=a['spriteFrame'],
                  characterId=cid,variantRole='portrait' if expression in c.get('portraits',{}) else 'expression')
    for n,title,fields in rows:
        lid=f'level-{n:03d}';chapter=f'chapter-{(n-1)//10+1:02d}'
        start,end=next((s,e) for s,e in UNITS if s<=n<=e);unit=f'unit-{start:03d}-{end:03d}'
        folder=BASE/'levels'/lid;level_art=ART/'chapters'/chapter
        scene_name=fields['单一场景'].split('（')[0].rstrip('。');scene_id='scene-'+key(scene_name)
        scene_asset=asset(scene_id,'scene-background',scene_name,ART/'shared/backgrounds'/scene_id/'background.png',
            sourcePsd=f'outputs/campaigns/{CAMPAIGN}/scenes/{scene_id}/scene.psd')
        prefab_path=level_art/'prefabs/scenes'/f'Level{n:03d}.prefab'
        prior_prefab=prior_assets.get(lid+'-scene-prefab')
        if prior_prefab and prior_prefab['status'] in ['imported','approved']:prefab_path=ROOT/prior_prefab['path']
        directory(prefab_path.parent)
        seed(prefab_path,prefab(f'Level{n:03d}', ['Background','Furniture','Items','Hotspots','StoryAnchors','Effects']))
        meta(prefab_path,'prefab','1.1.50')
        prefab_asset=asset(lid+'-scene-prefab','scene-prefab',title+'场景',prefab_path,status='scaffold',
                           reviewStatus='scaffold-only',required=True)
        # Real directories for production deliveries; no empty fake PNG/MP4 files.
        for d in [level_art/'textures/backgrounds'/lid,level_art/'textures/decor'/lid,
                  level_art/'textures/unique-props'/lid,level_art/'audio'/lid]: directory(d)
        categories=[c.strip('。 \r') for c in fields['收集类别'].split('、')]
        prop_rows=[]
        for c in categories:
            category='category-'+key(c);ident='prop-'+key(c)
            aid=asset(ident,'prop-master',c,ART/'shared/props'/category/'primary.png',
                sourcePsd=f'outputs/campaigns/{CAMPAIGN}/props/{category}/props.psd',
                categoryId=category,variantRole='representative',candidateAssetIds=[])
            prop_rows.append({'id':category,'name':c,'assetIds':[aid],'variants':[],
                'instanceCount':None,'orderQuantity':None,'matchingPolicy':'primary-kind',
                'layoutStatus':'pending','notes':'同类别可增不同造型；同款实例共用assetId，不复制PNG。'})
        key_fields={k:v for k,v in fields.items() if ('特别遗物' in k or '关键物' in k)}
        special=[]
        for j,(label,description) in enumerate(key_fields.items(),1):
            aid=asset(f'{lid}-key-prop-{j:02d}','key-prop',description.split('。')[0],
                level_art/'textures/unique-props'/lid/f'key-prop-{j:02d}.png',
                sourceDescription=description,sourceField=label,reviewStatus='needs-reuse-review',
                sourcePsd=f'outputs/campaigns/{CAMPAIGN}/{chapter}/{lid}/key-props.psd')
            special.append({'assetId':aid,'sourceField':label,'description':description,
                            'instanceId':None,'revealTriggerId':lid+'-discovery','status':'outline'})
        # Explicit story continuity: one carton asset identity across 1/53/100.
        if n in [1,53,100]:
            carton=asset('story-carton','story-prop','入职／救猫／结局纸箱',
                         ART/'shared/story-props/story-carton.png',continuityLevels=[1,53,100])
            special.append({'assetId':carton,'sourceField':'跨关连续性','description':'同一只故事纸箱的不同使用状态',
                            'instanceId':None,'revealTriggerId':None,'status':'planned'})
        actor_text=fields['出场'].replace('三人一猫','、'.join(CORE)).replace('三人','、'.join(CORE[:3])).replace('及','、')
        actor_ids=[]
        for actor in actor_text.rstrip('。').split('、'):
            actor=actor.strip();cid=ALIASES.get(actor,unit+'-npc-'+key(actor))
            actor_ids.append(cid)
            if cid not in characters:
                imported=char_config.get(cid)
                if not imported: imported=next((c for c in char_config.values() if c['name']==actor),None)
                existing_portraits=[a for a in assets.values() if a['kind']=='existing-portrait' and imported and a['name'].startswith(imported['name']+'/')]
                portraits=[a['id'] for a in existing_portraits if a['variantRole']=='portrait']
                expressions=[a['id'] for a in existing_portraits if a['variantRole']=='expression']
                if not portraits and not expressions:
                    portraits=[asset('portrait-'+cid,'portrait',actor,ART/'shared/characters'/cid/'portrait.png',maxSize=[512,512])]
                characters[cid]={'id':cid,'name':actor,'portraitAssetIds':portraits,'expressionAssetIds':expressions,
                    'status':'existing-reference' if imported else 'planned','maxTextureSize':[512,512]}
        story_fields={k:v for k,v in fields.items() if k not in ['类型','单一场景','出场','收集类别']}
        sequences={p: {'id':lid+'-'+p,'status':'needs-script','lines':[], 'sourceBeats':[]} for p in PHASES}
        quotes=[]
        for field,body in story_fields.items():
            phase='during' if field=='剧情与梗' else 'discovery' if ('特别遗物' in field or '关键物' in field) else 'ending'
            sequences[phase]['sourceBeats'].append({'sourceField':field,'text':body})
            for q in re.findall('“([^”]+)”',body):
                quotes.append({'id':f'{lid}-quote-{len(quotes)+1:03d}','phase':phase,'text':q,
                               'speakerId':None,'sourceField':field,'status':'needs-speaker-review',
                               'note':'原稿引号片段，可能为对白、界面文字或物件文字；不自动当作完整台词播放。'})
        sequences['opening']['sourceBeats']=[{'sourceField':'类型／单一场景','text':fields['类型']+' '+fields['单一场景']}]
        videos=[]
        for phase in ['opening','during','ending']:
            aid=asset(lid+'-video-'+phase,'cutscene-video',title+'/'+phase,
                level_art/'videos'/lid/phase/f'{phase}.mp4',required=(n==1 and phase=='opening'),
                deliveryDecision='required-by-outline' if n==1 and phase=='opening' else 'optional-slot',
                sourceProject=f'outputs/campaigns/{CAMPAIGN}/{chapter}/{lid}/videos/{phase}/')
            videos.append({'id':lid+'-clip-'+phase,'phase':phase,'assetId':aid,'enabled':False,
                'triggerId':lid+'-'+phase,'status':'needs-storyboard','skippable':True,
                'subtitleSequenceId':lid+'-'+phase,'fallback':'dialogue',
                'brief':fields['剧情与梗'] if phase!='ending' else '\n'.join(v for k,v in story_fields.items() if k!='剧情与梗')})
        refs={name:rel(folder/(name+'.json')) for name in ['scene','props','dialogues','cutscenes','triggers']}
        seed(folder/'level.json',{'version':1,'campaignId':CAMPAIGN,'id':lid,'number':n,'title':title,
            'chapterId':chapter,'unitId':unit,'unitStage':n-start+1,'unitStages':end-start+1,
            'type':fields['类型'],'battle':n in BATTLES,'status':'planned',
            'runtimeEnabled':False,'previousLevelId':f'level-{n-1:03d}' if n>1 else None,
            'nextLevelId':f'level-{n+1:03d}' if n<100 else None,'uiProfile':'collection',
            'actorIds':list(dict.fromkeys(actor_ids)),'configs':refs,
            'source':{'path':rel(source),'heading':f'第 {n} 关｜{title}'},
            'runtimeBinding':None,'orderWaves':[],'trayCapacity':None,
            'completion':{'type':'pending-review','requiredCategories':[p['id'] for p in prop_rows],
                          'keyPropAssetIds':[p['assetId'] for p in special]},
            'production':{'scene':'scaffold','props':'planned','dialogue':'outline','video':'planning'}})
        candidates=['assets/bundles/level-dorm/prefabs/dorm/DormSceneComplete.prefab'] if n in [25,28,47] else []
        candidates=[p for p in candidates if (ROOT/p).is_file()]
        seed(folder/'scene.json',{'version':1,'levelId':lid,'name':scene_name,'brief':fields['单一场景'],
            'singleInteractiveScene':True,'designSize':[750,1048],'designSizeStatus':'provisional-ui-slot',
            'prefabAssetId':prefab_asset,'backgroundAssetId':scene_asset,'variantAssetIds':[],
            'reuseCandidates':candidates,'requiredRoots':['Background','Furniture','Items','Hotspots','StoryAnchors','Effects'],
            'sourcePsd':assets[scene_asset]['sourcePsd'],'layoutAuthority':'scene-prefab'})
        seed(folder/'props.json',{'version':1,'levelId':lid,'categories':prop_rows,'keyProps':special,
            'instances':[],'notes':'补实际数量、款式、绑定ID与归一化轮廓；坐标只放场景Prefab。'})
        seed(folder/'dialogues.json',{'version':1,'levelId':lid,'actorIds':list(dict.fromkeys(actor_ids)),
            'maxVisibleLines':3,'sequences':sequences,'quoteDrafts':quotes,'sourceStory':story_fields})
        seed(folder/'cutscenes.json',{'version':1,'levelId':lid,'clips':videos,
             'notes':'每关预留关前/关中/关后视频槽，不代表必须制作三段视频；无成片前保持disabled。'})
        triggers=[{'id':lid+'-'+p,'event':event,'sequenceId':lid+'-'+p,'oncePerAttempt':True,
                   'videoClipId':lid+'-clip-'+p if p in ['opening','during','ending'] else None,
                   'condition':condition,'enabled':False,'status':'needs-binding'}
                  for p,event,condition in [('opening','level-enter',{}),('during','collection-progress',{'threshold':None}),
                  ('discovery','key-prop-revealed',{'instanceId':None}),('ending','level-completed',{}),('failure','level-failed',{})]]
        seed(folder/'triggers.json',{'version':1,'levelId':lid,'triggers':triggers})
        brief=folder/'README.md'
        if not brief.exists(): brief.write_text(f'# {n:03d} {title}\n\n场景：{fields["单一场景"]}\n\n出场：{fields["出场"]}\n\n类别：'+ '、'.join(categories)+'\n\n本目录为可编辑制作配置。场景Prefab已建空骨架，图片/视频按资产台账交付；对白原稿梗与引号片段已录入，正式台词在dialogues中编写。\n',encoding='utf-8')
        source_folder=ROOT/'outputs/campaigns'/CAMPAIGN/chapter/lid;source_folder.mkdir(parents=True,exist_ok=True)
        catalog.append({'id':lid,'number':n,'title':title,'chapterId':chapter,'config':rel(folder/'level.json')})
    seed(BASE/'catalog.json',{'version':1,'campaignId':CAMPAIGN,'name':'拾遗司：人间未签收',
        'sourceVersion':'V2.0','sourceSHA256':hashlib.sha256(source.read_bytes()).hexdigest(),
        'levels':catalog,'chapters':[{'id':f'chapter-{i:02d}','name':f'第{(i-1)*10+1}—{i*10}关资源组',
            'plannedBundle':f'level-campaign-{i:02d}','editorRoot':rel(ART/'chapters'/f'chapter-{i:02d}'),
            'runtimeEnabled':False} for i in range(1,11)],
        'units':[{'id':f'unit-{s:03d}-{e:03d}','firstLevel':s,'lastLevel':e} for s,e in UNITS],
        'characters':rel(BASE/'characters.json'),'assetLedger':rel(BASE/'assets.json')})
    for path,seed_rows in [(BASE/'assets.json',list(assets.values())),(BASE/'characters.json',list(characters.values()))]:
        existing_rows=read(path)['entries'] if path.exists() else []; known={r['id'] for r in existing_rows}
        write(path,{'version':1,'entries':existing_rows+[r for r in seed_rows if r['id'] not in known]})
    seed(BASE/'schema.json',{'version':1,'assetStates':['planned','imported','scaffold','in-review','approved'],
        'dialogueStates':['needs-script','needs-speaker-review','draft','approved'],
        'rule':'draft production config is not directly consumable by LevelAssembler',
        'requiredLevelConfigs':['scene','props','dialogues','cutscenes','triggers'],
        'assetDelivery':{'images':'PSD export -> PNG -> Cocos meta -> review -> approved',
                        'videos':'source project -> MP4 -> subtitle -> review -> approved'}})

def tables(strict_level=None):
    cat=read(BASE/'catalog.json');entries=cat['levels'];errors=[];usage=[];levels=[];dialogue_rows=[];video_rows=[]
    prop_rows=[];key_rows=[];quote_rows=[];trigger_rows=[]
    assets=read(BASE/'assets.json')['entries'];aids=[a['id'] for a in assets]
    if len(aids)!=len(set(aids)): errors.append('duplicate asset IDs')
    ledger={a['id']:a for a in assets};actors=read(BASE/'characters.json')['entries'];actor_map={a['id']:a for a in actors}
    if len(actor_map)!=len(actors):errors.append('duplicate actor IDs')
    if [e['number'] for e in entries]!=list(range(1,101)):errors.append('level numbers must be exactly 1..100')
    def use(lid,aid,role):
        usage.append({'levelId':lid,'assetId':aid,'role':role})
        if aid not in ledger:errors.append(lid+' missing asset ref '+aid)
    for entry in entries:
        level=read(ROOT/entry['config']);lid=entry['id'];configs={}
        if level['id']!=lid:errors.append(lid+' level identity mismatch')
        for kind,path in level['configs'].items():
            configs[kind]=read(ROOT/path)
            if configs[kind]['levelId']!=lid:errors.append(lid+' config identity mismatch '+kind)
        scene,props,dialogue,clips,triggers=[configs[k] for k in ['scene','props','dialogues','cutscenes','triggers']]
        if level['previousLevelId']!=(f'level-{entry["number"]-1:03d}' if entry['number']>1 else None):errors.append(lid+' invalid previous level')
        if level['nextLevelId']!=(f'level-{entry["number"]+1:03d}' if entry['number']<100 else None):errors.append(lid+' invalid next level')
        if len({c['id'] for c in props['categories']})!=len(props['categories']):errors.append(lid+' duplicate category IDs')
        if set(dialogue['sequences'])!=set(PHASES):errors.append(lid+' missing dialogue phase')
        use(lid,scene['prefabAssetId'],'scene-prefab');use(lid,scene['backgroundAssetId'],'background')
        for aid in scene['variantAssetIds']:use(lid,aid,'scene-variant')
        for c in props['categories']:
            prop_rows.append({'levelId':lid,'categoryId':c['id'],'name':c['name'],'assetIds':c['assetIds'],
                'instanceCount':c['instanceCount'],'orderQuantity':c['orderQuantity'],'matchingPolicy':c['matchingPolicy'],
                'layoutStatus':c['layoutStatus']})
            for aid in c['assetIds']:use(lid,aid,'category:'+c['id'])
            for variant in c['variants']:use(lid,variant['assetId'],'variant:'+c['id'])
        for p in props['keyProps']:
            use(lid,p['assetId'],'key-prop');key_rows.append({'levelId':lid,**p})
        for instance in props['instances']:
            if instance.get('assetId'):use(lid,instance['assetId'],'scene-instance:'+instance['id'])
        seqids={s['id'] for s in dialogue['sequences'].values()};clipids={c['id'] for c in clips['clips']}
        triggerids={t['id'] for t in triggers['triggers']}
        for p in props['keyProps']:
            if p['revealTriggerId'] and p['revealTriggerId'] not in triggerids:errors.append(lid+' key prop trigger missing')
        for q in dialogue['quoteDrafts']:quote_rows.append({'levelId':lid,**q})
        for t in triggers['triggers']:trigger_rows.append({'levelId':lid,**t})
        if len(triggerids)!=len(triggers['triggers']):errors.append(lid+' duplicate triggers')
        for cid in level['actorIds']:
            if cid not in actor_map:errors.append(lid+' missing actor '+cid);continue
            for aid in actor_map[cid]['portraitAssetIds']+actor_map[cid]['expressionAssetIds']:use(lid,aid,'actor:'+cid)
        for phase,sequence in dialogue['sequences'].items():
            for line in sequence['lines']:
                if line.get('speakerId') not in [None,*actor_map.keys()]:errors.append(lid+' unknown speaker')
            dialogue_rows.append({'levelId':lid,'phase':phase,'sequenceId':sequence['id'],'status':sequence['status'],
                'lineCount':len(sequence['lines']),'sourceBeats':'\n'.join(b['text'] for b in sequence['sourceBeats'])})
        for c in clips['clips']:
            use(lid,c['assetId'],'video:'+c['phase'])
            if c['triggerId'] not in triggerids or c['subtitleSequenceId'] not in seqids:errors.append(lid+' broken clip links')
            video_rows.append({'levelId':lid,'clipId':c['id'],'phase':c['phase'],'assetId':c['assetId'],
                'enabled':c['enabled'],'status':c['status'],'brief':c['brief']})
        for t in triggers['triggers']:
            if t['sequenceId'] not in seqids or (t['videoClipId'] and t['videoClipId'] not in clipids):errors.append(lid+' broken trigger links')
        pf=ROOT/ledger[scene['prefabAssetId']]['path'];data=read(pf)
        node_names={o.get('_name') for o in data if o.get('__type__')=='cc.Node'}
        if not set(scene['requiredRoots']).issubset(node_names):errors.append(lid+' scene roots missing')
        if any(o.get('_name') in ['HudRoot','SceneSlot','DialogueSlot'] for o in data):errors.append(lid+' mixed UI/scene prefab')
        for m in re.finditer(r'"__id__": (\d+)',json.dumps(data)):
            if int(m[1])>=len(data):errors.append(lid+' invalid prefab index')
        if level['runtimeEnabled'] and level['status']!='approved':errors.append(lid+' draft cannot be enabled')
        levels.append({'levelId':lid,'number':entry['number'],'title':level['title'],'chapter':level['chapterId'],
            'unitId':level['unitId'],'unitStage':level['unitStage'],'unitStages':level['unitStages'],
            'type':level['type'],'battle':level['battle'],
            'scene':scene['name'],'prefab':rel(pf),'categoryCount':len(props['categories']),
            'categories':'、'.join(c['name'] for c in props['categories']),'keyProps':'；'.join(p['description'] for p in props['keyProps']),
            'actors':'、'.join(actor_map[c]['name'] for c in level['actorIds'] if c in actor_map),
            'status':level['status'],'config':entry['config'],'sceneConfig':level['configs']['scene'],
            'propsConfig':level['configs']['props'],'dialogueConfig':level['configs']['dialogues'],
            'cutsceneConfig':level['configs']['cutscenes'],'triggerConfig':level['configs']['triggers']})
    asset_rows=[];missing=[];users=collections.defaultdict(set)
    for u in usage:users[u['assetId']].add(u['levelId'])
    for a in assets:
        path=ROOT/a['path'];exists=path.is_file()
        if not path.resolve().is_relative_to(ROOT.resolve()):errors.append('asset outside project: '+a['id'])
        if exists and a['kind'] in ['portrait','existing-portrait']:
            png=path.read_bytes()
            if png[:8]!=b'\x89PNG\r\n\x1a\n' or len(png)<26 or max(int.from_bytes(png[16:20],'big'),int.from_bytes(png[20:24],'big'))>512:errors.append('portrait must be PNG <=512x512: '+a['id'])
        row={k:a[k] for k in ['id','kind','name','path','status','required']}
        row['reuseOf']=a.get('reuseOf')
        if a.get('reuseOf') and a['reuseOf'] not in ledger:errors.append('missing reuse target: '+a['id'])
        row.update(exists=exists,bytes=path.stat().st_size if exists else 0,
            sha256=hashlib.sha256(path.read_bytes()).hexdigest() if exists else None,
            cocosUuid=read(Path(str(path)+'.meta'))['uuid'] if Path(str(path)+'.meta').exists() else None,
            usedBy=sorted(users[a['id']]),sourcePsd=a.get('sourcePsd'),reviewStatus=a['reviewStatus'])
        if a['status'] in ['imported','approved'] and not exists:errors.append('claimed imported asset missing: '+a['id'])
        if not exists:missing.append(row)
        asset_rows.append(row)
    REPORT.mkdir(parents=True,exist_ok=True)
    def csvfile(name,rows):
        if not rows:return
        with (REPORT/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader()
            for row in rows:writer.writerow({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(dict,list)) else v for k,v in row.items()})
    for name,rows in [('levels',levels),('props',prop_rows),('key-props',key_rows),('assets',asset_rows),
        ('asset-usages',usage),('characters',actors),('dialogues',dialogue_rows),('dialogue-quotes',quote_rows),
        ('triggers',trigger_rows),('videos',video_rows),('missing-assets',missing)]:csvfile(name,rows)
    project_assets=[]
    for p in sorted((ROOT/'assets/bundles').rglob('*')):
        if p.is_file() and p.suffix.lower() in ['.png','.prefab','.mp4','.wav','.mp3']:
            mp=Path(str(p)+'.meta')
            project_assets.append({'path':rel(p),'name':p.stem,'kind':p.suffix[1:],'bytes':p.stat().st_size,
                'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'cocosUuid':read(mp)['uuid'] if mp.exists() else None})
    csvfile('existing-project-assets',project_assets)
    candidates=[]
    for a in assets:
        if a['kind']!='prop-master':continue
        words=[a['name']]+[w for w in ['纸箱','胶带','手机','书','杯','背包','鞋','袜','手柄','耳机','镜','钥匙','灯','碗','药','绳'] if w in a['name']]
        for p in project_assets:
            if p['kind']=='png' and any(word in p['name'] for word in words):
                candidates.append({'assetId':a['id'],'name':a['name'],'candidatePath':p['path'],
                                   'candidateUuid':p['cocosUuid'],'status':'needs-human-review'})
    csvfile('reuse-candidates',candidates)
    write(REPORT/'asset-inventory.json',{'assets':asset_rows,'usages':usage})
    write(REPORT/'missing-assets.json',{'assets':missing})
    if strict_level:
        required={u['assetId'] for u in usage if u['levelId']==strict_level}
        if strict_level not in {e['id'] for e in entries}:errors.append('unknown strict level '+strict_level)
        for aid in required:
            if ledger[aid]['required'] and (ledger[aid]['status']!='approved' or not (ROOT/ledger[aid]['path']).is_file()):errors.append('not release-ready: '+aid)
        seq=read(BASE/'levels'/strict_level/'dialogues.json')['sequences']
        if any(s['status']!='approved' for p,s in seq.items() if p in ['opening','ending']):errors.append('dialogue not approved: '+strict_level)
    report={'campaignId':CAMPAIGN,'levels':len(entries),'scenePrefabs':len(levels),'resourceGroups':len(cat['chapters']),
        'storyUnits':len(cat['units']),
        'assets':len(assets),'existingFiles':sum(r['exists'] for r in asset_rows),'missingFiles':len(missing),
        'uniqueExistingFiles':len({r['path'] for r in asset_rows if r['exists']}),
        'dialogueSequences':len(dialogue_rows),'dialogueQuoteDrafts':len(quote_rows),'videoSlots':len(video_rows),'assetUsages':len(usage),
        'categoryAssignments':len(prop_rows),'uniqueCategoryMasters':sum(a['kind']=='prop-master' for a in assets),
        'assetKinds':dict(collections.Counter(a['kind'] for a in assets)),
        'existingProjectAssets':len(project_assets),'reuseCandidates':len(candidates),
        'errors':errors,'passed':not errors,'note':'missing planned assets are backlog, not completed resources'}
    write(REPORT/'audit.json',report);print(json.dumps(report,ensure_ascii=False,indent=2))
    if errors:raise SystemExit(1)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['scaffold','tables','audit']);parser.add_argument('--ready-level')
    args=parser.parse_args()
    if args.action=='scaffold':scaffold()
    tables(args.ready_level)
