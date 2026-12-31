"""One-time authoring migration: preserve UI geometry, text and event bindings."""
from pathlib import Path
import json,shutil
R=Path(__file__).resolve().parents[1];F=R/'assets/bundles/Main_UI/ui-fonts';B=R/'.tmp/font-policy-migration';B.mkdir(parents=True,exist_ok=True)
def read(p):return json.loads(p.read_text('utf8'))
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf8')
def backup(p):
    t=B/p.relative_to(R);t.parent.mkdir(parents=True,exist_ok=True)
    if not t.exists():shutil.copy2(p,t)
ids={}
for name in ['RelicUISans-Regular','RelicUISerif-ExtraBold','noto-serif-sc']:
    m=F/(name+'.ttf.meta')
    if m.exists():ids[name]=read(m)['uuid']
ids.setdefault('RelicUISans-Regular','4f926bda-d33a-5f1d-98fe-6b68736912e3');ids.setdefault('RelicUISerif-ExtraBold','c84e1ab9-99eb-5a91-8ff4-b32eccd0408b')
changed=[];counts=dict(system=0,serifBold=0,existingSerif=0)
for p in (R/'assets').rglob('*'):
    if p.suffix not in ('.prefab','.scene'):continue
    data=read(p);before=json.dumps(data,ensure_ascii=False);names=[]
    for o in data:
        if o.get('__type__') not in ('cc.Label','cc.RichText'):continue
        uid=(o.get('_font') or {}).get('__uuid__')
        if uid==ids['RelicUISans-Regular']:
            o.update(_font=None,_fontFamily='sans-serif',_isSystemFontUsed=True);counts['system']+=1;names.append(dict(node=data[o['node']['__id__']]['_name'],role='system'))
        elif uid==ids['RelicUISerif-ExtraBold']:
            o.update(_font={'__uuid__':ids['noto-serif-sc'],'__expectedType__':'cc.Font'},_fontFamily='',_isSystemFontUsed=False,_isBold=True);counts['serifBold']+=1;names.append(dict(node=data[o['node']['__id__']]['_name'],role='serif-bold'))
        elif uid==ids['noto-serif-sc']:counts['existingSerif']+=1
    if json.dumps(data,ensure_ascii=False)!=before:backup(p);write(p,data);changed.append(dict(prefab=p.relative_to(R).as_posix(),labels=names))
conf=R/'configs/ui/typography.json';backup(conf);settings=read(conf);settings['version']=2;settings['fonts']={'body':{'system':True,'family':'sans-serif'},'title':{'asset':'ui-fonts/noto-serif-sc','bold':True,'sourceWeight':400}};write(conf,settings)
for name in ['RelicUISans-Regular','RelicUISerif-ExtraBold']:
    for p in [F/(name+'.ttf'),F/(name+'.ttf.meta')]:
        if p.exists():backup(p);p.unlink()
out=R/'docs/generated/font-review/font-policy-migration.json';old=read(out) if out.exists() else {};write(out,dict(counts=counts if changed else old.get('counts',counts),changed=changed or old.get('changed',[]),removed=['RelicUISans-Regular.ttf','RelicUISerif-ExtraBold.ttf'],preserved='Node hierarchy, geometry, text content, actions and the original Noto UUID.'))
print(json.dumps(dict(counts=counts,changedPrefabs=len(changed)),ensure_ascii=False))
