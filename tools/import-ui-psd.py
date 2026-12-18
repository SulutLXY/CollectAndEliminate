"""Export authored PSD layers into feature bundles and build real editable Cocos prefabs.

Run from project root: python tools/import-ui-psd.py
PSD source files stay outside assets; only runtime PNG/JSON/prefabs enter the build.
"""
from pathlib import Path
import sys,json,uuid,hashlib,copy,re
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT/'.tmp/ui_psd_libs'))
from psd_tools import PSDImage
NS=uuid.UUID('a7bc2816-dcfa-4622-9f28-764ee10fe368')
def uid(key):return str(uuid.uuid5(NS,key))
def write(p,data):
 p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def meta(p,importer,ver,extra=None):
 path=Path(str(p)+'.meta')
 if path.exists():return json.loads(path.read_text(encoding='utf-8'))['uuid']
 u=uid(p.relative_to(ROOT).as_posix());write(path,{'ver':ver,'importer':importer,'imported':True,'uuid':u,'files':[],'subMetas':{},'userData':extra or {}});return u
def dirs(p):
 p.mkdir(parents=True,exist_ok=True)
 for d in [p]+list(p.parents):
  if d==ROOT or ROOT not in d.parents:break
  if d.name=='assets':break
  meta(d,'directory','1.2.0')
def image_meta(p,size):
 u=uid(p.relative_to(ROOT).as_posix());w,h=size
 user={'wrapModeS':'clamp-to-edge','wrapModeT':'clamp-to-edge','minfilter':'linear','magfilter':'linear','mipfilter':'none','anisotropy':0,'isUuid':True,'imageUuidOrDatabaseUri':u,'premultiplyAlpha':False}
 sf={'trimType':'custom','trimThreshold':1,'rotated':False,'offsetX':0,'offsetY':0,'trimX':0,'trimY':0,'width':w,'height':h,'rawWidth':w,'rawHeight':h,'borderTop':0,'borderBottom':0,'borderLeft':0,'borderRight':0,'isUuid':True,'imageUuidOrDatabaseUri':u+'@6c48a','atlasUuid':'','packable':w<512 and h<512,'pixelsToUnit':100,'pivotX':.5,'pivotY':.5,'meshType':0}
 write(Path(str(p)+'.meta'),{'ver':'1.0.27','importer':'image','imported':True,'uuid':u,'files':['.json','.png'],'subMetas':{'6c48a':{'importer':'texture','uuid':u+'@6c48a','displayName':p.stem,'id':'6c48a','name':'texture','userData':user,'ver':'1.0.22','imported':True,'files':['.json'],'subMetas':{}},'f9941':{'importer':'sprite-frame','uuid':u+'@f9941','displayName':p.stem,'id':'f9941','name':'spriteFrame','userData':sf,'ver':'1.0.12','imported':True,'files':['.json'],'subMetas':{}}},'userData':{'type':'sprite-frame','hasAlpha':True,'redirect':u+'@6c48a','fixAlphaTransparencyArtifacts':False}})
 return u+'@f9941'
