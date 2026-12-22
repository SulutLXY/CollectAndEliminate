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
def feature_dir(name):
    p=bundle_dir('MainUI')/name if name in ['ui-home','ui-common','ui-collection','ui-levels','ui-message','ui-signin','ui-subscribe','characters','ui-fonts'] else bundle_dir(name)
    if not p.is_dir(): raise ValueError('Missing feature directory '+str(p))
    return p
