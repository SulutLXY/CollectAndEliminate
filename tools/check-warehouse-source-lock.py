from pathlib import Path
import json
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
def read(p):return json.loads(p.read_text(encoding='utf-8'))
r=read(ROOT/'docs/generated/warehouse-import.json');policy=read(ROOT/'configs/levels/warehouse-collection.json');assert policy.get('referenceLock')
revision=read(ROOT/'configs/art/warehouse-sprite-revision.json')
if revision.get('sourceMode')=='full-redraw-atlas':
 import subprocess,sys
 subprocess.run([sys.executable,str(ROOT/'tools/check-warehouse-full-redraw.py')],check=True)
 raise SystemExit(0)
repairs={p['id']:p for p in read(ROOT/revision['assetRepairManifest'])['items']} if revision.get('assetRepairManifest') else {}
source=np.array(Image.open(ROOT/'outputs/新仓库_双图对照切图_20261217/参考图1_堆满.png').convert('RGB'))
prefab=read(ROOT/r['scenePrefab']);nodes={n['_name']:n for n in prefab if n.get('__type__')=='cc.Node'};assets={a['assetKey']:a for a in r['assets']}
results=[]
for row in r['layers']:
 if row['kind'] not in ['key','marker','glove']:continue
 a=assets[row['assetKey']];im=Image.open(ROOT/'assets/bundles/LevelPart/level-warehouse'/(a['path']+'.png')).convert('RGBA');pixels=np.array(im)
 x,y,w,h=row['box'];assert all(abs(v-round(v))<1e-5 for v in [x,y,w,h]);x,y,w,h=map(round,[x,y,w,h]);assert im.size==(w,h)
 mask=pixels[:,:,3]>0;supplement=np.zeros(mask.shape,bool)
 if row['id'] in repairs:
  repair=repairs[row['id']];assert repair['box']==[x,y,w,h];supplement=np.array(Image.open(ROOT/repair['supplementMask']))>0
  assert supplement.shape==mask.shape and not np.any(supplement&(~mask)),('invalid supplement mask',row['name'])
  staged=np.array(Image.open(ROOT/repair['png']).convert('RGBA'));assert np.array_equal(pixels,staged),('runtime is not reviewed repair',row['name'])
  assert np.count_nonzero(supplement)==repair['supplementPixels']
 locked=mask&(~supplement);assert np.any(locked),('no source pixels retained',row['name'])
 assert np.array_equal(pixels[:,:,:3][locked],source[y:y+h,x:x+w][locked]),('changed protected visible pixels',row['name'])
 n=nodes[row['name']];assert n['_lscale']=={'__type__':'cc.Vec3','x':1,'y':1,'z':1};assert n['_euler']['z']==0
 assert n['_lrot']=={'__type__':'cc.Quat','x':0,'y':0,'z':0,'w':1}
 results.append({'name':row['name'],'kind':row['kind'],'sourceBox':[x,y,w,h],'originalPixels':int(locked.sum()),'documentedSupplementPixels':int(supplement.sum()),'protectedRGBExactlyFromReference':True,'rotation':0,'scale':[1,1]})
assert len(results)==35
report={'passed':True,'items':results,'protectedCount':35,'propsSupplemented':bool(repairs),'nodeRotationZero':True,'nativePixelDimensions':True,'backgroundCheckedSeparately':True,'limitation':'Pixel provenance and geometry checks do not replace visual cutout review.'}
dest=ROOT/policy['outputFolder']/'运行素材原图保真检查.json';dest.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('PASS 35 native poses: protected source RGB unchanged; separately documented completion masks checked; no source resize/rotation.')
