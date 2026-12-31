"""Move all prop PNGs into one editor library; preserve authored sprites and pixels."""
from pathlib import Path
import copy,hashlib,json,os,shutil,uuid
R=Path(__file__).resolve().parents[1];TMP=R/'.tmp/shared-prop-library';ROOT=R/'assets/Props';CAT=R/'configs/assets/prop-catalog.json'
def read(p):return json.loads(p.read_text('utf-8'))
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf-8')
def rel(p):return p.relative_to(R).as_posix()
def backup(p):
    t=TMP/'before'/p.relative_to(R);t.parent.mkdir(parents=True,exist_ok=True)
    if not t.exists():shutil.copy2(p,t)
def dirs(p):
    p.mkdir(parents=True,exist_ok=True)
    for f in [p,*p.parents]:
        if f==R/'assets':break
        m=Path(str(f)+'.meta')
        if not m.exists():write(m,dict(ver='1.2.0',importer='directory',imported=True,uuid=str(uuid.uuid5(uuid.NAMESPACE_URL,'shared-prop-library/'+rel(f))),files=[],subMetas={},userData={}))
c=read(CAT)
if c.get('libraryRoot'):raise SystemExit('Shared prop library already centralized; use npm run props:check.')
backup(CAT);active=[a for a in c['assets'] if not a['retired']];moves=[];by_key={};by_frame={};absolute={}
for a in active:
    old=R/a['file'];new=ROOT/a['type']/(a['type']+'_'+a['id'].replace('-','')[:12]+'.png');assert old.exists() and not new.exists();assert hashlib.sha256(old.read_bytes()).hexdigest()==a['fileSHA256'];dirs(new.parent)
    source_bundle=a['bundle'];old_file=a['file'];old_key=a['assetKey'];new_key='props/'+a['type']+'/'+new.stem
    old.rename(new);old_meta=Path(str(old)+'.meta');new_meta=Path(str(new)+'.meta');old_meta.rename(new_meta);meta=read(new_meta)
    for sub in meta.get('subMetas',{}).values():
        if 'displayName' in sub:sub['displayName']=new.stem
    write(new_meta,meta)
    a.update(file=rel(new),assetKey=new_key,bundle=None,sourceBundle=source_bundle)
    a['aliases']=list(dict.fromkeys([*a['aliases'],old_file,f'assets/bundles/LevelPart/{source_bundle}/textures/{new_key}.png']))
    by_key[(a['level'],old_key)]=a;by_frame[a['spriteFrame']]=a;absolute[old_file]=rel(new);absolute[old_file+'.meta']=rel(new)+'.meta'
    moves.append(dict(id=a['id'],source=old_file,target=rel(new),oldAssetKey=old_key,assetKey=new_key))
prefixes={1:'warehouse',2:'restaurant',3:'livestream',4:'kitchen',6:'maternity'}
def level_for(p,d):
    name=rel(p)
    for lv,prefix in prefixes.items():
        if '/level-'+prefix+'/' in name or f'levels/level-{lv:03d}/' in name or name.endswith(f'chapter-{lv:02d}.json') or p.name.startswith(prefix+'-'):return lv
    return None
def rewrite(v,lv):
    if isinstance(v,str):return absolute.get(v,by_key.get((lv,v),{}).get('assetKey',v))
    if isinstance(v,list):return [rewrite(x,lv) for x in v]
    if not isinstance(v,dict):return v
    prior_key=v.get('assetKey');a=by_frame.get(v.get('spriteFrame')) if isinstance(v.get('spriteFrame'),str) else None
    a=a or by_key.get((lv,prior_key)) if isinstance(prior_key,str) else a
    out={rewrite(k,lv):rewrite(x,lv) for k,x in v.items()}
    if a:
        if 'assetKey' in out:out['assetKey']=a['assetKey']
        if 'file' in out:out['file']=a['file']
        if 'path' in out:
            base=R/'assets/bundles/LevelPart'/a['sourceBundle'];out['path']=os.path.relpath(R/a['file'],base).replace('\\','/')
            if not str(v['path']).endswith('.png'):out['path']=out['path'][:-4]
            if str(v['path']).startswith('assets/'):out['path']=a['file']
        if 'file' in out or 'path' in out:out['file']=a['file'];out['resourceLocation']='shared-prop-library'
    return out
for base in ['configs','docs/generated','assets/bundles/LevelPart']:
    for p in (R/base).rglob('*'):
        if p==CAT or p.suffix not in ('.json','.prefab'):continue
        before=read(p);after=rewrite(before,level_for(p,before))
        if after!=before:backup(p);write(p,after)
for row in c['instanceRecords']:
    a=by_frame.get(row['spriteFrame'])
    if a:row['assetKey']=a['assetKey']
c.update(version=2,libraryRoot=rel(ROOT),libraryLoading='Referenced sprite dependencies only; no loadDir of the full library.',runtimePacking='Scene references remain UUID-based. This source-folder migration does not create an all-props startup bundle.')
write(CAT,c)
for l in c['levels']:
    if l['retired']:continue
    pf=R/l['prefab'];data=read(pf)
    for o in data:
        if o.get('role')!='item':continue
        n=data[o['node']['__id__']];sp=next(data[x['__id__']] for x in n['_components'] if data[x['__id__']]['__type__']=='cc.Sprite');o['assetKey']=by_frame[sp['_spriteFrame']['__uuid__']]['assetKey']
    backup(pf);write(pf,data);digest=hashlib.sha256(pf.read_bytes()).hexdigest();prefix=prefixes[l['level']]
    for base in ['configs/art','configs/levels','docs/generated']:
        for p in (R/base).glob(prefix+'-*.json'):
            v=read(p)
            if isinstance(v,dict) and 'authorityPrefabSHA256' in v:v['authorityPrefabSHA256']=digest;write(p,v)
    textures=pf.parents[2]/'textures'
    for folder in sorted([p for p in textures.rglob('*') if p.is_dir()],key=lambda p:len(p.parts),reverse=True):
        if not any(folder.iterdir()):assert folder.resolve().is_relative_to(textures.resolve());folder.rmdir();Path(str(folder)+'.meta').unlink(missing_ok=True)
write(R/'docs/generated/shared-prop-library-migration.json',dict(root=rel(ROOT),files=len(active),types=len({a['type'] for a in active}),PNGBytesPreserved=True,spriteUUIDsPreserved=True,authoredLayoutPreserved=True,moves=moves))
print('Centralized',len(active),'PNG/meta pairs into',rel(ROOT))
