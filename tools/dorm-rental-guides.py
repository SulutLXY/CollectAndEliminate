"""Original furniture-level orthographic constructions for two new horror scenes."""
import json,math
from pathlib import Path

# Reuse only definitions, without executing the previous batch output loop.
engine={}
exec(compile(Path('tools/horror-perspective-v2.py').read_text(encoding='utf-8').split('\ndef build(name):')[0],'<orthographic-engine>','exec'),engine)
Scene=engine['Scene']
ROOT=Path('output/imagegen/dorm-rental-horror-20261211')

def bed(s,x,y,w,d,bunk=False):
    for xx in [x,x+w-.05]:
        for yy in [y,y+d-.05]: s.box(xx,yy,0,.05,.05,2.05 if bunk else .88)
    levels=[.43,1.5] if bunk else [.43]
    for i,z in enumerate(levels):
        s.box(x,y,z,w,d,.055,'bed_frame_'+str(i))
        s.box(x+.03,y+.03,z+.055,w-.06,d-.06,.12,'mattress_'+str(i))
        s.box(x+.1,y+.15,z+.175,w-.2,.38,.11)
        if bunk and i==1:
            for zz in [z+.32,z+.45]:
                s.box(x+w-.05,y+.12,zz,.035,d-.22,.035)
    if bunk:
        for xx in [x+.15,x+w-.2]: s.box(xx,y+d+.015,0,.035,.035,1.63)
        for zz in [.2,.5,.8,1.1,1.4]: s.box(x+.15,y+d+.015,zz,w-.32,.035,.035)
    else:
        s.box(x,y,0,w,.055,.87,'headboard')

def chair(s,x,y):
    s.table(x,y,.46,.48,.43,'chair_seat')
    s.box(x,y,.43,.46,.035,.46,'chair_back')

def window(s):
    s.poly([(0,1.0,1.4),(0,2.6,1.4),(0,2.6,2.6),(0,1.0,2.6)],'#f8f9f9')
    s.line([(0,1.8,1.4),(0,1.8,2.6)],width=2)
    s.line([(0,1.0,2.0),(0,2.6,2.0)],width=2)

