"""Losslessly optimize UI PNGs and convert backgrounds with PS High tables."""
from pathlib import Path
import json,hashlib,io,shutil,sys
import numpy as np
from PIL import Image,JpegPresets
ROOT=Path(__file__).resolve().parents[1]
BACK=ROOT/'.tmp/image-compression-originals'
REPORT=ROOT/'docs/generated/image-compression.json'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save_runtime_image(image,path):
 path=Path(path)
 if path.suffix.lower() in ('.jpg','.jpeg'):
  alpha=np.array(image.convert('RGBA').getchannel('A'));assert alpha.min()>=200 and np.mean(alpha<255)<.005,'Unexpected transparent background'
  image.convert('RGB').save(path,quality='high',optimize=True,progressive=False)
 else:
  options=[]
  for mode in [image.mode]:
   buf=io.BytesIO();image.convert(mode).save(buf,format='PNG',optimize=True,compress_level=9);options.append(buf.getvalue())
  result=min(options,key=len)
  if path.exists() and len(path.read_bytes())<len(result) and Image.open(path).convert('RGBA').tobytes()==image.convert('RGBA').tobytes():return
  path.write_bytes(result)
def rewrite(v,mapping):
 if isinstance(v,str):return mapping.get(v.replace('\\','/'),v)
 if isinstance(v,list):return [rewrite(x,mapping) for x in v]
 if isinstance(v,dict):return {k:rewrite(x,mapping) for k,x in v.items()}
 return v
def main():
 if REPORT.exists():
  report=read(REPORT)
  if '--verify' not in sys.argv:raise SystemExit('Compression already applied. Use --verify to check saved outputs; future imports use save_runtime_image().')
  for a in report['assets']:
   p=ROOT/a['asset'];assert digest(p)==a['sha256'] and read(Path(str(p)+'.meta'))['uuid']==a['uuid'] and list(Image.open(p).size)==a['size'],p
  print('PASS compressed image hashes, dimensions and UUIDs:',len(report['assets']));return
 backgrounds=sorted(p for p in (ROOT/'assets/bundles').rglob('*.png') if 'backgrounds' in p.parts)
 ui=[ROOT/'assets/bundles/Main_UI/UI/textures',ROOT/'assets/bundles/Main_UI/characters',ROOT/'assets/bundles/ui-gameplay/textures']
 pngs=sorted(set(p for folder in ui for p in folder.rglob('*.png'))-set(backgrounds));entries=[];mapping={}
 for p in [*pngs,*backgrounds]:
  relative=p.relative_to(ROOT);b=BACK/relative;b.parent.mkdir(parents=True,exist_ok=True)
  if not b.exists():shutil.copy2(p,b);shutil.copy2(Path(str(p)+'.meta'),Path(str(b)+'.meta'))
  im=Image.open(b).convert('RGBA');before=b.stat().st_size;meta=read(Path(str(p)+'.meta'));uuid=meta['uuid'];source_pixels=im.tobytes()
  q=p.with_suffix('.jpg') if p in backgrounds else p
  if q!=p:assert not q.exists(),q
  save_runtime_image(im,q)
  if q!=p:
   Path(str(p)+'.meta').rename(Path(str(q)+'.meta'));p.unlink();mapping[relative.as_posix()]=q.relative_to(ROOT).as_posix()
   meta['userData']['hasAlpha']=False;meta['files']=[x.replace('.png','.jpg') for x in meta['files']];write(Path(str(q)+'.meta'),meta)
   decoded=Image.open(q);assert decoded.quantization==dict(enumerate(JpegPresets.presets['high']['quantization']))
   error=np.array(im.convert('RGB')).astype(float)-np.array(decoded.convert('RGB')).astype(float);mse=float(np.mean(error**2));psnr=float(10*np.log10(255**2/mse));assert psnr>=32,(q,psnr)
  else:assert Image.open(q).convert('RGBA').tobytes()==source_pixels
  assert Image.open(q).size==im.size and read(Path(str(q)+'.meta'))['uuid']==uuid
  entries.append({'before':relative.as_posix(),'asset':q.relative_to(ROOT).as_posix(),'uuid':uuid,'size':list(im.size),'beforeBytes':before,'afterBytes':q.stat().st_size,'savedBytes':before-q.stat().st_size,'lossless':q==p,'psnr':psnr if q!=p else None,'sha256':digest(q)})
 formats=ROOT/'configs/assets/image-formats.json';old=read(formats) if formats.exists() else {'backgrounds':{}};old['backgrounds'].update(mapping);old.update(jpegPreset='high',jpegEncoder='Pillow/libjpeg; Photoshop-compatible High tables, not native Photoshop export',requestedPhotoshopQuality=8,png='lossless optimize level 9');write(formats,old)
 catalog=ROOT/'configs/ui/asset-catalog.json';c=read(catalog)
 for row in c['assets']:
  if row['asset'] in mapping:
   row.setdefault('aliases',[]).append(row['asset']);row['asset']=mapping[row['asset']];row['path']=str(Path(row['path']).with_suffix('.jpg')).replace('\\','/')
  row['sha256']=digest(ROOT/row['asset'])
 write(catalog,c)
 for base in [ROOT/'assets',ROOT/'configs',ROOT/'outputs/UI_主页关联页面重绘_v3',ROOT/'outputs/UI_结算重绘图集_v2']:
  for p in base.rglob('*.json'):
   if p in (catalog,formats):continue
   original=read(p);new=rewrite(original,mapping)
   if new!=original:write(p,new)
 # Refresh image hashes and meta guards in the art delivery manifests.
 import runpy
 helper=runpy.run_path(str(ROOT/'tools/redraw-home-ui-atlases.py'))
 manifest=ROOT/'outputs/UI_主页关联页面重绘_v3/manifest.json';m=read(manifest)
 for g in m['groups']:
  for cell in g['cells']:
   for t in cell['targets']:t['metaHashStable']=helper['meta_fingerprint'](read(Path(str(ROOT/t['asset'])+'.meta')),t.get('created',False))
 write(manifest,m)
 for p in [ROOT/'outputs/UI_主页关联页面重绘_v3/replacement-report.json',ROOT/'outputs/UI_结算重绘图集_v2/裁切替换报告.json']:
  r=read(p)
  for a in r['assets']:a['sha256']=digest(ROOT/a['asset'])
  write(p,r)
 report={'pngCount':len(pngs),'jpgBackgroundCount':len(backgrounds),'beforeBytes':sum(e['beforeBytes'] for e in entries),'afterBytes':sum(e['afterBytes'] for e in entries),'jpegPreset':old,'assets':entries,'backup':BACK.relative_to(ROOT).as_posix()};report['savedPercent']=round(100*(1-report['afterBytes']/report['beforeBytes']),2);write(REPORT,report)
 print(json.dumps({k:v for k,v in report.items() if k not in ('assets','jpegPreset')},ensure_ascii=False))
if __name__=='__main__':main()
