"""Verify the single subset font, glyph coverage and authoring migration boundaries."""
from pathlib import Path
import copy,json,subprocess,sys
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'.tmp/font-libs'))
from fontTools.ttLib import TTFont
F=R/'assets/bundles/Main_UI/ui-fonts';report=json.loads((R/'docs/generated/font-review/font-build.json').read_text('utf8'));meta=json.loads((F/'noto-serif-sc.ttf.meta').read_text('utf8'));uid=meta['uuid'];font=TTFont(F/'noto-serif-sc.ttf');cmap=set(font.getBestCmap())
assert uid=='93f6ceeb-dac5-43dd-8903-178d05cba46a';assert 'fvar' not in font and font['OS/2'].usWeightClass==400
assert {p.name for p in F.glob('*.ttf')}=={'noto-serif-sc.ttf'}
assert (R/'sources/fonts/noto-serif-sc-full.ttf').exists();assert (F/'noto-serif-sc.ttf').stat().st_size<(R/'sources/fonts/noto-serif-sc-full.ttf').stat().st_size
requested=json.loads(subprocess.run(['node',str(R/'tools/collect-ui-font-characters.cjs')],check=True,cwd=R,capture_output=True,text=True,encoding='utf8').stdout)['codepoints'];source_cmap=set(TTFont(R/'sources/fonts/noto-serif-sc-full.ttf').getBestCmap());assert set(requested)&source_cmap<=cmap,'Font subset is stale: run npm run fonts:build'
counts={'system':0,'serif':0,'boldSerif':0};removed={'4f926bda-d33a-5f1d-98fe-6b68736912e3','c84e1ab9-99eb-5a91-8ff4-b32eccd0408b'}
for p in (R/'assets').rglob('*'):
    if p.suffix not in ('.prefab','.scene'):continue
    text=p.read_text('utf8');assert not any(x in text for x in removed),'Deleted font is still referenced: '+str(p)
    data=json.loads(text)
    for o in data:
        if o.get('__type__')!='cc.Label':continue
        if o.get('_font'):
            assert o['_font']['__uuid__']==uid and not o['_isSystemFontUsed'];counts['serif']+=1;counts['boldSerif']+=bool(o.get('_isBold'))
            assert all(ord(ch) in cmap for ch in o.get('_string','') if ch not in '\r\n\t'),'Authored serif label has a missing glyph'
        else:assert o['_isSystemFontUsed'] and o['_fontFamily']=='sans-serif';counts['system']+=1
    before=R/'.tmp/font-policy-migration'/p.relative_to(R)
    if before.exists():
        old=json.loads(before.read_text('utf8'));assert len(old)==len(data)
        for a,b in zip(old,data):
            aa=copy.deepcopy(a);bb=copy.deepcopy(b)
            if a.get('__type__') in ('cc.Label','cc.RichText'):
                for key in ['_font','_fontFamily','_isSystemFontUsed','_isBold']:aa.pop(key,None);bb.pop(key,None)
                if (a.get('_font') or {}).get('__uuid__')=='c84e1ab9-99eb-5a91-8ff4-b32eccd0408b':assert b['_font']['__uuid__']==uid and b['_isBold']
            assert aa==bb,'Non-font UI data changed: '+str(p)
result=dict(passed=True,counts=counts,glyphCharacters=len(cmap),bytes=(F/'noto-serif-sc.ttf').stat().st_size,sourceOutsideAssets=True,originalUUIDPreserved=True,UIContentAndLayoutPreserved=True,coverageFresh=True)
(R/'docs/generated/font-review/font-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n','utf8');print(json.dumps(result,ensure_ascii=False))
