"""Move UI textures to one English-named tree, preserving pixels and asset UUIDs."""
from pathlib import Path
import json,re,hashlib,uuid,shutil,sys,csv
ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'assets/bundles/Main_UI'
CATALOG=ROOT/'configs/ui/asset-catalog.json'
BACK=ROOT/'.tmp/ui-texture-organization-before'
PAGES=['home','collection','levels','message','signin','subscribe','settings','settlement']
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def role(group,name,page):
 if group.endswith('-background'):return 'bg','warehouse_wall' if page=='levels' else 'warehouse'
 if group=='home-characters':return {'player_shadow':('fx','player_shadow'),'bull_mover':('character','ghost_mover'),'player_full':('character','player'),'player_avatar':('portrait','player')}[name]
 if group=='home-illustrations':
  if page=='home':return 'icon',{'level_badge':'settings','coin':'coin'}.get(name,name)
  return 'illustration',{'collection_box':'keepsakes_box','signin_gift':'reward_gift','subscribe_letter':'ghost_letter','message_lunchbox':'lunchbox_notice'}[name]
 if group=='relics':return 'icon',name
 if group=='paper-panels':return 'panel','paper'
 if group=='cards':
  return ('fx','today_frame') if name=='signin_today_card' else ('panel','reward_backing') if name=='reward_icon_backing' else ('card',{'relic_card':'relic','level_card':'unlocked','locked_level_card':'locked','signin_card':'daily','signin_day7_card':'day_seven','subscription_card':'reward'}[name])
 if group=='controls-a':return {
  'info_strip':('panel','status'),'info_dividers':('line','status_dividers'),'name_underline':('line','name_underline'),
  'stage_banner':('panel','stage_title'),'start_brush':('btn','start'),'navigation_bar':('panel','navigation'),
  'navigation_top_line':('line','navigation_top'),'navigation_dividers':('line','navigation_dividers'),
  'dialog_header':('panel','header'),'primary_button':('btn','primary' if page=='message' else 'claim'),
  'secondary_button':('btn','secondary'),'collection_navigation_bar':('panel','navigation')}[name]
 if group=='controls-b':return {
  'progress_track':('bar','progress_track'),'progress_fill':('bar','progress_fill'),'tab_selected':('tab','selected'),
  'tab_unselected':('tab','unselected'),'tab_underline':('line','tab_underline'),'previous_button':('btn','previous'),
  'next_button':('btn','next'),'level_red_label':('panel','label_unlocked'),'level_gray_label':('panel','label_locked'),
  'levels_header':('panel','title'),'subscription_note_strip':('panel','note'),'signin_day_label':('panel','day_label')}[name]
 if group=='small-icons':return ('panel','today_tag') if name=='today_tag' else ('icon',{'back_arrow':'back','lock':'locked','close_cross':'close','reward_coins':'reward_coins','signin_check':'claimed','collection_check':'collected','hint_ticket':'hint_ticket','help':'help'}[name])
 raise ValueError((group,name,page))
