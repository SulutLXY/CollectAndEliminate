"""Subset the original Noto Serif SC; body text uses the platform system font."""
from pathlib import Path
import hashlib,json,shutil,subprocess,sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'.tmp/font-libs'))
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools import subset
from asset_locations import feature_dir
DEST=feature_dir('ui-fonts');target=DEST/'noto-serif-sc.ttf';source=ROOT/'sources/fonts/noto-serif-sc-full.ttf'
source.parent.mkdir(parents=True,exist_ok=True)
if not source.exists():
    assert target.stat().st_size>10*1024*1024,'Original full font is required before the first subset build.'
    shutil.copy2(target,source)
    license=DEST/'OFL-NotoSerifSC.txt'
    if license.exists():shutil.copy2(license,source.parent/license.name)
coverage=json.loads(subprocess.run(['node',str(ROOT/'tools/collect-ui-font-characters.cjs')],cwd=ROOT,check=True,capture_output=True,text=True,encoding='utf8').stdout)
font=TTFont(source);original_cmap=font.getBestCmap();requested=set(coverage['codepoints']);supported=requested&set(original_cmap);missing=requested-set(original_cmap)
# Use one regular face plus Label.isBold, rather than a second bold font file.
if 'fvar' in font:font=instantiateVariableFont(font,{'wght':400},inplace=True)
options=subset.Options();options.name_IDs=['*'];options.name_legacy=True;options.name_languages=['*'];options.recalc_bounds=True
sub=subset.Subsetter(options);sub.populate(unicodes=supported);sub.subset(font)
for record in font['name'].names:
    if record.nameID in [1,2,3,4,6,16,17]:
        value={1:'Noto Serif SC',2:'Regular',3:'NotoSerifSC-ProjectSubset',4:'Noto Serif SC Regular',6:'NotoSerifSC-Regular',16:'Noto Serif SC',17:'Regular'}[record.nameID]
        record.string=value.encode(record.getEncoding())
font.save(target)
reopened=TTFont(target);assert 'fvar' not in reopened and reopened['OS/2'].usWeightClass==400;assert supported<=set(reopened.getBestCmap())
out=ROOT/'docs/generated/font-review';out.mkdir(parents=True,exist_ok=True)
report=dict(fonts=[dict(role='title',source=source.relative_to(ROOT).as_posix(),sourceSHA256=hashlib.sha256(source.read_bytes()).hexdigest(),font=target.relative_to(ROOT).as_posix(),uuid=json.loads(Path(str(target)+'.meta').read_text('utf8'))['uuid'],family='Noto Serif SC',weight=400,labelBold=True,glyphCharacters=len(reopened.getBestCmap()),bytes=target.stat().st_size,sourceBytes=source.stat().st_size)],body=dict(system=True,family='sans-serif',embeddedAsset=None),coverage=coverage['note'],requiredCodepoints=sorted(supported),unsupportedCodepoints=sorted(missing),unsupportedCharacters=''.join(chr(x) for x in sorted(missing)),sources=coverage['sources'],license='Original OFL retained beside runtime subset and outside-assets font source.')
(out/'font-build.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n','utf8')
print(json.dumps(dict(font=report['fonts'][0],requested=len(requested),unsupported=report['unsupportedCharacters']),ensure_ascii=False))
