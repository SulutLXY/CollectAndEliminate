"""Export authored PSD layers and refresh only textures retained by the merged UI.
Editor-authored prefabs are authoritative and are never regenerated here.
"""
from pathlib import Path
import json,uuid,shutil,sys
from PIL import Image
from asset_locations import ROOT,bundle_dir,resolve_ui_asset,ui_texture_dir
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
 dirs(p.parent);shutil.copy2(src,p);w,h=Image.open(src).size;u=read(Path(str(p)+'.meta'))['uuid'] if Path(str(p)+'.meta').exists() else uid(p)
 template=read(next(ui_texture_dir('home').rglob('*.png.meta')))
 template['uuid']=u;template['userData'].update(type='sprite-frame',hasAlpha=True,redirect=u+'@6c48a')
 for key,sub in template['subMetas'].items():
  sub['uuid']=u+'@'+key;sub['displayName']=p.stem
  if key=='6c48a':sub['userData'].update(imageUuidOrDatabaseUri=u,wrapModeS='clamp-to-edge',wrapModeT='clamp-to-edge',mipfilter='none')
  else:sub['userData'].update(trimType='custom',offsetX=0,offsetY=0,trimX=0,trimY=0,width=w,height=h,rawWidth=w,rawHeight=h,
    imageUuidOrDatabaseUri=u+'@6c48a',atlasUuid='',packable=w<512 and h<512,borderTop=0,borderBottom=0,borderLeft=0,borderRight=0)
 write(Path(str(p)+'.meta'),template);return u+'@f9941'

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
 merged=BASE/'ui-settlement/prefabs/SuccessSettlement.prefab'
 settings=BASE/'ui-settings/prefabs/SettingsDialog.prefab'
 if not merged.exists():raise FileNotFoundError('Restore the tracked editor-authored SuccessSettlement.prefab before importing.')
 manifest=export_psd_slices(read(SOURCE/'总切图清单.json'))
 references=merged.read_text(encoding='utf-8')+settings.read_text(encoding='utf-8')
 # The v2 repaint is authoritative for repaired settlement sprites. Exporting
 # the archived v1 PSD must not silently restore its damaged cutouts.
 repaint_report=ROOT/'outputs/UI_结算重绘图集_v2/裁切替换报告.json'
 repainted={str((ROOT/r['asset'].replace('\\','/')).resolve()) for r in read(repaint_report)['assets']} if repaint_report.exists() else set()
 refreshed=[]
 protected=[]
 for row in manifest['layers']:
  if not row['runtimeAsset']:continue
  module='ui-settings' if row['page']=='settings' else 'ui-settlement'
  target=resolve_ui_asset(BASE/module/'textures'/row['page']/(row['name']+'.png'))
  if str(target.resolve()) in repainted:
   protected.append(str(target.relative_to(ROOT)));continue
  m=Path(str(target)+'.meta')
  if not target.exists() or not m.exists():continue
  if read(m)['uuid'] not in references:continue
  texture(target,SOURCE/row['file']);refreshed.append(str(target.relative_to(ROOT)))
 write(ROOT/'docs/generated/settlement-import.json',{'mergedPrefab':str(merged.relative_to(ROOT)),'states':['success','failure'],'preservedAuthoring':True,'refreshedTextures':refreshed,'preservedRepaintedTextures':protected})
 print('Refreshed retained PSD textures:',len(refreshed),'; preserved merged settlement and settings prefabs.')

if __name__=='__main__':main()