def build(name,draft=False):
    s=Scene();window(s)
    if name=='dormitory':
        bed(s,.07,.7,.99,2.12,True)
        s.box(.8,.03,0,.63,.64,1.85,'shared_locker')
        s.line([(1.1,.679,.15),(1.1,.679,1.8)],width=2)
        s.table(1.65,.04,2.65,.73,.74,'shared_desk')
        s.box(1.67,.07,.74,.38,.25,.21)
        s.box(2.2,.18,.74,.5,.35,.025,'closed_laptop')
        s.box(3.25,.12,.74,.38,.3,.055,'books')
        for xx in [2.0,3.7]: s.box(xx,.45,.74,.11,.11,.17)
        s.box(2.3,.015,2.02,1.45,.11,.09,'fluorescent_fixture')
        chair(s,1.95,1.35);chair(s,3.2,1.35)
        s.table(2.1,3.25,.82,.64,.47,'foreground_stool_table')
        s.box(2.2,3.36,.47,.32,.25,.27,'clock_cage')
        s.ring((2.36,3.618,.61),.09,'xz',width=2)
        # Draft trial obstructs ladder approach; corrected trunk sits clear at front.
        tx,ty=(.1,2.88) if draft else (.5,3.95)
        s.box(tx,ty,0,.8,.53,.35,'footlocker')
        s.box(tx+.1,ty+.1,.35,.55,.32,.09,'folded_uniform')
        s.box(3.25,3.6,0,.55,.5,.48,'open_backpack')
        s.tray(1.25,4.6,.025,.58,.42)
        s.box(2.7,4.4,0,.32,.32,.42,'laundry_pail')
        for yy in [2.93,3.17,3.41]:s.box(1.18,yy,0,.12,.23,.055,'left_slipper')
    else:
        bed(s,.07,1.1,1.1,2.13)
        s.box(.08,.05,0,.68,.72,1.85,'wardrobe')
        s.line([(.42,.777,.08),(.42,.777,1.78)],width=2)
        s.table(1.0,.04,1.47,.73,.75,'writing_desk')
        s.box(1.34,.23,.75,.2,.18,.04,'desk_lamp_base')
        s.box(1.41,.28,.79,.025,.025,.3)
        s.box(1.28,.17,1.09,.28,.22,.08,'lamp_shade')
        s.box(1.83,.14,.75,.32,.28,.065,'desk_books')
        chair(s,1.6,1.2)
        s.box(2.8,.04,0,1.5,.73,.8,'kitchen_base')
        s.box(2.77,.01,.8,1.56,.79,.045,'kitchen_worktop')
        s.tray(2.88,.13,.845,.5,.45)
        s.box(3.6,.15,.845,.4,.4,.045,'single_cooker')
        s.box(3.69,.23,.89,.2,.2,.22)
        # Explicit masters for wall additions: don't let detail generation invent a new view.
        for zz in [1.57,1.92]:
            s.box(2.45,.015,zz,1.25,.22,.035,'wall_shelf_'+str(zz))
        s.box(1.55,.015,1.98,.65,.04,.08,'wall_hook_rail')
        # Compact sofa, oriented to the same room axes as bed and table.
        s.box(3.02,2.0,0,1.22,.67,.38,'sofa_base')
        s.box(3.02,2.0,.38,1.22,.1,.44,'sofa_back')
        for xx in [3.02,4.12]:s.box(xx,2.1,.38,.12,.55,.17)
        s.box(3.17,2.15,.38,.43,.45,.1,'sofa_cushion1')
        s.box(3.65,2.15,.38,.43,.45,.1,'sofa_cushion2')
        ty=2.2 if draft else 3.2
        s.table(1.85,ty,1.3,.78,.43,'coffee_table')
        s.box(1.97,ty+.1,.43,.33,.26,.13,'red_telephone')
        s.box(2.45,ty+.12,.43,.32,.3,.03,'rent_notebook')
        s.ring((2.8,ty+.52,.445),.105,'xy',width=2)
        s.box(.53,4.05,0,.6,.55,.48,'soft_bag')
        s.box(3.55,3.5,0,.58,.6,.42,'box_stack')
        s.box(3.6,3.55,.42,.48,.47,.25)
        for xx in [1.5,1.75]:s.box(xx,4.6,0,.16,.3,.07,'shoe')
        s.box(2.7,4.6,0,.4,.4,.5,'laundry_basket')
    return s

for name in ['dormitory','rental']:
    folder=ROOT/name;folder.mkdir(parents=True,exist_ok=True)
    Scene().render(folder/'01-perspective-guide.png',True)
    build(name,True).render(folder/'02-structure-draft.png')
    s=build(name);s.render(folder/'03-structure-corrected.png')
    for item in s.checks:
        q=item['top_corners'];slopes=[]
        for i in range(4):
            a,b=q[i],q[(i+1)%4];slopes.append((b[1]-a[1])/(b[0]-a[0]))
        assert max(abs(abs(v)-.5) for v in slopes)<1e-8
        item['slopes']=slopes
    correction='Footlocker moved from (.1,2.88) to (.5,3.95), clearing ladder approach.' if name=='dormitory' else 'Coffee table y2.2 to3.2, resolving overlap with sofa footprint.'
    (folder/'construction-checks.json').write_text(json.dumps({'elevation':30,'azimuth':45,'axis_slopes':[.5,-.5],'actual_layout_correction':correction,'projected_furniture':s.checks,'scope':'Exact checks apply to original geometry, not automatically to generated artwork.'},indent=2),encoding='utf-8')
print('Built two original perspective guides, draft layouts, corrected furniture structures and checks.')
