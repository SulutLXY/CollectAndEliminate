"""Publish the authored native scene in the revised PSD without changing the prefab."""
from pathlib import Path
import sys,json
ROOT=Path(__file__).resolve().parents[1];sys.path.append(str(ROOT/'.tmp/ui_psd_libs'))
from PIL import Image,ImageDraw,ImageFont
from psd_tools import PSDImage
from psd_tools.api.layers import Group,PixelLayer

def read(p):return json.loads(p.read_text(encoding='utf-8'))
r=read(ROOT/'docs/generated/warehouse-import.json');path=ROOT/r['sourcePSD'];out=path.parent
prefab=read(ROOT/r['scenePrefab']);nodes={n['_name']:n for n in prefab if n.get('__type__')=='cc.Node'}
backup_path=out/'清理前场景布局备份.json'
if '--verify-restored-backup' in sys.argv and backup_path.exists():
 def verify(info):
  n=nodes[info['name']]
  for field,key in [('_lpos','position'),('_lscale','scale'),('_lrot','rotation'),('_euler','euler')]:
   assert all(abs(n[field][k]-v)<1e-6 for k,v in info[key].items()),(info['name'],field)
  size=next(prefab[c['__id__']]['_contentSize'] for c in n['_components'] if prefab[c['__id__']]['__type__']=='cc.UITransform')
  assert all(abs(size[k]-v)<1e-6 for k,v in info['size'].items()),info['name']
  assert [prefab[c['__id__']]['_name'] for c in n['_children']]==[c['name'] for c in info['children']]
  for child in info['children']:verify(child)
 verify(read(backup_path))
psd=PSDImage.open(path)
for group in list(psd):
 if group.name.startswith('91_'):psd.remove(group)
 else:group.visible=False
scene=Group.new(psd,'91_项目当前布局_原尺寸1254');scene.visible=True
assets={a['assetKey']:a for a in r['assets']};rows={row['name']:row for row in r['layers']}
ordered=[]
def walk(n):
 if n['_name'] in rows:ordered.append(rows[n['_name']])
 for c in n['_children']:walk(prefab[c['__id__']])
walk(prefab[prefab[0]['data']['__id__']])
def raster(row,factor=1):
 a=assets[row['assetKey']];im=Image.open(ROOT/'assets/bundles/LevelPart/level-warehouse'/(a['path']+'.png')).convert('RGBA')
 sx,sy,_=row['nodeScale']
 x,y,w,h=row['box'];im=im.resize((max(1,round(w*factor*abs(sx))),max(1,round(h*factor*abs(sy)))),Image.Resampling.LANCZOS)
 if sx<0:im=im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
 if sy<0:im=im.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
 return im.rotate(row['rotationDegrees'],Image.Resampling.BICUBIC,expand=True)
preview=Image.new('RGBA',(1254,1254))
for row in ordered:
 im=raster(row);x,y,w,h=row['box'];left=round(x+w/2-im.width/2);top=round(y+h/2-im.height/2)
 PixelLayer.frompil(im,scene,name=row['name'],left=left,top=top)
 preview.alpha_composite(im,(left,top))
for layer in psd.descendants():layer.name=layer.name
temporary=path.with_name(path.stem+'.writing.psd');psd.save(temporary);temporary.replace(path)
preview.convert('RGB').save(out/'修正版场景预览.png')
contact=Image.new('RGB',(1000,740),(51,54,58));draw=ImageDraw.Draw(contact);font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',18)
markers=[row for row in ordered if row['kind']=='marker']
for i,row in enumerate(markers):
 im=raster(row,2.4);x=25+(i%2)*500;y=15+(i//2)*180
 draw.text((x,y),f"{row['name']} 长{row['box'][2]:.0f}px {row['rotationDegrees']:g}°"+(' 镜像' if row['nodeScale'][0]<0 else ''),font=font,fill=(245,229,197))
 contact.paste(im,(x+40,y+55),im)
contact.save(out/'七支记号笔_比例及朝向.png')
(out/'当前布局与记号笔配置.json').write_text(json.dumps({'nativeSize':[1254,1254],'instances':len(ordered),'markers':markers,'layoutAuthority':r['scenePrefab']},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('PSD synchronized from current authored prefab; markers:',len(markers))
