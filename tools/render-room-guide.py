"""Rasterize a NEW mathematical construction diagram, not an edit of artwork."""
import json
import math
import sys
from pathlib import Path
from PIL import Image, ImageDraw

folder = Path(sys.argv[1])
image = Image.new('RGB', (1080, 1600))
draw = ImageDraw.Draw(image)
top, bottom = (96, 106, 196), (161, 153, 235)
for y in range(1600):
    t = y / 1599
    draw.line((0, y, 1080, y), fill=tuple(round(a*(1-t)+b*t) for a,b in zip(top,bottom)))
for row in range(10):
    for col in range(6):
        x, y = 30+col*220+(row%2)*100, 50+row*180
        draw.line([(x,y),(x+13,y-7),(x+23,y-5),(x+30,y-18),(x+45,y-20),(x+55,y-9),(x+64,y-9),(x+75,y),(x+61,y+8),(x+44,y+6),(x+30,y+12),(x+15,y+7),(x,y)], fill=(146,151,220),width=3,joint='curve')
ink = '#302b43'
for c in json.loads((folder/'home-room-v5-geometry.commands.json').read_text()):
    kind = c['type']
    if kind in ('polygon','line'):
        pts = [tuple(p) for p in c['points']]
        if kind == 'polygon':
            draw.polygon(pts, fill=c['fill'])
            pts.append(pts[0])
        draw.line(pts, fill=c['stroke'], width=max(1,round(c['width'])),joint='curve')
    elif kind == 'lamp':
        x,y = c['x'],c['y']
        draw.line((x,y-47,x,y-29),fill=ink,width=4)
        draw.ellipse((x-28,y-35,x+28,y+35),fill='#f3bd65',outline=ink,width=4)
        draw.line((x,y-31,x,y+31),fill='#cc8a52',width=2)
        draw.line((x,y+35,x,y+57),fill='#bd6564',width=5)
    elif kind == 'rabbit':
        x,y = c['x'],c['y']
        draw.ellipse((x-50,y-10,x+50,y+10),fill='#696386')
        for dx in [-17,17]:
            draw.ellipse((x+dx-17,y-17,x+dx+17,y+1),fill='#efdfbc',outline=ink,width=3)
        draw.polygon([(x-31,y-75),(x-39,y-18),(x+39,y-18),(x+31,y-75)],fill='#43517d',outline=ink,width=3)
        draw.ellipse((x-37,y-221,x-8,y-142),fill='#f2e2bf',outline=ink,width=4)
        draw.ellipse((x+10,y-194,x+57,y-152),fill='#f2e2bf',outline=ink,width=4)
        draw.ellipse((x-57,y-167,x+57,y-65),fill='#f2e2bf',outline=ink,width=4)
        for dx in [-23,23]:
            draw.ellipse((x+dx-20,y-140,x+dx+20,y-100),fill='#fff5dc',outline=ink,width=3)
            spiral = []
            for n in range(160):
                a = n/159*math.pi*5
                r = 1+n/159*14
                spiral.append((x+dx+r*math.cos(a),y-120+r*math.sin(a)))
            draw.line(spiral,fill='#cd6765',width=3)
        for dx in [-40,40]:
            draw.ellipse((x+dx-9,y-103,x+dx+9,y-85),fill='#d88a7e')
        draw.ellipse((x-6,y-99,x+6,y-77),fill='#cd7a7a',outline=ink,width=2)
        draw.line([(x-10,y-68),(x,y-52),(x+10,y-68)],fill='#e7cc99',width=3)
image.save(folder/'home-room-v5-geometry.png')
