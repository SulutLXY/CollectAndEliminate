"""A style is one texture/SpriteFrame; scene nodes contain placement only."""
from pathlib import Path
import ast,json,hashlib,math,sys
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1]
exec(compile((ROOT/'tools/import-ui-psd.py').read_text(encoding='utf-8').split('\nPAGES=')[0],str(ROOT/'tools/import-ui-psd.py'),'exec'))
out=ROOT/'outputs/宿舍场景_分层PSD_20261215';bundle=ROOT/'assets/bundles/level-dorm';dirs(bundle)
source=out/'宿舍场景_保真拆分及补全_双版本.psd'
old_path=ROOT/'docs/generated/dorm-asset-manifest.json';old=json.loads(old_path.read_text(encoding='utf-8'))
previous={bundle/(r['path']+'.png') for rows in old['variants'].values() for r in rows if 'path' in r}
masters={};placements={};used=set();S=750/1254
def trim(im):
 a=np.array(im);a[a[:,:,3]<8]=0;im=Image.fromarray(a);return im.crop(im.getchannel('A').getbbox())
def cells(file,cols,rows):
 im=Image.open(out/'补绘原始素材'/file).convert('RGBA')
 return [trim(im.crop((round((i%cols)*im.width/cols),round((i//cols)*im.height/rows),round((i%cols+1)*im.width/cols),round((i//cols+1)*im.height/rows)))) for i in range(cols*rows)]
props=cells('props.png',5,6);furniture=cells('furniture.png',3,3)
names=['帆布鞋','运动鞋','条纹拖鞋','条纹袜','灰色卫衣','泡面杯','能量饮料','蓝书','紫书','黄书','篮球','蓝背包','卡其背包','头戴耳机','黑手柄','灰手柄','键盘','泡面碗','手电筒','哑铃','水壶','搪瓷杯','钱包','闹钟','收纳筐','封口包裹','开口纸箱','卷毛巾','酒红大衣','整鱼']
fnames=['上下铺床架','床帘','金属衣柜','书桌','椅子','木桌','方凳','金属行李箱','储物箱']
tree=ast.parse((out/'build_dorm.py').read_text(encoding='utf-8'))
for n in ast.walk(tree):
 if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='DATA' for t in n.targets):
  for rows in ast.literal_eval(n.value).values():
   for name,index,*box in rows:placements[name]='props/'+names[index]
 if isinstance(n,ast.For) and isinstance(n.target,ast.Tuple) and [x.id for x in n.target.elts if isinstance(x,ast.Name)]==['name','i','box']:
  for name,index,box in ast.literal_eval(n.iter):placements[name]='furniture/'+fnames[index]
placements['床铺挂帘_独立布面']='furniture/床帘'
for i,name in enumerate(names):masters['props/'+name]=props[i]
for i,name in enumerate(fnames):masters['furniture/'+name]=furniture[i]
layout=json.loads((out/'图层坐标及来源.json').read_text(encoding='utf-8'))
for r in layout['layers']:
 if r['name'] not in placements:
  key=('backgrounds/' if r['group'].startswith('01_') else 'unique/')+r['name'];placements[r['name']]=key;masters[key]=Image.open(out/r['file']).convert('RGBA')
masters['reference/原图整张对照']=Image.open(out/'原始参考.png').convert('RGBA')
# Store each master at the largest size required by any of its instances.
needed={}
for r in layout['layers']:
 key=placements[r['name']];im=masters[key];factor=max(r['width']*S/im.width,r['height']*S/im.height)
 needed[key]=max(needed.get(key,0),factor)
needed['reference/原图整张对照']=S
assets={}
for key in sorted(needed):
 im=masters[key];factor=needed[key]
 if key.startswith('backgrounds/'):factor/=2
 size=(max(1,math.ceil(im.width*factor)),max(1,math.ceil(im.height*factor)));im=im.resize(size,Image.Resampling.LANCZOS)
 p=bundle/'textures/shared'/(key+'.png');dirs(p.parent)
 if key.startswith(('backgrounds/','reference/')):im.convert('RGB').quantize(colors=256,method=Image.Quantize.MEDIANCUT).save(p,optimize=True)
 else:
  pixels=np.array(im);pixels[:,:,3]=np.where(pixels[:,:,3]>=240,255,pixels[:,:,3]);pixels[pixels[:,:,3]<10]=0;im=Image.fromarray(pixels)
  alpha=im.getchannel('A');im=im.quantize(colors=256,method=Image.Quantize.FASTOCTREE).convert('RGBA');im.putalpha(alpha)
  im.save(p,optimize=True,compress_level=9)
 frame=image_meta(p,im.size)
 metadata=Path(str(p)+'.meta');data=json.loads(metadata.read_text(encoding='utf-8'));data['subMetas']['f9941']['userData']['packable']=False
 data['subMetas']['6c48a']['userData']['mipfilter']='linear';write(metadata,data)
 used.add(p)
 assets[key]={'assetKey':key,'path':p.relative_to(bundle).with_suffix('').as_posix(),'spriteFrame':frame,'textureSize':list(im.size),'instances':[]}
def sprite(p,parent,name,box,frame):
 x,y,w,h=box;p.sprite(name,parent,[x+375-627,y+834-627,w,h],frame)
 return p.data[parent]['_children'][-1]['__id__']
def scene_binding(p,n,name,key):
 script=ROOT/'assets/scripts/levels/ChapterBinding.ts';u=meta(script,'typescript','4.0.24');h=u.replace('-','');b='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/'
 compressed=h[:5]+''.join(b[int(h[i:i+3],16)>>6]+b[int(h[i:i+3],16)&63] for i in range(5,32,3))
 role='item' if key.startswith('props/') else 'background' if key.startswith('backgrounds/') else 'decor'
 identifier='dorm-'+uid('dorm-instance/'+name)[:12];p.component(n,{'__type__':compressed,'id':identifier,'assetKey':key,'role':role});return identifier
catalog={'id':'worker-dorm','title':'打工宿舍','sourcePSD':source.relative_to(ROOT).as_posix(),'sourceSHA256':hashlib.sha256(source.read_bytes()).hexdigest(),'sourceSize':[1254,1254],'displayRect':[0,300,750,750],'scale':S,'variants':{}}
for variant in ['original','complete']:
 scene=Prefab('DormSceneOriginal' if variant=='original' else 'DormSceneComplete');scene.data[2]['_contentSize']={'__type__':'cc.Size','width':1254,'height':1254}
 records=layout['layers'] if variant=='complete' else [{'name':'原图整张对照','x':0,'y':0,'width':1254,'height':1254,'group':'reference'}]
 entries=[]
 for r in records:
  name=r['name'];key=placements[name] if variant=='complete' else 'reference/原图整张对照';asset=assets[key]
  box=[r[k] for k in ['x','y','width','height']];x,y,w,h=box
  entry={'name':name,'group':r['group'],'box':box,'selectable':key.startswith('props/'),**{k:asset[k] for k in ['assetKey','path','spriteFrame','textureSize']}}
  if entry['selectable']:
   im=masters[key];mask=np.uint8(np.array(im.getchannel('A'))>90);contours,_=cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
   entry['polygons']=[[{'x':round(x+float(px)*w/im.width,2),'y':round(y+float(py)*h/im.height,2)} for px,py in cv2.approxPolyDP(c,1.5,True).reshape(-1,2)] for c in contours if cv2.contourArea(c)>12]
  n=sprite(scene,scene.root,name,box,asset['spriteFrame']);entry['id']=scene_binding(scene,n,name,key)
  entries.append(entry);asset['instances'].append({'variant':variant,'node':name,'box':box})
 folder=bundle/'prefabs/dorm';dirs(folder);prefab_path=folder/(scene.data[0]['_name']+'.prefab')
 if not prefab_path.exists() or '--rebuild-scenes' in sys.argv:scene.save(prefab_path)
 catalog['variants'][variant]=entries
write(old_path,catalog)
runtime={k:v for k,v in catalog.items() if k not in ['variants','displayRect','scale']}
runtime['variants']={v:[{k:r[k] for k in ['id','name','selectable','assetKey']}|({'shape':[[round(c,5) for point in p for c in [(point['x']-r['box'][0])/r['box'][2],(point['y']-r['box'][1])/r['box'][3]] ] for p in r['polygons']]} if 'polygons' in r else {}) for r in rows] for v,rows in catalog['variants'].items()}
p=bundle/'configs/dorm-layout.json';write(p,runtime);meta(p,'json','1.0.0')
referenced={o['_spriteFrame']['__uuid__'] for p in (bundle/'prefabs').rglob('*.prefab') for o in json.loads(p.read_text(encoding='utf-8')) if o.get('__type__')=='cc.Sprite'}
for path in previous-used:
 if Path(str(path)+'.meta').exists():assert json.loads(Path(str(path)+'.meta').read_text(encoding='utf-8'))['uuid']+'@f9941' not in referenced,('old asset is still referenced; update the chapter first',path)
 assert path.resolve().is_relative_to(bundle.resolve());path.unlink(missing_ok=True);Path(str(path)+'.meta').unlink(missing_ok=True)
for folder in sorted((bundle/'textures').rglob('*'),key=lambda p:len(p.parts),reverse=True):
 if folder.is_dir() and not any(folder.iterdir()):
  assert folder.resolve().is_relative_to(bundle.resolve());folder.rmdir();Path(str(folder)+'.meta').unlink(missing_ok=True)
for platform in ['web-mobile','bytedance-mini-game']:
 p=ROOT/'configs/build'/f'{platform}.json';cfg=json.loads(p.read_text(encoding='utf-8'));cfg['bundleConfigs']=[b for b in cfg['bundleConfigs'] if b['name']!='level-dorm']+[{'root':'db://assets/bundles/level-dorm','name':'level-dorm','compressionType':'subpackage' if platform=='bytedance-mini-game' else 'merge_dep','isRemote':False,'priority':3}];write(p,cfg)
for script in (ROOT/'assets/scripts').rglob('*.ts'):dirs(script.parent);meta(script,'typescript','4.0.24')
write(ROOT/'docs/generated/dorm-shared-assets.json',{'policy':'同款/近似同类采用显式母版映射；独有文字、不同造型不合并；场景实例仅保存变换和层级。','assets':list(assets.values())})
report={'bundle':'level-dorm','uniquePngCount':len(used),'previousPngCount':297,'textureBytes':sum(p.stat().st_size for p in used),'originalLayers':1,'completeLayers':len(catalog['variants']['complete']),'sourceSize':[1254,1254],'displaySize':[750,750],'uniformScale':S,'nativeLogicalBoundsRetained':True,'sharedMasterAssets':len(assets),'maxInstancesPerAsset':max(len(a['instances']) for a in assets.values())}
write(ROOT/'docs/generated/dorm-import-report.json',report);print(json.dumps(report,ensure_ascii=False))
