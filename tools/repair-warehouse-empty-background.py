"""Composite the selected table/floor repair only; lock the fixed upper room."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFilter
import numpy as np,json,hashlib
R=Path(__file__).resolve().parents[1];O=R/'outputs/新仓库_逐件修复_20261218'
original=Image.open(O/'导入前备份/level-warehouse/textures/shared/backgrounds/空房背景.png').convert('RGBA')
candidate=Image.open(O/'空房背景_补绘候选.png').convert('RGBA');assert candidate.size==original.size==(1254,1254)
mask=Image.new('L',original.size);d=ImageDraw.Draw(mask)
d.polygon([(175,763),(620,631),(704,647),(786,704),(1067,775),(1070,1100),(631,1245),(173,1040)],fill=255)
d.ellipse((1003,1141,1085,1204),fill=255);d.ellipse((1179,969,1248,1040),fill=255)
mask=mask.filter(ImageFilter.GaussianBlur(2));result=Image.composite(candidate,original,mask)
# Keep the part of the fixed gray case that is visible behind the left table rim.
case=Image.new('L',original.size);cd=ImageDraw.Draw(case);cd.polygon([(213,781),(246,766),(277,771),(278,776),(237,790),(213,797)],fill=255)
result=Image.composite(original,result,case)
assert np.array_equal(np.array(result)[:600],np.array(original)[:600])
result.save(O/'空房背景_局部修复.png');mask.save(O/'空房背景_补绘区域.png')
(O/'空房背景_修复记录.json').write_text(json.dumps({'candidate':'空房背景_补绘候选.png','selected':'空房背景_局部修复.png','mask':'空房背景_补绘区域.png','nativeSize':[1254,1254],'upper600PixelsExactlyRetained':True,'scope':'工作台完整金属面、下层架、桌腿、地面拼补断边和纸箱残角','upperOriginalSHA256':hashlib.sha256(np.array(original)[:600].tobytes()).hexdigest(),'backgroundRedrawnLocally':True},ensure_ascii=False,indent=2),encoding='utf-8')
print('Background local repair selected; upper 600 rows unchanged, no resizing.')
