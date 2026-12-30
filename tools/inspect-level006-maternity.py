"""Inventory the supplied layered PSD before importing level six."""
from pathlib import Path
import hashlib,json,sys
R=Path(__file__).resolve().parents[1];sys.path.append(str(R/'.tmp/ui_psd_libs'))
from psd_tools import PSDImage
SOURCE=Path('D:/AppData/WeixinSave/xwechat_files/wxid_ms7vi7fri1g321_9354/msg/file/2026-12/拾遗司_产科失物招领_道具独立拆层01.psd')
O=R/'outputs/Level006_产科失物招领_PSD导入';O.mkdir(exist_ok=True)
psd=PSDImage.open(SOURCE);rows=[]
def walk(parent,path=(),active=True):
    for ordinal,layer in enumerate(parent):
        ident=path+(ordinal,);live=active and layer.visible
        rows.append(dict(path=list(ident),name=layer.name,kind=layer.kind,group=layer.is_group(),visible=layer.visible,effectiveVisible=live,opacity=layer.opacity,bbox=list(layer.bbox),size=list(layer.size)))
        if layer.is_group():walk(layer,ident,live)
walk(psd)
report=dict(sourcePSD=str(SOURCE),sourceSHA256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),canvas=list(psd.size),layers=rows)
(O/'原PSD图层检查.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
psd.composite(ignore_preview=True).convert('RGB').save(O/'原PSD合成预览.png')
print(json.dumps(dict(canvas=report['canvas'],layers=len(rows),sourceSHA256=report['sourceSHA256'],inventory='原PSD图层检查.json',preview='原PSD合成预览.png'),ensure_ascii=False),flush=True)
