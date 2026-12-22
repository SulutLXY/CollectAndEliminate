"""Import the delivered PSD slice manifest into MainUI, with editable Label bindings."""
from pathlib import Path
import json,uuid,shutil,sys
from PIL import Image
from asset_locations import ROOT,bundle_dir
sys.path.append(str(ROOT/'.tmp/ui_psd_libs'))
from psd_tools import PSDImage
SOURCE=ROOT/'outputs/UI_结算与设置_PSD切图_v1'
BASE=bundle_dir('MainUI')
NS=uuid.UUID('904d596d-b20a-4e24-8534-5b5b452f38cb')
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def uid(p):return str(uuid.uuid5(NS,str(p.relative_to(ROOT))))
def meta(p,kind,version='1.2.0'):
 m=Path(str(p)+'.meta')
 if not m.exists():write(m,{'ver':version,'importer':kind,'imported':True,'uuid':uid(p),'files':[],'subMetas':{},'userData':{}})
 return read(m)['uuid']
def dirs(p):
 p.mkdir(parents=True,exist_ok=True)
 for d in [p,*p.parents]:
  if d==BASE or d==ROOT/'assets':break
  if not d.is_relative_to(ROOT/'assets'):break
  meta(d,'directory')
def texture(p,src):
 dirs(p.parent);shutil.copy2(src,p);w,h=Image.open(src).size;u=uid(p)
 template=read(next((BASE/'ui-home/textures').rglob('*.png.meta')))
 template['uuid']=u;template['userData'].update(type='sprite-frame',hasAlpha=True,redirect=u+'@6c48a')
 for key,sub in template['subMetas'].items():
  sub['uuid']=u+'@'+key;sub['displayName']=p.stem
  if key=='6c48a':sub['userData'].update(imageUuidOrDatabaseUri=u,wrapModeS='clamp-to-edge',wrapModeT='clamp-to-edge',mipfilter='none')
  else:sub['userData'].update(trimType='custom',offsetX=0,offsetY=0,trimX=0,trimY=0,width=w,height=h,rawWidth=w,rawHeight=h,
    imageUuidOrDatabaseUri=u+'@6c48a',atlasUuid='',packable=w<512 and h<512,borderTop=0,borderBottom=0,borderLeft=0,borderRight=0)
 write(Path(str(p)+'.meta'),template);return u+'@f9941'
def script(name,folder):
 p=ROOT/'assets/scripts'/folder/(name+'.ts');dirs(p.parent);u=meta(p,'typescript','4.0.24')
 return compress(u)
def compress(u):
 u=u.replace('-','');chars='ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/'
 return u[:5]+''.join(chars[int(u[i:i+3],16)>>6]+chars[int(u[i:i+3],16)&63] for i in range(5,32,3))
