from pathlib import Path
import json,sys,math
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1];r=json.loads((ROOT/'docs/generated/warehouse-import.json').read_text(encoding='utf-8'));out=ROOT/'outputs/新仓库_补全重建_20261218'
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',15)
assets=[a for a in r['assets'] if a['assetKey'].startswith('props/')];cw,ch=210,170;cols=6
sheet=Image.new('RGB',(cols*cw,math.ceil(len(assets)/cols)*ch),(40,49,58));d=ImageDraw.Draw(sheet)
for i,a in enumerate(assets):
 x=i%cols*cw;y=i//cols*ch
 for yy in range(y,y+132,12):
  for xx in range(x,x+cw,12):d.rectangle((xx,yy,xx+11,yy+11),fill=(72,82,92) if (xx//12+yy//12)%2 else (88,98,108))
 im=Image.open(ROOT/'assets/bundles/LevelPart/level-warehouse'/(a['path']+'.png')).convert('RGBA');im.thumbnail((190,122),Image.Resampling.LANCZOS);sheet.paste(im,(x+(cw-im.width)//2,y+(132-im.height)//2),im);d.text((x+4,y+139),a['assetKey'].split('/')[-1],font=font,fill=(240,237,220))
sheet.save(out/'完整共享素材总览.jpg',quality=94)
print('Exported contact sheet:',len(assets),'shared prop masters')
