"""Publish registered levels only; never recreate retired demo bundles."""
from pathlib import Path
import argparse, json, uuid
from asset_locations import bundle_dir, bundles
ROOT=Path(__file__).resolve().parents[1]
BR=ROOT/'assets/bundles'
RETIRED={'level-dorm','level-tomb','level-stories','level-car'}
NS=uuid.UUID('a7bc2816-dcfa-4622-9f28-764ee10fe368')
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def write(p,data):p.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def meta(p,importer,version):
 m=Path(str(p)+'.meta')
 if not m.exists():write(m,{'ver':version,'importer':importer,'imported':True,'uuid':str(uuid.uuid5(NS,p.relative_to(ROOT).as_posix())),'files':[],'subMetas':{},'userData':{}})
def dirs(p):
 p.mkdir(parents=True,exist_ok=True)
 for d in [p,*p.parents]:
  if d==ROOT/'assets':break
  meta(d,'directory','1.2.0')
registry=read(ROOT/'configs/levels/registry.json')
entries=registry['levels']
parser=argparse.ArgumentParser()
parser.add_argument('--level',help='Publish only this level config while refreshing the shared registry and bundle list.')
args=parser.parse_args()
if args.level:assert any(e['id']==args.level for e in entries),('Unknown registered level',args.level)
for field in ['id','slotId']:
 values=[e[field] for e in entries];assert len(values)==len(set(values)),('duplicate registry field',field)
refs=[registry['campaign']]
for profile in registry['uiProfiles'].values():
 refs.append(profile['page'])
 if profile.get('dialogue'):refs.append(profile['dialogue'])
for entry in entries:
 assert entry['mode'] in ['collection','preview']
 refs.extend([entry['scene'],entry['config'],*entry.get('alternates',{}).values()])
 scene=bundle_dir(entry['scene']['bundle'])/(entry['scene']['path']+'.prefab')
 assert scene.is_file(),('missing registered scene',scene)
 if entry['mode']=='collection':
  assert entry['progressId']==entry['slotId']
  author=ROOT/'configs/levels/chapters'/(entry['id']+'.json')
  cfg=read(author);assert cfg['id']==entry['id'] and cfg['story']['id']==entry['progressId']
  target=bundle_dir(entry['config']['bundle'])/(entry['config']['path']+'.json')
  if not args.level or entry['id']==args.level:
   dirs(target.parent);write(target,cfg);meta(target,'json','1.0.0')
for ref in refs:
 assert ref['bundle'] not in RETIRED,('retired bundle referenced',ref)
 assert any((bundle_dir(ref['bundle'])/(ref['path']+extension)).is_file() for extension in ['.prefab','.json']),('missing registered asset',ref)
campaign=bundle_dir(registry['campaign']['bundle'])/(registry['campaign']['path']+'.json')
assert campaign.is_file(),('missing campaign settings',campaign)
catalog=[]
for slot in range(1,max(12,max(e['slotId'] for e in entries))+1):
 e=next((v for v in entries if v['slotId']==slot),None)
 catalog.append({'id':slot,'title':e['title'] if e else '后续委托','playable':bool(e and e['mode']=='collection'),'relicId':e.get('relicId') if e else None,'previewId':e['id'] if e and e['mode']=='preview' else None})
(ROOT/'assets/scripts/config/GeneratedLevelCatalog.ts').write_text('// Generated from configs/levels/registry.json. Edit the registry, then run levels:build.\nexport const LEVEL_CATALOG = '+json.dumps(catalog,ensure_ascii=False,indent=2)+';\n',encoding='utf-8')
write(bundle_dir('level-config')/'configs/levels.json',registry)
enabled=bundles()
for platform in ['web-mobile','bytedance-mini-game']:
 p=ROOT/'configs/build'/(platform+'.json');cfg=read(p)
 previous={b['name']:b for b in cfg['bundleConfigs']}
 cfg['bundleConfigs']=[{**previous.get(name,{}),'root':'db://'+b['path'].relative_to(ROOT).as_posix(),'name':name,'compressionType':'subpackage' if platform=='bytedance-mini-game' else 'merge_dep','isRemote':False,'priority':b['settings'].get('priority',1)} for name,b in sorted(enabled.items())]
 if 'animation' not in cfg['includeModules']:cfg['includeModules'].append('animation')
 if 'audio' not in cfg['includeModules']:cfg['includeModules'].append('audio')
 write(p,cfg)
print(f'Published {len(entries)} registered levels and {len(enabled)} metadata-defined bundles; retired demos remain removed.')
