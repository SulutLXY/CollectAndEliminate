"""Original mathematical construction diagrams, not edits of raster artwork."""
import json, math
from pathlib import Path
from PIL import Image, ImageDraw

ROOT=Path('output/imagegen/non-q-horror-20261211')
S=170.0; C=math.sqrt(.5)
def p(v,ox=580):
    x,y,z=v
    return (ox+S*C*(x-y),250+S*(C*.5*(x+y)-math.cos(math.pi/6)*z))
def corners(b):
    x,y,z,w,d,h=b
    return [(x,y,z),(x+w,y,z),(x+w,y+d,z),(x,y+d,z),(x,y,z+h),(x+w,y,z+h),(x+w,y+d,z+h),(x,y+d,z+h)]
edges=[(0,1),(1,2),(2,3),(3,0),(4,5),(5,6),(6,7),(7,4),(0,4),(1,5),(2,6),(3,7)]
scenes={
 'hospital': [('rear_worktop',[.3,.3,.8,3.0,1.0,.1]),('medicine_cabinet',[.1,2.3,0,.8,1.2,1.9]),('trolley',[2.7,3.4,0,1.2,.8,.75]),('gurney',[.3,3.8,0,1.0,2.0,.65]),('foreground_tray',[2.2,5.4,0,1.1,.7,.2])],
 'paper_shop': [('rear_counter',[.3,.3,0,3.0,1.0,.9]),('shelf',[.1,2.3,0,.8,1.2,1.9]),('paper_prop_support',[2.2,2.2,0,.8,.8,1.1]),('box_stack',[.4,4.1,0,1.1,1.1,.8]),('front_workbench',[2.5,4.4,0,1.4,.9,.5])],
 'laundry': [('washer_A',[.3,.3,0,1.25,1.0,1.1]),('washer_B',[1.65,.3,0,1.25,1.0,1.1]),('rear_shelf',[.1,2.3,0,.8,1.2,1.8]),('folding_table',[2.7,3.5,0,1.2,.9,.75]),('laundry_bin',[.5,4.1,0,1.1,1.0,.75]),('foreground_tray',[2.0,5.5,0,1.0,.7,.2])]
}
for name,objs in scenes.items():
    folder=ROOT/name; folder.mkdir(parents=True,exist_ok=True)
    for stage,ox,blocks in [('01-perspective-guide',580,False),('02-structure-draft',640,True),('03-structure-corrected',580,True)]:
        im=Image.new('RGB',(1024,1024),'white'); d=ImageDraw.Draw(im)
        for i in range(17):
            t=i/2
            for a,b in [((t,0,0),(t,8,0)),((0,t,0),(8,t,0))]:
                d.line([p(a,ox),p(b,ox)],fill='#dce5ee',width=1)
        for a,b in [((0,0,0),(8,0,0)),((0,0,0),(0,8,0)),((0,0,0),(0,0,4))]:
            d.line([p(a,ox),p(b,ox)],fill='#9faec0',width=2)
        if blocks:
            for label,b in sorted(objs,key=lambda o:o[1][0]+o[1][1]):
                q=[p(v,ox) for v in corners(b)]
                for f,col in [([0,1,5,4],'#eeece8'),([1,2,6,5],'#dedfdd'),([4,5,6,7],'#faf8f2')]:
                    d.polygon([q[k] for k in f],fill=col)
                for a,k in edges:d.line([q[a],q[k]],fill='#5e646c',width=2)
        im.save(folder/(stage+'.png'))
    err=0
    for label,b in objs:
        q=[p(v) for v in corners(b)]
        for a,k in edges:
            dx=q[k][0]-q[a][0]; dy=q[k][1]-q[a][1]
            err=max(err,abs(dx) if abs(dx)<1e-8 else abs(abs(dy/dx)-.5))
    assert err<1e-8
    (folder/'perspective-review.json').write_text(json.dumps({'camera_elevation':30,'camera_azimuth':45,'axis_slopes':[.5,-.5],'construction_axis_error':err,'crop_correction':'Origin x640 to580 increases right-side clearance; projection unchanged.','limit':'Exact check covers construction only; generated artwork may drift.','objects':objs},ensure_ascii=False,indent=2),encoding='utf-8')
print('Created perspective, structure draft and corrected construction for three scenes.')
