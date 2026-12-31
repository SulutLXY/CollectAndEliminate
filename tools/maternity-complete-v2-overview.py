"""Build a labeled review contact sheet from the 126 complete object masters."""
from pathlib import Path
import json,math
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[1];O=R/'outputs/Level006_产科失物招领_完整道具重绘'
items=json.loads((O/'完整重绘切图清单.json').read_text(encoding='utf-8'))['items']
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',15);W,H=260,246;cols=8
board=Image.new('RGB',(W*cols,math.ceil(len(items)/cols)*H),(229,233,237));draw=ImageDraw.Draw(board)
for j,art in enumerate(items):
    x=j%cols*W;y=j//cols*H
    draw.rectangle((x+3,y+3,x+W-4,y+H-4),fill=(243,241,235))
    im=Image.open(R/art['masterPNG']).convert('RGBA');im.thumbnail((W-26,H-64));board.paste(im,(x+(W-im.width)//2,y+10+(H-64-im.height)//2),im)
    name=art['name'];label=f'{art["index"]:03d} '+name
    if len(label)>16:label=label[:16]+'\n'+label[16:]
    draw.multiline_text((x+10,y+H-47),label,font=font,fill=(35,42,49),spacing=2)
board.save(O/'全部126道具总览.png',optimize=True)
print('Saved complete 126-object review overview.')