FOLDERS={'bg':'backgrounds','btn':'buttons','icon':'icons','panel':'panels','card':'cards','tab':'tabs','bar':'bars','line':'decorations','fx':'effects','character':'characters','portrait':'portraits','illustration':'illustrations','overlay':'overlays','toggle':'toggles'}
def plan():
 rows=[]
 def add(p,kind,description):
  if p.parent.parent.parent.name=='ui-subscribe' and description in ('reward','reward_backing'):
   reward='coins' if p.name.startswith(('008_','009_')) else 'hint_ticket'
   description=reward if description=='reward' else reward+'_backing'
  page=p.relative_to(BASE).parts[0].removeprefix('ui-');m=read(Path(str(p)+'.meta'));name=f'{kind}_{page}_{description}.png'
  target=BASE/'UI/textures'/page/FOLDERS[kind]/name
  assert re.fullmatch(r'[a-z][a-z0-9]*(?:_[a-z0-9]+)*\.png',name),name
  index=re.match(r'(\d{3})_',p.name)
  rows.append({'page':page,'type':kind,'role':description,'legacyId':page+':'+index[1] if index else None,'legacy':p.relative_to(ROOT).as_posix(),'asset':target.relative_to(ROOT).as_posix(),'path':target.relative_to(BASE).as_posix(),'uuid':m['uuid'],'sha256':sha(p),'sourceMetaHash':sha(Path(str(p)+'.meta'))})
 for g in read(ROOT/'outputs/UI_主页关联页面重绘_v3/manifest.json')['groups']:
  for cell in g['cells']:
   for t in cell['targets']:
    p=ROOT/t['asset'];page=p.relative_to(BASE).parts[0].removeprefix('ui-');kind,description=role(g['name'],cell['name'],page);add(p,kind,description)
 for p in (BASE/'ui-settings/textures').rglob('*.png'):
  n=p.stem
  if n=='fullscreen_scrim':kind,desc='overlay','dim'
  elif n.startswith('button_'):kind,desc='btn',n.removeprefix('button_').removesuffix('_blank')
  elif n.startswith('icon_'):kind,desc='icon',{'icon_continue_play':'continue','icon_settings_gear':'gear'}.get(n,n.removeprefix('icon_'))
  elif n.startswith('toggle_'):
   kind,desc='toggle',n.removeprefix('toggle_');desc=desc.replace('music_knob','music_on_knob').replace('sound_knob','sound_on_knob')
  else:kind,desc='panel',n.removeprefix('settings_').removesuffix('_blank')
  add(p,kind,desc)
 for p in (BASE/'ui-settlement/textures').rglob('*.png'):
  n=p.stem;state=p.parent.name
  if n.startswith('button_'):kind,desc='btn',state+'_'+n.removeprefix('button_').removesuffix('_blank')
  elif n.startswith('hero_'):kind,desc='character',state+'_player'
  elif n.startswith('glow_'):kind,desc='fx',state+'_glow'
  elif n.startswith('star_'):kind,desc='icon',state+'_star_'+n[-1:].zfill(2)
  elif n.startswith('time_rule_'):kind,desc='line','time_'+('left' if n.endswith('0') else 'right')
  else:kind,desc={'coin_reward':('icon','reward_coin'),'failure_reason_tag':('panel','failure_reason'),'reward_panel_blank':('panel','reward'),'stage_banner':('panel','stage_title'),'result_banner_success':('panel','result_title')}[n]
  add(p,kind,desc)
 expected={p.resolve() for page in PAGES for p in (BASE/('ui-'+page)/'textures').rglob('*.png')}
 assert expected=={(ROOT/r['legacy']).resolve() for r in rows}
 assert len(rows)==len({r['asset'] for r in rows})==len({r['uuid'] for r in rows})==126
 return sorted(rows,key=lambda r:r['asset'])
def folder(p):
 assert p.resolve().is_relative_to((BASE/'UI').resolve()),p
 p.mkdir(parents=True,exist_ok=True)
 for d in [p,*p.parents]:
  if d==BASE:break
  meta=Path(str(d)+'.meta')
  if not meta.exists():write(meta,{'ver':'1.2.0','importer':'directory','imported':True,'uuid':str(uuid.uuid5(uuid.UUID('c14a37f3-366d-44b4-b37a-310896de4fb1'),d.relative_to(ROOT).as_posix())),'files':[],'subMetas':{},'userData':{}})
def replace_strings(value,mapping):
 if isinstance(value,str):return mapping.get(value.replace('\\','/'),value)
 if isinstance(value,list):return [replace_strings(v,mapping) for v in value]
 if isinstance(value,dict):return {k:replace_strings(v,mapping) for k,v in value.items()}
 return value