def vec(x,y,z=0):return {'__type__':'cc.Vec3','x':x,'y':y,'z':z}
class Prefab:
 def __init__(self,name):
  self.data=[{'__type__':'cc.Prefab','_name':name,'_objFlags':0,'_native':'','data':{'__id__':1},'optimizationPolicy':0,'persistent':False}]
  self.root=self.node(name,None,0,0,750,1668)
 def add(self,o):self.data.append(o);return len(self.data)-1
 def node(self,name,parent,x,y,w,h):
  i=self.add({'__type__':'cc.Node','_name':name,'_objFlags':0,'__editorExtras__':{},'_parent':{'__id__':parent} if parent is not None else None,'_children':[],'_active':True,'_components':[],'_prefab':None,'_lpos':vec(x,y),'_lrot':{'__type__':'cc.Quat','x':0,'y':0,'z':0,'w':1},'_lscale':vec(1,1,1),'_mobility':0,'_layer':33554432,'_euler':vec(0,0),'_id':''})
  if parent is not None:self.data[parent]['_children'].append({'__id__':i})
  self.component(i,{'__type__':'cc.UITransform','_contentSize':{'__type__':'cc.Size','width':w,'height':h},'_anchorPoint':{'__type__':'cc.Vec2','x':.5,'y':.5}})
  pi=self.add({'__type__':'cc.PrefabInfo','root':{'__id__':1},'asset':{'__id__':0},'fileId':uid(name+str(i)).replace('-','')[:22],'instance':None,'targetOverrides':None,'nestedPrefabInstanceRoots':None});self.data[i]['_prefab']={'__id__':pi}
  return i
 def component(self,i,o):
  o.update({'_name':'','_objFlags':0,'node':{'__id__':i},'_enabled':True,'__prefab':None,'_id':''});j=self.add(o);self.data[i]['_components'].append({'__id__':j});return j
 def sprite(self,name,parent,box,frame):
  x,y,w,h=box;i=self.node(name,parent,x+w/2-375,834-y-h/2,w,h)
  self.component(i,{'__type__':'cc.Sprite','_customMaterial':None,'_srcBlendFactor':2,'_dstBlendFactor':4,'_color':{'__type__':'cc.Color','r':255,'g':255,'b':255,'a':255},'_spriteFrame':{'__uuid__':frame,'__expectedType__':'cc.SpriteFrame'},'_type':0,'_fillType':0,'_sizeMode':0,'_fillCenter':{'__type__':'cc.Vec2','x':0,'y':0},'_fillStart':0,'_fillRange':0,'_isTrimmedMode':False,'_useGrayscale':False,'_atlas':None})
 def action(self,name,box):
  x,y,w,h=box;i=self.node(name,self.root,x+w/2-375,834-y-h/2,w,h)
  self.component(i,{'__type__':'cc.Button','clickEvents':[],'_interactable':True,'_transition':0,'_duration':.1,'_zoomScale':1.02,'_target':{'__id__':i}})
 def save(self,p):write(p,self.data);meta(p,'prefab','1.1.50')