def ref(i):return {'__id__':i}
def asset(u,kind):return {'__uuid__':u,'__expectedType__':kind}
def vec(x=0,y=0,z=0):return {'__type__':'cc.Vec3','x':x,'y':y,'z':z}
class Prefab:
 def __init__(self,name):
  self.name=name;self.data=[{'__type__':'cc.Prefab','_name':name,'_objFlags':0,'_native':'','data':ref(1),'optimizationPolicy':0,'persistent':False}]
  self.nodes={};self.labels={};self.sprites={};self.root=self.node(name,None,[0,0,750,1668]);self.visual=self.node('WindowVisual',self.root,[0,0,750,1668])
 def push(self,v):self.data.append(v);return len(self.data)-1
 def component(self,node,kind,**props):
  i=self.push({'__type__':kind,'_name':'','_objFlags':0,'__editorExtras__':{},'node':ref(node),'_enabled':True,'__prefab':None,'_id':'',**props})
  self.data[node]['_components'].append(ref(i));return i
 def node(self,name,parent,box,active=True):
  x,y,w,h=box
  if parent is None:px=py=0
  else:
   # Store nodes in authored full-canvas coordinates, then convert through their parent.
   pbox=self.data[parent]['__box'];px=x+w/2-(pbox[0]+pbox[2]/2);py=(pbox[1]+pbox[3]/2)-(y+h/2)
  i=self.push({'__type__':'cc.Node','_name':name,'_objFlags':0,'__editorExtras__':{},'_parent':ref(parent) if parent is not None else None,
   '_children':[],'_active':active,'_components':[],'_prefab':None,'_lpos':vec(px,py),'_lrot':{'__type__':'cc.Quat','x':0,'y':0,'z':0,'w':1},
   '_lscale':vec(1,1,1),'_mobility':0,'_layer':33554432,'_euler':vec(),'_id':'','__box':box})
  if parent is not None:self.data[parent]['_children'].append(ref(i))
  self.component(i,'cc.UITransform',_contentSize={'__type__':'cc.Size','width':w,'height':h},_anchorPoint={'__type__':'cc.Vec2','x':.5,'y':.5})
  self.nodes[name]=i;return i
 def sprite(self,r,frame,parent):
  i=self.node(r['name'],parent,r['box']);s=self.component(i,'cc.Sprite',_customMaterial=None,_srcBlendFactor=2,_dstBlendFactor=4,
    _color={'__type__':'cc.Color','r':255,'g':255,'b':255,'a':255},_spriteFrame=asset(frame,'cc.SpriteFrame'),_type=0,_fillType=0,_sizeMode=0,
    _fillCenter={'__type__':'cc.Vec2','x':0,'y':0},_fillStart=0,_fillRange=0,_isTrimmedMode=False,_useGrayscale=False,_atlas=None)
  self.sprites[r['name']]=s;return i
 def label(self,r,parent):
  x,y,w,h=r['box'];size=r['fontSize'];hh=max(h,size*1.4);box=[x-8,y-(hh-h)/2,w+16,hh]
  i=self.node(r['name'],parent,box);c=r.get('color',[240,228,202]);font=read(ROOT/'assets/bundles/Main_UI/ui-fonts/RelicUISerif-ExtraBold.ttf.meta')['uuid']
  l=self.component(i,'cc.Label',_customMaterial=None,_color={'__type__':'cc.Color','r':c[0],'g':c[1],'b':c[2],'a':255},_string=r['text'],
   _fontSize=size,_fontFamily='RelicUISerif-ExtraBold',_lineHeight=size*1.25,_isSystemFontUsed=False,_font=asset(font,'cc.TTFFont'),
   _horizontalAlign=1,_verticalAlign=1,_overflow=2,_enableWrapText=True,_spacingX=0,_cacheMode=0,_isBold=False,_isItalic=False,_isUnderline=False)
  self.labels[r['name']]=l;return i
 def action(self,key,box):
  n=self.node('Action_'+key,self.visual,box);v=self.node('ClickVisual_'+key,n,box)
  self.component(n,'cc.Button',clickEvents=[],_interactable=True,_transition=0,_duration=.1,_zoomScale=1.02,_target=ref(n))
  self.component(n,script('UiClickFeedback','ui/common'),visual=ref(v),animationKey='buttonClick');return n,v
 def save(self,path):
  for n in self.data:n.pop('__box',None)
  write(path,self.data);meta(path,'prefab','1.1.50')

def export_psd_slices(manifest):
 for entry in manifest['pages']:
  document=PSDImage.open(SOURCE/entry['psd'])
  layers={l.name:l for l in document.descendants() if not l.is_group()}
  for row in [r for r in manifest['layers'] if r['page']==entry['page']]:
   layer=layers[row['name']]
   row['box']=[layer.left,layer.top,layer.width,layer.height]
   # Include individually hidden off-state artwork; do not export an empty alpha layer.
   image=layer.composite(viewport=layer.bbox,force=True,layer_filter=lambda _:True).convert('RGBA')
   assert image.getchannel('A').getbbox(),row['name']
   image.save(SOURCE/row['file'])
   if row['text'] is not None:
    assert layer.kind=='type',row['name']
    row['text']=layer.text
    row['fontSize']=float(layer.engine_dict['StyleRun']['RunArray'][0]['StyleSheet']['StyleSheetData']['FontSize'].value)
   row['exportedFromPSD']=entry['psd']
 write(SOURCE/'PSD实际裁切导出清单.json',manifest)
 return manifest

