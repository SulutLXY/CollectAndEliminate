"""Read the latest user-edited car PSD without modifying it."""
from pathlib import Path
import collections,hashlib,json,sys
R=Path(__file__).resolve().parents[1];sys.path.append(str(R/'.tmp/ui_psd_libs'))
from psd_tools import PSDImage
O=R/'outputs/Level005_雨夜车厢_双图切图';source=O/'Level005_雨夜车厢_2000分层切图.psd';p=PSDImage.open(source)
rows=[]
def walk(l,path=(),active=True):
    active=active and l.visible
    if l.is_group():
        for child in l:walk(child,(*path,l.name),active)
    else:rows.append(dict(name=l.name,groups=list(path),active=active,bounds=list(l.bbox),kind=l.kind,opacity=l.opacity,blend=str(l.blend_mode)))
for layer in p:walk(layer)
record=dict(source=source.relative_to(R).as_posix(),sourceSHA256=hashlib.sha256(source.read_bytes()).hexdigest(),canvas=list(p.size),top=[dict(name=l.name,visible=l.visible,kind=l.kind,bounds=list(l.bbox)) for l in p],rows=rows)
(O/'用户修改后PSD检查.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
p.composite(ignore_preview=True).convert('RGB').save(O/'用户修改后PSD预览.png')
print(json.dumps(dict(canvas=list(p.size),sha256=record['sourceSHA256'],top=record['top'],activeStock=dict(collections.Counter(r['groups'][-1] for r in rows if r['active'] and any(x.startswith('20_') for x in r['groups']))),active=[r for r in rows if r['active'] and r['kind']!='pixel']),ensure_ascii=True),flush=True)
