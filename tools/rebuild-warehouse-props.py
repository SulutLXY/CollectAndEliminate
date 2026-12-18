"""Build the revised layered PSD and authored, aspect-preserving sprite placements."""
from pathlib import Path
import sys,json,math,hashlib
ROOT=Path(__file__).resolve().parents[1];sys.path.append(str(ROOT/'.tmp/ui_psd_libs'))
from PIL import Image,ImageDraw,ImageFont
import numpy as np,cv2
from psd_tools import PSDImage
from psd_tools.api.layers import Group,PixelLayer
OLD=ROOT/'outputs/拾遗司旧仓库_分层PSD_20261216';OUT=ROOT/'outputs/旧仓库_道具修订_20261217';OUT.mkdir(parents=True,exist_ok=True)
def write(p,data):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def trim(im):
 a=np.array(im.convert('RGBA'));mask=np.uint8(a[:,:,3]>12);count,labels,stats,_=cv2.connectedComponentsWithStats(mask)
 if count>1:
  component=1+np.argmax(stats[1:,cv2.CC_STAT_AREA]);keep=cv2.dilate(np.uint8(labels==component),np.ones((3,3),np.uint8))
  a[keep==0]=0
 im=Image.fromarray(a);return im.crop(im.getchannel('A').getbbox())
records=[r for r in json.loads((OLD/'图层坐标及资产来源.json').read_text(encoding='utf-8'))['layers'] if r['version']=='补全PNG']
masters={}
for r in records:
 key=r.get('assetKey')
 if key and key.startswith('props/'):
  p=OLD/'共享母版PNG'/(key.split('/')[-1]+'.png');masters[key]=Image.open(p).convert('RGBA')
for color,name in [('black','黑色记号笔'),('red','红色记号笔'),('green','绿色记号笔')]:
 im=trim(Image.open(OUT/'生成原图'/(color+'.png')))
 # One compact horizontal master for all orientations; only UNIFORM raster resizing.
 width=160;height=round(im.height*width/im.width);im=im.resize((width,height),Image.Resampling.LANCZOS)
 masters['props/'+name]=im
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',18)
pen_settings={
 '桌面后黑记号笔':(112,-8),'桌面前红记号笔':(132,14),'桌面前绿记号笔':(104,16),
 '桌下黑记号笔':(108,-12),'左地面红记号笔':(82,154),'右地面黑记号笔':(92,4),'桌前绿色记号笔':(96,172)}
psd=PSDImage.open(OLD/'拾遗司旧仓库_背景家具道具_双版本分层.psd')
scene=next(g for g in psd if g.name.startswith('90_'));scene.visible=True
for g in psd:
 if g.name.startswith('01_'):g.visible=False
master_group=Group.new(psd,'80_共享母版_隐藏_禁止拉伸');master_group.visible=False
master_names={}
for key,im in masters.items():
 name='母版::'+key;master_names[key]=name;PixelLayer.frompil(im,master_group,name=name)
 p=OUT/'共享母版PNG'/(key.split('/')[-1]+'.png');p.parent.mkdir(parents=True,exist_ok=True);im.save(p)
old_layers={l.name:l for l in scene.descendants() if not l.is_group()};instances={};changes=[]
for r in records:
 key=r.get('assetKey')
 if key not in masters:continue
 im=masters[key];x,y,w,h=[r[k] for k in ['x','y','width','height']];cx=x+w/2;cy=y+h/2;angle=0
 if key.endswith('记号笔'):
  length,angle=pen_settings[r['name']];nw=length;nh=im.height*length/im.width
 else:
  scale=min(w/im.width,h/im.height);nw=im.width*scale;nh=im.height*scale
 instances[r['name']]={'center':[cx,cy],'size':[nw,nh],'angle':angle,'assetKey':key,'sourceBox':[x,y,w,h]}
 raster=im.resize((max(1,round(nw)),max(1,round(nh))),Image.Resampling.LANCZOS)
 if angle:raster=raster.rotate(angle,Image.Resampling.BICUBIC,expand=True)
 left=round(cx-raster.width/2);top=round(cy-raster.height/2)
 layer=old_layers[r['name']];parent=layer.parent;index=parent.index(layer);parent.remove(layer)
 new=PixelLayer.frompil(raster,parent,name=r['name'],top=top,left=left);parent.remove(new);parent.insert(index,new)
 if angle or abs(w/h-im.width/im.height)>0.1:changes.append({'name':r['name'],'before':[w,h],'after':[nw,nh],'angle':angle,'assetKey':key})
for layer in psd.descendants():layer.name=layer.name
target=OUT/'旧仓库_记号笔及道具比例修正版.psd';psd.save(target)
check=PSDImage.open(target);preview=check.composite(ignore_preview=True).convert('RGB');preview.save(OUT/'修正版场景预览.png')
contact=Image.new('RGB',(1000,740),(51,54,58));d=ImageDraw.Draw(contact)
for i,(name,(length,angle)) in enumerate(pen_settings.items()):
 row=next(r for r in records if r['name']==name);im=masters[row['assetKey']];t=im.resize((round(length*2.4),round(im.height*length/im.width*2.4)),Image.Resampling.LANCZOS).rotate(angle,Image.Resampling.BICUBIC,expand=True)
 xx=25+(i%2)*500;yy=15+(i//2)*180;d.text((xx,yy),f'{name}  长{length}px  朝向{angle}°',font=font,fill=(245,229,197));contact.paste(t,(xx+40,yy+55),t)
contact.save(OUT/'七支记号笔_比例及朝向.png')
write(ROOT/'configs/art/warehouse-sprite-revision.json',{'version':'20261217-proportions-v2','sourcePSD':target.relative_to(ROOT).as_posix(),'masters':master_names,'instances':instances,'uniformScaleOnly':True})
write(OUT/'修订记录.json',{'sourcePSD':target.relative_to(ROOT).as_posix(),'markerInstances':7,'markerMasters':3,'correctedSharedPropInstances':len(instances),'changes':changes,'note':'笔身独立重绘；道具按母版自然宽高等比显示；朝向由节点旋转负责，未缩放整张地图。'})
print(json.dumps({'psd':str(target),'markers':7,'sharedPropsFixed':len(instances),'changedInstances':len(changes)},ensure_ascii=False))
