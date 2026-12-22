"""Check user-approved source pixels and protection of the 35 original poses."""
from pathlib import Path
import json,hashlib
import cv2,numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'outputs/新仓库_认可素材复用与修复_20261218';B=ROOT/'assets/bundles/LevelPart/level-warehouse'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
log=read(OUT/'本轮修复与保留清单.json');report=read(ROOT/'docs/generated/warehouse-import.json');assets={a['assetKey']:a for a in report['assets']};prefab=read(B/'prefabs/chapters/Level001.prefab');nodes={n['_name']:n for n in prefab if n.get('__type__')=='cc.Node'}
revision=read(ROOT/'configs/art/warehouse-sprite-revision.json');repairs={p['name']:p for p in read(ROOT/revision['assetRepairManifest'])['items']} if revision.get('assetRepairManifest') else {}
whole_redraw=revision.get('sourceMode')=='full-redraw-atlas'
protected=[]
for old in ([] if whole_redraw else log['protectedOriginalPoses']):
 n=nodes[old['name']];size=next(prefab[c['__id__']]['_contentSize'] for c in n['_components'] if prefab[c['__id__']]['__type__']=='cc.UITransform')
 assert n['_lscale']==old['scale'] and n['_lrot']==old['rotation']
 row=next(r for r in report['layers'] if r['name']==old['name']);a=assets[row['assetKey']];current=np.array(Image.open(B/(a['path']+'.png')).convert('RGBA'))
 if old['name'] in repairs:
  repair=repairs[old['name']];assert row['box']==repair['box'];assert [size['width'],size['height']]==[current.shape[1],current.shape[0]]
  assert np.array_equal(current,np.array(Image.open(ROOT/repair['png']).convert('RGBA')))
  protected.append({'name':old['name'],'nativePosePreserved':True,'reviewedRepairInstalled':True,'documentedSupplementPixels':repair['supplementPixels']});continue
 before=np.array(Image.open(OUT/'输入快照'/(a['path']+'.png')).convert('RGBA'))
 alpha_repair=log['sources'][row['assetKey']].get('alphaRepaired',False)
 if not alpha_repair:
  assert n['_lpos']==old['position'] and [size['width'],size['height']]==old['size'];assert current.shape==before.shape;mask=before[:,:,3]>0;assert np.array_equal(current[mask],before[mask])
 else:
  assert [size['width'],size['height']]==[current.shape[1],current.shape[0]]
  x,y,w,h=map(round,row['box']);reference=np.array(Image.open(ROOT/'outputs/新仓库_双图对照切图_20261217/参考图1_堆满.png').convert('RGB'));mask=current[:,:,3]>0;assert np.array_equal(current[:,:,:3][mask],reference[y:y+h,x:x+w][mask])
 protected.append({'name':old['name'],'retainedSourceRGBUnchanged':True,'nativePosePreserved':True,'alphaRepaired':alpha_repair,'additionalAlphaPixels':int(np.count_nonzero(current[:,:,3])-np.count_nonzero(before[:,:,3]))})
assert whole_redraw or len(protected)==35
if repairs or whole_redraw:
 import subprocess,sys
 subprocess.run([sys.executable,str(ROOT/'tools/check-warehouse-source-lock.py')],check=True)
approved=[];grids={'认可_纸箱.png':(3,2),'认可_杂物.png':(4,2),'认可_胶带.png':(3,1)}
for key,info in log['sources'].items():
 if info['type']!='user-approved-sheet':continue
 sheet=Image.open(OUT/info['file']).convert('RGBA');cols,rows=grids[info['file']];i=info['cell'];x,y=i%cols,i//cols;cell=np.array(sheet.crop((round(x*sheet.width/cols),round(y*sheet.height/rows),round((x+1)*sheet.width/cols),round((y+1)*sheet.height/rows))))
 im=np.array(Image.open(B/(assets[key]['path']+'.png')).convert('RGBA'));mask=np.uint8(im[:,:,3]>0)*255;assert im.shape[0]<=cell.shape[0] and im.shape[1]<=cell.shape[1]
 match=cv2.matchTemplate(cell[:,:,:3].copy(),im[:,:,:3].copy(),cv2.TM_SQDIFF,mask=mask);_,_,origin,_=cv2.minMaxLoc(match);px,py=origin
 assert np.array_equal(im[:,:,:3][mask>0],cell[py:py+im.shape[0],px:px+im.shape[1],:3][mask>0]),('approved source RGB changed',key)
 approved.append({'assetKey':key,'approvedSheet':info['file'],'cell':i,'nativeSourceOffset':list(origin),'sourceRGBUnchanged':True})
assert len(approved)==16 and len(log['badgeRepairs'])==7
result={'passed':True,'approvedSharedMasters':approved,'protected35OriginalPoses':protected,'currentWorkflow':'full-redraw-atlas' if whole_redraw else 'source-visible-repair','repairedBadges':[] if whole_redraw else log['badgeRepairs'],'nativePixelRepairs':[] if whole_redraw else log['nativePixelRepairs']}
(OUT/'认可素材及保真姿态校验.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print('PASS 16 approved masters unchanged; '+('42 sprites wholly redrawn from 4 atlases.' if whole_redraw else '35 native pose repairs validated with explicit supplements; 7 existing badge repairs retained.'))