PAGES=[('home','主页',ROOT/'outputs/UI_主页拆分_20261209/主页_UI分层拼接.psd','HomePage'),*[(key,name,ROOT/f'outputs/UI_五页面拆分_20261209/{name}/{name}_UI分层拼接.psd',prefab) for key,name,prefab in [('collection','道具收集','CollectionPage'),('message','提示消息','MessageDialog'),('signin','七日签到','SignInDialog'),('subscribe','订阅弹窗','SubscribeDialog'),('levels','关卡选择','LevelsPage')]]]
ACTIONS={
 'home':{'start':(175,2050,900,290),'collection':(425,2430,400,234),'levels':(827,2430,409,234),'signin':(25,972,220,210),'subscribe':(1000,590,230,230),'settings':(800,202,117,120),'share':(20,548,220,196),'favorite':(20,755,220,203),'ranking':(20,2430,400,234)},
 'collection':{'back':(25,1745,245,120),'all':(55,395,239,96),'daily':(294,395,230,96),'odd':(525,395,230,96)},
 'message':{'close':(657,620,100,100),'secondary':(140,1030,270,105),'primary':(425,1030,285,105)},
 'signin':{'close':(645,492,100,95),'claim':(231,1320,385,125)},
 'subscribe':{'close':(648,510,98,100),'claim':(238,1232,372,112)},
 'levels':{'back':(50,200,110,100),'help':(707,200,100,100),'prev':(60,1560,272,120),'next':(510,1560,275,120)}
}
manifest=[]
for key,title,psd_path,prefab_name in PAGES:
 bundle=ROOT/'assets/bundles'/('ui-'+key);dirs(bundle)
 bm=json.loads(Path(str(bundle)+'.meta').read_text(encoding='utf-8'));bm['userData']={'isBundle':True,'bundleName':'ui-'+key,'priority':5,'bundleConfigID':'local-subpackage'};write(Path(str(bundle)+'.meta'),bm)
 psd=PSDImage.open(psd_path);sx=750/psd.width;sy=1668/psd.height
 prefab=Prefab(prefab_name);groups={};rows=[]
 for group in psd:
  if not group.is_group() or not group.visible or group.name.startswith('00_'):continue
  if key in ['message','signin','subscribe'] and group.name.startswith('01_'):continue
  g=prefab.node(group.name,prefab.root,0,0,750,1668);groups[group.name]=g
  for layer in group:
   if layer.is_group() or not layer.visible:continue
   # frompil-authored PSDs store transparency in a raster mask. topil() alone
   # reads only pixel channels and would bake black rectangles into the PNG.
   im=layer.composite(viewport=layer.bbox,force=True).convert('RGBA');index=len(rows)
   category='backgrounds' if group.name.startswith('01_') else 'cards' if ('奖励' in group.name or '第' in group.name or re.match(r'05_\d',group.name)) else 'buttons' if ('操作' in group.name or '功能' in group.name or '导航' in group.name or '开始' in group.name) else 'panels' if '底板' in group.name or '标题' in group.name else 'illustrations'
   dest=bundle/'textures'/category/f'{index:03d}_{layer.name}.png';dirs(dest.parent)
   # Layout keeps PSD pixel coordinates; imported texture resolution can be smaller.
   target=(max(1,round(im.width*sx)),max(1,round(im.height*sy)))
   if max(im.size)>512:im=im.resize(target,Image.Resampling.LANCZOS)
   if im.getchannel('A').getextrema()==(255,255):q=im.convert('RGB').quantize(colors=256,method=Image.Quantize.MEDIANCUT)
   else:q=im.quantize(colors=256,method=Image.Quantize.FASTOCTREE)
   q.save(dest,optimize=True,compress_level=9)
   if im.getchannel('A').getextrema()[0]<255:
    assert Image.open(dest).convert('RGBA').getchannel('A').getextrema()[0]<255,layer.name
   frame=image_meta(dest,im.size)
   box=[round(layer.left*sx,3),round(layer.top*sy,3),round(layer.width*sx,3),round(layer.height*sy,3)]
   prefab.sprite(layer.name,g,box,frame)
   rows.append({'name':layer.name,'group':group.name,'path':dest.relative_to(bundle).with_suffix('').as_posix(),'spriteFrame':frame,'box':box,'sourceLayerBounds':[layer.left,layer.top,layer.width,layer.height]})
 for action,rect in ACTIONS[key].items():prefab.action('Action_'+action,[rect[0]*sx,rect[1]*sy,rect[2]*sx,rect[3]*sy])
 if key=='collection':
  for i in range(12):
   x=[61,311,562][i%3];y=[516,795,1081,1347][i//3];prefab.action('Action_relic_'+str(i),[x*sx,y*sy,226*sx,260*sy])
 if key=='levels':
  for i in range(12):prefab.action('Action_level_'+str(i+1),[[26,294,562][i%3]*sx,[372,654,940,1234][i//3]*sy,259*sx,251*sy])
 pf=bundle/'prefabs'/key/(prefab_name+'.prefab');dirs(pf.parent);prefab.save(pf)
 layout=bundle/'configs'/f'{key}-layout.json';dirs(layout.parent);write(layout,{'page':key,'designSize':[750,1668],'sourceSize':list(psd.size),'layers':rows});meta(layout,'json','1.0.0')
 size=sum(p.stat().st_size for p in bundle.rglob('*.png'))
 manifest.append({'module':key,'bundle':'ui-'+key,'sourcePSD':psd_path.relative_to(ROOT).as_posix(),'sourceSHA256':hashlib.sha256(psd_path.read_bytes()).hexdigest(),'prefab':pf.relative_to(bundle).with_suffix('').as_posix(),'layers':len(rows),'pngBytes':size})
 print(key,len(rows),round(size/1024/1024,2),'MiB',flush=True)

# Common functional overlay only. Gameplay UI/chapters have their own generators.
for name in ['ui-common']:
 b=ROOT/'assets/bundles'/name;dirs(b);m=json.loads(Path(str(b)+'.meta').read_text());m['userData']={'isBundle':True,'bundleName':name,'priority':10 if name=='ui-common' else 3,'bundleConfigID':'local-subpackage'};write(Path(str(b)+'.meta'),m)
 p=b/'prefabs/common/OverlayRoot.prefab';dirs(p.parent);Prefab(p.stem).save(p)

config=ROOT/'settings/v2/packages/builder.json';bc=json.loads(config.read_text(encoding='utf-8'))
bc.setdefault('bundleConfig',{})['custom']={'local-subpackage':{'displayName':'本地小游戏分包（网页本地Bundle）','configs':{p:{'configMode':'fallback','fallbackOptions':{'compressionType':('subpackage' if p=='miniGame' else 'merge_dep'),'isRemote':False}} for p in ['miniGame','web','native']}}}
write(config,bc)
all_bundles=[m['bundle'] for m in manifest]+['ui-common']
# Preserve separately imported feature bundles (for example the character library).
for folder in sorted((ROOT/'assets/bundles').iterdir()):
 mp=Path(str(folder)+'.meta')
 if folder.is_dir() and mp.exists():
  data=json.loads(mp.read_text(encoding='utf-8')).get('userData',{})
  if data.get('isBundle') and folder.name not in all_bundles:all_bundles.append(folder.name)
boot_uuid=uid('assets/scenes/Boot.scene')
base={'name':'RelicMoving','scenes':[{'url':'db://assets/scenes/Boot.scene','uuid':boot_uuid}],'startScene':boot_uuid,'buildPath':'project://build','debug':False,'sourceMaps':False,'md5Cache':False,'mainBundleCompressionType':'merge_dep','mainBundleIsRemote':False,'startSceneAssetBundle':False,'designResolution':{'width':750,'height':1668,'fitWidth':True,'fitHeight':False},'includeModules':['2d','affine-transform','base','custom-pipeline','gfx-webgl','gfx-webgl2','graphics','mask','tween','ui'],'bundleConfigs':[{'root':'db://assets/bundles/'+b,'name':b,'compressionType':'subpackage','isRemote':False,'priority':10 if b=='ui-common' else 5} for b in all_bundles]}
for platform in ['web-mobile','bytedance-mini-game']:
 cfg=copy.deepcopy(base);cfg.update({'platform':platform,'outputName':platform})
 if platform=='web-mobile':
  cfg['debug']=True
  for b in cfg['bundleConfigs']:b['compressionType']='merge_dep'
 else:cfg['packages']={'bytedance-mini-game':{'appid':'','orientation':'portrait','buildOpenDataContextTemplate':False}}
 write(ROOT/'configs/build'/f'{platform}.json',cfg)

# Preserve the original standalone Demo; Boot is a sibling scene with a separate component.
scene=json.loads((ROOT/'assets/scene/PlayGame.scene').read_text(encoding='utf-8'))
scene[0]['_name']='Boot';scene[1]['_name']='Boot';scene[1]['_id']=boot_uuid
scene[2]['_lpos']=vec(375,834);scene[4]['_orthoHeight']=834
scene[5]['_contentSize']={'__type__':'cc.Size','width':750,'height':1668}
def compressed(u):
 h=u.replace('-','');b64='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/'
 return h[:5]+''.join(b64[int(h[i:i+3],16)>>6]+b64[int(h[i:i+3],16)&63] for i in range(5,32,3))
scene[17]['__type__']=compressed(uid('assets/scripts/app/AppRoot.ts'));scene[17]['_id']='AppRootComponent'
sc=ROOT/'assets/scenes/Boot.scene';dirs(sc.parent);write(sc,scene);meta(sc,'scene','1.1.50')
proj=ROOT/'settings/v2/packages/project.json';pd=json.loads(proj.read_text());pd['general']['designResolution']={'width':750,'height':1668};write(proj,pd)
prev=ROOT/'settings/v2/packages/preview.json';pr=json.loads(prev.read_text());pr['start_scene']=boot_uuid;write(prev,pr)
write(ROOT/'docs/generated/ui-asset-manifest.json',{'designSize':[750,1668],'totalPngBytes':sum(m['pngBytes'] for m in manifest),'modules':manifest})
for script in (ROOT/'assets/scripts').rglob('*.ts'):
 dirs(script.parent);meta(script,'typescript','4.0.24')
print('PSD asset import and prefab generation complete.',flush=True)
