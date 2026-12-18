"""Create original orthographic construction diagrams; never edit scene artwork."""
import json
import math
from pathlib import Path
from PIL import Image, ImageDraw

OUT = Path('output/imagegen/programmer-office-v1')
OUT.mkdir(parents=True, exist_ok=True)
SIZE = 1280
SCALE = 190.0
C = math.sqrt(0.5)
ELEVATION = math.radians(30)

def project(point, origin=(680, 280)):
    x, y, z = point
    return (origin[0] + SCALE*C*(x-y),
            origin[1] + SCALE*(C*math.sin(ELEVATION)*(x+y)-math.cos(ELEVATION)*z))

def corners(b):
    x,y,z,w,d,h = b
    return [(x,y,z),(x+w,y,z),(x+w,y+d,z),(x,y+d,z),
            (x,y,z+h),(x+w,y,z+h),(x+w,y+d,z+h),(x,y+d,z+h)]

EDGES = [(0,1),(1,2),(2,3),(3,0),(4,5),(5,6),(6,7),(7,4),(0,4),(1,5),(2,6),(3,7)]

def grid(draw, origin=(680,280)):
    for n in range(17):
        t = n/2
        for a,b in [((t,0,0),(t,8,0)),((0,t,0),(8,t,0))]:
            draw.line([project(a,origin),project(b,origin)], fill='#dce5ec',width=1)
    for a,b in [((0,0,0),(0,8,0)),((0,0,0),(8,0,0)),((0,0,0),(0,0,4))]:
        draw.line([project(a,origin),project(b,origin)],fill='#a4b6c6',width=2)
    for x,y in [(0,3),(0,5),(3,0),(5,0)]:
        draw.line([project((x,y,0),origin),project((x,y,4),origin)],fill='#d0dce5',width=1)

def box(draw, bounds, origin, filled=False, ink='#575f65'):
    pts=[project(p,origin) for p in corners(bounds)]
    if filled:
        for face,color in [([0,1,5,4],'#edece8'),([1,2,6,5],'#e1e2de'),([4,5,6,7],'#faf8f0')]:
            draw.polygon([pts[i] for i in face],fill=color)
    for a,b in EDGES:
        draw.line([pts[a],pts[b]],fill=ink,width=2)

def objects():
    result=[
        ('desktop',[.35,.30,.76,3.25,1.25,.12]),
        ('left_bookcase',[.10,2.5,0,.72,1.10,1.55]),
        ('low_drawer',[.18,3.9,0,.9,1.1,.52]),
        ('chair_seat',[1.82,1.95,.45,.80,.80,.10]),
        ('chair_back',[1.82,2.65,.55,.80,.10,.72]),
        ('pc_tower',[3.85,1.3,0,.55,.9,.95]),
        ('main_monitor',[1.30,.39,1.02,1.25,.08,.72]),
        ('monitor_stand',[1.84,.38,.88,.15,.26,.14]),
        ('secondary_monitor',[.52,.42,1.01,.55,.08,.75]),
        ('secondary_stand',[.72,.38,.88,.12,.25,.13]),
        ('keyboard',[1.35,.95,.88,1.05,.36,.04]),
        ('mouse',[2.65,1.02,.88,.25,.25,.07]),
        ('front_crate',[2.7,3.65,0,.8,.8,.4]),
        ('printer_stand',[3.75,3.55,0,.8,.85,.55]),
        ('printer',[3.82,3.62,.55,.65,.65,.32]),
        ('floor_box',[1.35,5.25,0,1.0,.8,.5]),
        ('tool_case',[3.15,5.20,0,.95,.7,.25]),
    ]
    for x in [.43,3.37]:
        for y in [.38,1.36]:
            result.append(('desk_leg',[x,y,0,.14,.14,.76]))
    for x in [1.88,2.45]:
        for y in [2.02,2.59]:
            result.append(('chair_support',[x,y,0,.08,.08,.45]))
    return result

def render(name, origin=(680,280), filled=False, blocks=False):
    im=Image.new('RGB',(SIZE,SIZE),'white')
    draw=ImageDraw.Draw(im)
    grid(draw,origin)
    if blocks:
        for label,b in sorted(objects(),key=lambda item:item[1][0]+item[1][1]):
            box(draw,b,origin,filled=filled)
    else:
        for a,b,color in [((0,0,0),(2,0,0),'#c67f66'),((0,0,0),(0,2,0),'#699c91'),((0,0,0),(0,0,1.8),'#7d85bd')]:
            draw.line([project(a,origin),project(b,origin)],fill=color,width=4)
    im.save(OUT/name)

render('01-perspective-guide.png')
render('02-structure-draft.png',origin=(750,280),blocks=True)
render('03-structure-corrected.png',filled=True,blocks=True)

# Check the construction's actual coordinates, rather than its textual camera label.
max_error=0.0
for label,b in objects():
    pts=[project(p) for p in corners(b)]
    for a,k in EDGES:
        dx=pts[k][0]-pts[a][0]
        dy=pts[k][1]-pts[a][1]
        error=abs(dx) if abs(dx)<1e-8 else abs(abs(dy/dx)-.5)
        max_error=max(max_error,error)
assert max_error<1e-8
review={
    'projection':'orthographic', 'elevation_degrees':30,'azimuth_degrees':45,
    'canvas':[SIZE,SIZE],'ground_axis_slopes':[.5,-.5],
    'ground_axis_angles_degrees':[math.degrees(math.atan(.5)),-math.degrees(math.atan(.5))],
    'origin_draft':[750,280],'origin_corrected':[680,280],
    'correction':'Shifted camera crop 70 pixels left so the right desk/printer/PC group has more frame clearance; projection itself is unchanged and no invented convergence error is claimed.',
    'maximum_edge_axis_error':max_error,
    'limit':'The numerical check applies to these construction diagrams only; generated formal line art must be visually checked again.',
    'objects':[{'id':label,'bounds':b,'projected_vertices':[project(p) for p in corners(b)]} for label,b in objects()]
}
(OUT/'perspective-review.json').write_text(json.dumps(review,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'folder':str(OUT),'axis_error':max_error,'diagram_count':3}))