def main():
 manifest=export_psd_slices(read(SOURCE/'总切图清单.json'));rows=manifest['layers'];frames={};report=[]
 for r in rows:
  if not r['runtimeAsset'] or (r['page']=='settings' and r['name']=='warehouse_background'):continue
  module='ui-settings' if r['page']=='settings' else 'ui-settlement'
  p=BASE/module/'textures'/r['page']/(r['name']+'.png');frames[(r['page'],r['name'])]=texture(p,SOURCE/r['file'])
 for file in (ROOT/'assets/scripts/ui/settlement').glob('*.ts'):meta(file,'typescript','4.0.24')
 for file in (ROOT/'assets/scripts/ui/settings').glob('*.ts'):meta(file,'typescript','4.0.24')
 meta(ROOT/'assets/scripts/services/GameAudio.ts','typescript','4.0.24')
 for key,name in [('success','SuccessSettlement'),('failure','FailureSettlement'),('settings','SettingsDialog')]:
  data=[r for r in rows if r['page']==key];pf=Prefab(name);actions={};states={}
  for r in data:
   if r['name'].startswith('button_'):
    action=r['name'][7:-6];actions[action]=pf.action(action,r['box'])
  if key=='settings':
   for channel in ['music','sound']:
    rr=[r for r in data if r['name'].startswith('toggle_'+channel) or r['name'] in ['icon_'+channel,'text_'+channel]]
    x=min(r['box'][0] for r in rr)-12;y=min(r['box'][1] for r in rr)-12
    right=max(r['box'][0]+r['box'][2] for r in rr)+12;bottom=max(r['box'][1]+r['box'][3] for r in rr)+12
    actions[channel]=pf.action(channel,[x,y,right-x,bottom-y])
    for state in ['on','off']:states[(channel,state)]=pf.node(channel+'_'+state,actions[channel][1],[0,0,750,1668],active=state=='on')
  for r in data:
   if key=='settings' and r['name']=='warehouse_background':continue
   parent=pf.visual;n=r['name']
   if n.startswith('button_'):parent=actions[n[7:-6]][1]
   elif n.startswith('text_action_'):parent=actions[n[12:]][1]
   elif n=='icon_continue_play':parent=actions['continue'][1]
   elif key=='settings' and n.startswith('toggle_'):
    channel=n.split('_')[1];state='off' if '_off_' in n else 'on';parent=states[(channel,state)]
   elif key=='settings' and n in ['icon_music','text_music','icon_sound','text_sound']:parent=actions[n.split('_')[1]][1]
   if r['text'] is not None:pf.label(r,parent)
   else:pf.sprite(r,frames[(key,n)],parent)
  # Actions are created early to receive their visual children; draw them above
  # the subsequently authored background/paper instead of underneath it.
  children=pf.data[pf.visual]['_children']
  pf.data[pf.visual]['_children']=[r for r in children if not pf.data[r['__id__']]['_name'].startswith('Action_')]+[r for r in children if pf.data[r['__id__']]['_name'].startswith('Action_')]
  if key=='settings':
   props={k:ref(pf.labels[v]) for k,v in [('paused','text_paused'),('continueLabel','text_action_continue')]}
   props.update({channel+state.capitalize():ref(states[(channel,state)]) for channel in ['music','sound'] for state in ['on','off']})
   props.update({k:ref(actions[v][0]) for k,v in [('music','music'),('sound','sound'),('home','home'),('resume','continue')]})
   pf.component(pf.root,script('SettingsPageView','ui/settings'),**props)
  else:
   props={k:ref(pf.labels[v]) for k,v in [('title','text_result_title'),('stage','text_stage_name'),('elapsed','text_elapsed'),('rewardValue','text_reward_value'),('rewardNote','text_reward_explanation')]}
   props.update(stars=[ref(pf.sprites['star_'+key+'_'+str(i)]) for i in range(1,4)],
     filledStar=asset(frames[('success','star_success_2')],'cc.SpriteFrame'),emptyStar=asset(frames[('failure','star_failure_2')],'cc.SpriteFrame'),
     primary=ref(actions['next' if key=='success' else 'retry'][0]),home=ref(actions['home'][0]),replay=ref(actions['replay'][0]) if key=='success' else None)
   pf.component(pf.root,script('SettlementPageView','ui/settlement'),**props)
  module='ui-settings' if key=='settings' else 'ui-settlement';path=BASE/module/'prefabs'/(name+'.prefab');dirs(path.parent);pf.save(path)
  cfg=BASE/module/'configs'/(key+'-layout.json');dirs(cfg.parent);write(cfg,{'canvas':[750,1668],'page':key,'sourcePSD':str((SOURCE/('游戏设置' if key=='settings' else '胜利结算' if key=='success' else '失败结算')/('游戏设置_分层.psd' if key=='settings' else '胜利结算_分层.psd' if key=='success' else '失败结算_分层.psd')).relative_to(ROOT)),'layers':data});meta(cfg,'json','1.0.0')
  report.append({'page':key,'prefab':path.relative_to(ROOT).as_posix(),'actions':list(actions),'editableLabels':list(pf.labels)})
 write(ROOT/'docs/generated/settlement-import.json',{'pages':report});print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':main()
