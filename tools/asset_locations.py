"""Resolve physical asset roots from Creator metadata without changing loading settings."""
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[1]
def bundles():
    result={}
    for p in (ROOT/'assets/bundles').rglob('*.meta'):
        m=json.loads(p.read_text(encoding='utf-8'))
        if m.get('importer')=='directory' and m.get('userData',{}).get('isBundle'):
            name=m['userData'].get('bundleName') or p.stem
            if name in result: raise ValueError('Duplicate bundle '+name)
            result[name]={'name':name,'path':Path(str(p)[:-5]),'settings':m['userData']}
    return result
def bundle_dir(name): return bundles()[name]['path']
def prop_catalog():
    p=ROOT/'configs/assets/prop-catalog.json'
    return json.loads(p.read_text(encoding='utf-8'))['assets'] if p.exists() else []
def resolve_prop_asset(value):
    p=Path(str(value).replace('\\','/'))
    if not p.is_absolute():p=ROOT/p
    suffix='.meta' if p.name.endswith('.meta') else ''
    try:key=Path(str(p)[:-5] if suffix else str(p)).relative_to(ROOT).as_posix()
    except ValueError:return p
    row=next((a for a in prop_catalog() if key in [a['oldPath'],*a.get('aliases',[])]),None)
    if not row:return p
    if row['retired'] or not row.get('file'):raise ValueError('Retired level resource: '+key)
    return Path(str(ROOT/row['file'])+suffix)
def ui_texture_dir(page):return bundle_dir('MainUI')/'UI/textures'/page.removeprefix('ui-')
def ui_catalog():
    p=ROOT/'configs/ui/asset-catalog.json'
    return json.loads(p.read_text(encoding='utf-8'))['assets'] if p.exists() else []
def resolve_ui_asset(value):
    p=Path(str(value).replace('\\','/'))
    if not p.is_absolute():p=ROOT/p
    suffix='.meta' if p.name.endswith('.meta') else ''
    key=str(p)[:-5] if suffix else str(p)
    try:relative=Path(key).relative_to(ROOT).as_posix()
    except ValueError:return p
    row=next((r for r in ui_catalog() if relative in [r['legacy'],*r.get('aliases',[])]),None)
    if row:return Path(str(ROOT/row['asset'])+suffix)
    formats=ROOT/'configs/assets/image-formats.json'
    renamed=json.loads(formats.read_text(encoding='utf-8'))['backgrounds'].get(relative) if formats.exists() else None
    return Path(str(ROOT/renamed)+suffix) if renamed else p
def legacy_ui_texture(page,index):
    page=page.removeprefix('ui-');row=next((r for r in ui_catalog() if r.get('legacyId')==f'{page}:{index:03d}'),None)
    if row:return ROOT/row['asset']
    matches=list((bundle_dir('MainUI')/('ui-'+page)/'textures').rglob(f'{index:03d}_*.png'))
    if len(matches)!=1:raise ValueError(f'Missing UI texture {page}:{index:03d}')
    return matches[0]
def feature_dir(name):
    p=bundle_dir('MainUI')/name if name in ['ui-home','ui-common','ui-collection','ui-levels','ui-message','ui-signin','ui-subscribe','characters','ui-fonts'] else bundle_dir(name)
    if not p.is_dir(): raise ValueError('Missing feature directory '+str(p))
    return p
