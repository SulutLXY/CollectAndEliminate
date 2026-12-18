"""PSD export partitions functional UI artwork and tomb scene artwork at source."""
from pathlib import Path
import json,hashlib,runpy,sys
import numpy as np,cv2
ROOT=Path(__file__).resolve().parents[1]
exec(compile((ROOT/'tools/import-ui-psd.py').read_text(encoding='utf-8').split('\nPAGES=')[0],str(ROOT/'tools/import-ui-psd.py'),'exec'))
source=ROOT/'outputs/UI_古墓寻物_双状态_20261209/古墓寻物_玩法与对话_双状态.psd';psd=PSDImage.open(source)
ui=ROOT/'assets/bundles/ui-gameplay';scene=ROOT/'assets/bundles/level-tomb';rows=[];uirows=[];items=[];sx=750/psd.width;sy=1668/psd.height
for group in psd:
 if not group.is_group() or group.name.startswith(('00_','13_')):continue
 group.visible=True
 for layer in group:
  if layer.is_group():continue
  name=layer.name;kind=next((value for prefix,value in {'铜镜':'mirror','玉佩':'jade','铜鼎':'tripod','竹简':'scroll','布袋':'bag','铜钱':'coin'}.items() if name.startswith(prefix+'_')),None) if group.name.startswith(('05_','06_')) else None
  category='dialogue' if group.name.startswith('90_') else 'items' if kind else 'scene' if group.name[:2] in ['01','02','03','04','05','06'] else 'hud'
  target=ui if category in ['hud','dialogue'] else scene;path=target/'textures'/category/(name+'.png');dirs(path.parent)
  im=layer.composite(viewport=layer.bbox,force=True).convert('RGBA');assert im.getchannel('A').getbbox();im=im.resize((max(1,round(im.width*sx)),max(1,round(im.height*sy))),Image.Resampling.LANCZOS);im.quantize(colors=256,method=Image.Quantize.FASTOCTREE).save(path,optimize=True)
  old=Path(str(path)+'.meta');existing=json.loads(old.read_text(encoding='utf-8'))['uuid'] if old.exists() else None;frame=image_meta(path,im.size)
  if existing and frame.split('@')[0]!=existing:
   updated=old.read_text(encoding='utf-8').replace(frame.split('@')[0],existing);old.write_text(updated,encoding='utf-8');frame=existing+'@f9941'
  box=[round(layer.left*sx,3),round(layer.top*sy,3),round(layer.width*sx,3),round(layer.height*sy,3)];row={'name':name,'category':category,'box':box,'spriteFrame':frame,'path':path.relative_to(target).with_suffix('').as_posix()}
  (uirows if target==ui else rows).append(row)
  if kind:
   contours,_=cv2.findContours(np.uint8(np.array(im.getchannel('A'))>90),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
   polygons=[[{'x':round(box[0]+float(x)*box[2]/im.width,2),'y':round(box[1]+float(y)*box[3]/im.height,2)} for x,y in cv2.approxPolyDP(c,1.2,True).reshape(-1,2)] for c in contours if cv2.contourArea(c)>15]
   items.append({'id':name,'kind':kind,'x':box[0]+box[2]/2,'y':box[1]+box[3]/2,'scale':1,'angle':0,'order':len(rows),'hitPolygons':polygons,'box':box})
orders=[{'id':kind+'-all','kind':kind,'required':sum(i['kind']==kind for i in items)} for kind in ['mirror','jade','scroll','coin','bag','tripod']]
for path,data in [(ROOT/'configs/art/gameplay-ui-layers.json',{'layers':uirows}),(ROOT/'configs/art/tomb-stage.json',{'sourcePSD':source.relative_to(ROOT).as_posix(),'sourceSHA256':hashlib.sha256(source.read_bytes()).hexdigest(),'designSize':[750,1668],'layers':rows,'items':items,'orders':orders})]:write(path,data)
runpy.run_path(str(ROOT/'tools/build-level-structure.py'),run_name='__main__')