def apply(rows):
 mapping={r['legacy']:r['asset'] for r in rows}
 BACK.mkdir(parents=True,exist_ok=True)
 # Preflight every source/target before the first move; never touch other bundles.
 for r in rows:
  p=ROOT/r['legacy'];q=ROOT/r['asset']
  assert p.resolve().is_relative_to(BASE.resolve()) and q.resolve().is_relative_to((BASE/'UI/textures').resolve())
  assert p.exists() and Path(str(p)+'.meta').exists() and not q.exists(),(p,q)
  assert sha(p)==r['sha256'] and sha(Path(str(p)+'.meta'))==r['sourceMetaHash'],p
 for r in rows:
  p=ROOT/r['legacy'];q=ROOT/r['asset'];folder(q.parent)
  b=BACK/r['legacy'];b.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,b);shutil.copy2(Path(str(p)+'.meta'),Path(str(b)+'.meta'))
  p.rename(q);Path(str(p)+'.meta').rename(Path(str(q)+'.meta'))
  m=read(Path(str(q)+'.meta'))
  for sub in m.get('subMetas',{}).values():sub['displayName']=q.stem
  write(Path(str(q)+'.meta'),m)
  assert sha(q)==r['sha256'] and m['uuid']==r['uuid']
 write(CATALOG,{'version':1,'bundle':'MainUI','textureRoot':'UI/textures','naming':'<type>_<page>_<content>[_<state>].png','assets':rows})
 byLegacy={r['legacy']:r for r in rows}
 for page in PAGES:
  for p in (BASE/('ui-'+page)/'configs').glob('*-layout.json'):
   value=read(p)
   for layer in value.get('layers',[]):
    if not layer.get('path'):continue
    old=(BASE/('ui-'+page)/(layer['path']+'.png')).relative_to(ROOT).as_posix()
    if old in byLegacy:layer['path']=byLegacy[old]['path'].removesuffix('.png')
   value['assetRoot']='MainUI';write(p,value)
 # Latest art delivery manifests must keep pointing at the renamed runtime files.
 sources=[ROOT/'outputs/UI_主页关联页面重绘_v3',ROOT/'outputs/UI_结算重绘图集_v2']
 for source in sources:
  for p in source.rglob('*.json'):
   old=read(p);new=replace_strings(old,mapping)
   if new!=old:write(p,new)
 # Keep metadata verification compatible with valid editor nine-slice edits.
 import runpy
 art=runpy.run_path(str(ROOT/'tools/redraw-home-ui-atlases.py'))
 p=sources[0]/'manifest.json';data=read(p)
 for g in data['groups']:
  for c in g['cells']:
   for t in c['targets']:
    t['metaHashStable']=art['meta_fingerprint'](read(Path(str(ROOT/t['asset'])+'.meta')),t.get('created',False))
 write(p,data)
 # Remove only empty legacy texture folders and their directory metadata.
 for page in PAGES:
  top=BASE/('ui-'+page)/'textures'
  for d in sorted([top,*[p for p in top.rglob('*') if p.is_dir()]],key=lambda p:len(p.parts),reverse=True):
   assert d.resolve().is_relative_to(top.resolve())
   if not d.exists() or any(d.iterdir()):continue
   d.rmdir();Path(str(d)+'.meta').unlink(missing_ok=True)
 report=ROOT/'docs/generated/ui-texture-organization.json';write(report,{'count':len(rows),'pixelDataUnchanged':True,'uuidPreserved':True,'pages':PAGES,'assets':rows,'backup':BACK.relative_to(ROOT).as_posix()})
 csvpath=ROOT/'docs/generated/ui-texture-organization.csv'
 with csvpath.open('w',encoding='utf-8-sig',newline='') as f:
  writer=csv.DictWriter(f,fieldnames=['page','type','role','legacy','asset','uuid']);writer.writeheader();writer.writerows({k:r[k] for k in writer.fieldnames} for r in rows)
 print('Moved',len(rows),'UI textures; pixels, UUIDs, borders and sampling settings preserved.')
if __name__=='__main__':
 if CATALOG.exists():raise SystemExit('Catalog already exists; organization is complete. Use the catalog for future imports.')
 rows=plan()
 if '--apply' in sys.argv:apply(rows)
 else:
  for r in rows:print(r['legacy'],'->',r['asset'])
