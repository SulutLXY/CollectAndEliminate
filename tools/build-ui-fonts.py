"""Build embedded static UI fonts; requires fonttools (or .tmp/font-libs)."""
from pathlib import Path
import sys,json,uuid,hashlib
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'.tmp/font-libs'))
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools import subset
from asset_locations import bundle_dir, feature_dir
DEST=feature_dir('ui-fonts')
DEST.mkdir(exist_ok=True)
def meta(p,importer,ver,files=[]):
    target=Path(str(p)+'.meta')
    if not target.exists():target.write_text(json.dumps({'ver':ver,'importer':importer,'imported':True,'uuid':str(uuid.uuid5(uuid.NAMESPACE_URL,p.relative_to(ROOT).as_posix())),'files':files,'subMetas':{},'userData':{}},indent=2)+'\n',encoding='utf-8')
meta(DEST,'directory','1.2.0')
text=''.join(p.read_text(encoding='utf-8-sig') for base in ['assets/scripts','configs'] for p in (ROOT/base).rglob('*') if p.suffix in ['.ts','.json'])
common=set()
for a in range(0xa1,0xf8):
    for b in range(0xa1,0xff):
        try:common.update(bytes([a,b]).decode('gb2312'))
        except UnicodeDecodeError:pass
chars=set(text)|common|set(chr(i) for i in range(32,127))|set('★☆×…—·“”‘’￥0123456789%/')
report=[]
for role,family,weight,name in [('body','NotoSansSC',400,'RelicUISans-Regular'),('title','NotoSerifSC',800,'RelicUISerif-ExtraBold')]:
    src=Path('C:/Windows/Fonts')/(family+'-VF.ttf');font=TTFont(src)
    # Body keeps common GB2312 coverage; display text needs only project words.
    # Both regenerate from current config/source when wording is expanded.
    coverage=chars if role=='body' else set(text)|set(chr(i) for i in range(32,127))|set('★☆×…—·“”‘’￥%/')
    cmap=font.getBestCmap();unicodes={ord(c) for c in coverage if ord(c) in cmap}
    options=subset.Options();options.name_IDs=['*'];options.name_legacy=True;options.name_languages=['*'];options.recalc_bounds=True
    sub=subset.Subsetter(options);sub.populate(unicodes=unicodes);sub.subset(font)
    font=instantiateVariableFont(font,{'wght':weight},inplace=True)
    for record in font['name'].names:
        if record.nameID in [1,2,3,4,6,16,17]:
            value={1:name,2:'Regular',3:name+'-1.0',4:name,6:name,16:name,17:'Regular'}[record.nameID]
            record.string=value.encode(record.getEncoding())
    target=DEST/(name+'.ttf');font.save(target);meta(target,'ttf-font','1.0.1',['.json',target.name])
    report.append({'role':role,'source':str(src),'sourceSHA256':hashlib.sha256(src.read_bytes()).hexdigest(),'family':family,'weight':weight,'font':target.relative_to(ROOT).as_posix(),'glyphCharacters':len(unicodes),'bytes':target.stat().st_size})
(ROOT/'docs/generated/font-review/font-build.json').write_text(json.dumps({'fonts':report,'coverage':'GB2312 + current project text + ASCII and UI symbols; rerun after adding rare characters','license':'SIL OFL 1.1; original license files are distributed beside the fonts'},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(report,ensure_ascii=False))
