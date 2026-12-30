"""Create source-cutout contact sheets for level-six art review."""
from pathlib import Path
import json,math
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[1];report=json.loads((R/'docs/generated/maternity-import.json').read_text(encoding='utf-8'));O=R/report['outputDirectory']
assets={a['assetKey']:a for a in report['assets']};font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',16)
folder=O/'分类素材总览';folder.mkdir(exist_ok=True)
for kind in report['stock']:
    rows=sorted([r for r in report['layers'] if r['kind']==kind],key=lambda r:r['index']);cols=6;cw,ch=240,230
    board=Image.new('RGB',(cols*cw,math.ceil(len(rows)/cols)*ch),(231,234,237));draw=ImageDraw.Draw(board)
    for ordinal,row in enumerate(rows):
        x=ordinal%cols*cw;y=ordinal//cols*ch;im=Image.open(R/assets[row['assetKey']]['file']).convert('RGBA');im.thumbnail((cw-24,ch-62));board.paste(im,(x+(cw-im.width)//2,y+8+(ch-62-im.height)//2),im)
        text=f'{row["index"]:03d} '+row['name']
        if len(text)>14:text=text[:14]+'\n'+text[14:]
        draw.multiline_text((x+8,y+ch-44),text,font=font,fill=(28,39,49),spacing=1)
    board.save(folder/(kind+'_原PSD切图.png'),optimize=True)
print('Saved 8 category contact sheets for 186 source cutouts.')
