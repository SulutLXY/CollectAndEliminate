"""Verify native PNG pixels, PSD layer bounds/channels, and the fixed background."""
from pathlib import Path
import hashlib,json,sys
import numpy as np
from PIL import Image

R=Path(__file__).resolve().parents[1]
sys.path.append(str(R/'.tmp/ui_psd_libs'))
from psd_tools import PSDImage

O=R/'outputs/Level003_新版客厅_双图切图'
manifest=json.loads((O/'图层坐标与切图清单.json').read_text(encoding='utf-8'))
source=np.array(Image.open(O/manifest['sourceForeground']).convert('RGB'))
background=np.array(Image.open(O/manifest['sourceBackground']).convert('RGB'))
psd=PSDImage.open(O/'Level003_新版客厅_原尺寸分层.psd')
assert psd.size==tuple(manifest['canvas'])==(1254,1254)
foreground=next(layer for layer in psd if layer.name.startswith('20_'))
layers={int(layer.name.split('_')[0]):layer for layer in foreground.descendants() if not layer.is_group()}
assert len(layers)==len(manifest['rows'])
expected=set()
for row in manifest['rows']:
    path=R/row['png'];expected.add(path.resolve())
    rgba=np.array(Image.open(path).convert('RGBA'))
    x,y,w,h=row['box'];assert rgba.shape==(h,w,4)
    on=rgba[:,:,3]>0;assert on.any()
    assert np.array_equal(rgba[:,:,:3][on],source[y:y+h,x:x+w][on]),row['name']
    layer=layers[row['index']]
    assert (layer.left,layer.top,layer.width,layer.height)==(x,y,w,h),row['name']
    native=np.array(layer.topil().convert('RGBA'))
    assert np.array_equal(native[:,:,:3][on],rgba[:,:,:3][on]),row['name']
    # topil() exposes raw RGB here; the PSD transparency channel is returned
    # by the layer compositor, including fractional edge coverage.
    alpha=np.array(layer.composite(viewport=layer.bbox,force=True).convert('RGBA'))[:,:,3]
    assert np.array_equal(alpha,rgba[:,:,3]),row['name']
actual={path.resolve() for path in (O/'透明PNG').rglob('*.png')}
assert actual==expected
for layer in psd:
    if layer.name.startswith(('20_','99_')):layer.visible=False
assert np.array_equal(np.array(psd.composite(ignore_preview=True).convert('RGB')),background)
assert np.array_equal(np.array(Image.open(O/'关闭道具_图2背景校验.png').convert('RGB')),background)
report=dict(passed=True,canvas=[1254,1254],pngCount=len(expected),psdPropLayers=len(layers),
            psdLayerPositionsAndSizesMatchPNG=True,psdAlphaChannelsMatchPNG=True,
            visibleRGBEqualsInput=True,backgroundRGBEqualsImage2=True,
            resized=False,hiddenSurfacesReconstructed=False,
            partialCount=sum(row['partial'] for row in manifest['rows']),
            sourceSHA256={name:hashlib.sha256((O/name).read_bytes()).hexdigest() for name in (manifest['sourceForeground'],manifest['sourceBackground'])})
(O/'独立校验结果.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(report,ensure_ascii=False),flush=True)
