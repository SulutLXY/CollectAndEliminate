"""Original orthographic construction drawings; never reads or edits artwork pixels."""
import json, math
from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np

ROOT = Path('output/imagegen/non-q-horror-20261211-perspective-v2')
S = 185
C = math.sqrt(.5)
def project(p):
    x,y,z=p
    return (520+S*C*(x-y),420+S*(.5*C*(x+y)-math.sqrt(.75)*z))
def depth(p):
    return math.sqrt(.75)*C*(p[0]+p[1])+.5*p[2]
class Scene:
    def __init__(self): self.faces=[]; self.checks=[]
    def poly(self,pts,fill='#faf9f5',ink='#505660',width=2):
        self.faces.append((sum(depth(p) for p in pts)/len(pts),pts,fill,ink,width))
    def line(self,pts,ink='#68717b',width=1): self.poly(pts,None,ink,width)
    def box(self,x,y,z,w,d,h,tag=None):
        q=[(x,y,z),(x+w,y,z),(x+w,y+d,z),(x,y+d,z),(x,y,z+h),(x+w,y,z+h),(x+w,y+d,z+h),(x,y+d,z+h)]
        for f,col in [([1,2,6,5],'#e8e9e7'),([3,2,6,7],'#f2f1ed'),([4,5,6,7],'#fffefa')]: self.poly([q[i] for i in f],col)
        if tag:
            self.checks.append({'tag':tag,'top_corners':[project(q[i]) for i in [4,5,6,7]]})
    def ring(self,c,r,plane='xy',ink='#69717a',width=1):
        x,y,z=c; pts=[]
        for i in range(65):
            a=i*math.tau/64; u=r*math.cos(a); v=r*math.sin(a)
            pts.append((x+u,y+v,z) if plane=='xy' else (x+u,y,z+v))
        self.line(pts,ink,width)
    def shelf(self,x,y,w,d,h,levels=5,tag='shelf'):
        for xx in [x,x+w-.055]:
            for yy in [y,y+d-.055]: self.box(xx,yy,0,.055,.055,h)
        for i in range(levels): self.box(x,y,.12+i*(h-.14)/(levels-1),w,d,.045,tag+str(i))
    def table(self,x,y,w,d,h,tag='table'):
        for xx in [x+.035,x+w-.09]:
            for yy in [y+.035,y+d-.09]: self.box(xx,yy,0,.055,.055,h-.05)
        self.box(x,y,h-.05,w,d,.05,tag)
    def bottles(self,x,y,z,n=5):
        for i in range(n):
            xx=x+i*.14; self.box(xx,y,z,.09,.09,.17); self.box(xx+.02,y+.02,z+.17,.05,.05,.055)
    def tray(self,x,y,z,w,d):
        self.box(x,y,z,w,d,.025,'tray')
        for xx in [x,x+w-.025]: self.box(xx,y,z+.025,.025,d,.025)
        for yy in [y,y+d-.025]: self.box(x,yy,z+.025,w,.025,.025)
    def render(self,path,grid=False):
        im=Image.new('RGB',(1254,1254),'#ffffff'); dr=ImageDraw.Draw(im)
        def px(p): return tuple(v*1254/1024 for v in project(p))
        # Walls extend beyond the frame: no wall cap or exposed stage boundary.
        for pts,col in [([(0,0,0),(0,8,0),(0,8,7),(0,0,7)],'#fafafa'), ([(0,0,0),(8,0,0),(8,0,7),(0,0,7)],'#f6f7f7')]:
            dr.polygon([px(p) for p in pts],fill=col)
        for a,b in [((0,0,0),(8,0,0)),((0,0,0),(0,8,0)),((0,0,0),(0,0,7))]: dr.line([px(a),px(b)],fill='#8c99a8',width=2)
        for i in range(17):
            t=i*.5
            for a,b in [((t,0,0),(t,8,0)),((0,t,0),(8,t,0))]: dr.line([px(a),px(b)],fill='#d9e1ea' if grid else '#d9dadd',width=1)
        # Hidden surfaces use actual interpolated depth, not centroid painter order.
        rgb=np.asarray(im).copy(); zb=np.full((1254,1254),-1e20)
        def color(c): return tuple(int(c[i:i+2],16) for i in (1,3,5))
        def triangle(v,ds,col):
            lo=np.maximum(np.floor(np.min(v,axis=0)).astype(int),0)
            hi=np.minimum(np.ceil(np.max(v,axis=0)).astype(int),1253)
            if np.any(hi<lo): return
            xx,yy=np.meshgrid(np.arange(lo[0],hi[0]+1),np.arange(lo[1],hi[1]+1))
            a,b,c=v; den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
            if abs(den)<1e-10:return
            u=((b[1]-c[1])*(xx-c[0])+(c[0]-b[0])*(yy-c[1]))/den
            vv=((c[1]-a[1])*(xx-c[0])+(a[0]-c[0])*(yy-c[1]))/den
            w=1-u-vv; zz=u*ds[0]+vv*ds[1]+w*ds[2]
            view=zb[lo[1]:hi[1]+1,lo[0]:hi[0]+1]
            mask=(u>=-1e-8)&(vv>=-1e-8)&(w>=-1e-8)&(zz>=view)
            view[mask]=zz[mask]; rgb[lo[1]:hi[1]+1,lo[0]:hi[0]+1][mask]=col
        for _,pts,fill,_,_ in self.faces:
            if not fill:continue
            for i in range(1,len(pts)-1):
                tri=[pts[0],pts[i],pts[i+1]]
                triangle(np.array([px(p) for p in tri]),np.array([depth(p) for p in tri]),color(fill))
        for _,pts,fill,ink,width in self.faces:
            segments=list(zip(pts,pts[1:]+([pts[0]] if fill else [])))
            for a,b in segments:
                aa,bb=np.array(px(a)),np.array(px(b)); n=max(2,int(np.linalg.norm(bb-aa)*2)+1)
                t=np.linspace(0,1,n); xy=aa[None,:]*(1-t[:,None])+bb[None,:]*t[:,None]
                zz=depth(a)*(1-t)+depth(b)*t
                for dx,dy in [(0,0)]+([(1,0),(0,1)] if width>1 else []):
                    ix=np.rint(xy[:,0]).astype(int)+dx; iy=np.rint(xy[:,1]).astype(int)+dy
                    valid=(ix>=0)&(ix<1254)&(iy>=0)&(iy<1254)
                    ii=np.flatnonzero(valid); ii=ii[zz[ii]>=zb[iy[ii],ix[ii]]-.012]
                    rgb[iy[ii],ix[ii]]=color(ink)
        im=Image.fromarray(rgb)
        im.save(path)

def build(name):
    s=Scene()
    # Window and chart frames are on the actual wall planes.
    s.poly([(0,1.5,1.5),(0,3.3,1.5),(0,3.3,2.7),(0,1.5,2.7)],'#f5f6f6')
    s.line([(0,2.4,1.5),(0,2.4,2.7)],width=2)
    s.line([(0,1.5,2.1),(0,3.3,2.1)],width=2)
    for xx in [.8,1.5]: s.poly([(xx,0,1.7),(xx+.45,0,1.7),(xx+.45,0,2.3),(xx,0,2.3)],'#fffefa')
    s.shelf(.05,1.05,.58,1.35,1.95,5,'left_shelf')
    for j in range(4):
        z=.17+j*.45
        for k in range(3):
            yy=1.15+k*.33
            if name=='hospital': s.bottles(.2,yy,z,2)
            else: s.box(.16,yy,z,.35,.25,.17)
    if name=='hospital':
        s.box(.8,.06,0,3.65,.7,.83,'rear_counter')
        s.box(.77,.03,.83,3.71,.76,.055,'rear_worktop')
        for xx in [1.0,2.1,3.2]:
            s.line([(xx,.761,.15),(xx,.761,.78)],width=2)
            s.box(xx+.17,.766,.49,.13,.025,.035)
        s.box(.8,.05,1.12,3.65,.28,.05,'rear_shelf')
        s.bottles(1.0,.12,1.17,7)
        for xx in [2.3,3.1]: s.box(xx,.12,1.17,.55,.35,.3)
        s.box(2.8,.015,2.05,.55,.12,.24)
        for xx in [2.95,3.2]: s.ring((xx,.141,2.24),.105,'xz',width=2)
        # Foreground trolley has the same room axes as counter and cabinet.
        s.table(2.0,3.0,1.85,1.0,.85,'trolley_top')
        s.box(2.02,3.02,.22,1.81,.96,.04,'trolley_lower_shelf')
        for xx in [2.04,3.73]:
            for yy in [3.04,3.89]: s.box(xx,yy,0,.095,.095,.13)
        s.tray(2.1,3.5,.85,.6,.4)
        s.box(2.95,3.35,.85,.7,.5,.09)
        s.bottles(2.12,3.06,.85,3)
        s.box(2.7,3.04,.85,.34,.25,.22)
        s.box(2.8,3.08,.26,.5,.35,.25)
        s.bottles(2.1,3.15,.26,3)
        s.table(.05,3.1,1.05,2.5,.62,'gurney')
        s.box(.08,3.13,.62,.99,2.44,.12,'mattress')
    elif name=='paper_shop':
        s.box(1.15,.05,0,3.25,.72,.83,'rear_counter')
        s.box(1.12,.02,.83,3.31,.78,.05,'rear_worktop')
        for xx in [1.8,2.6,3.4]: s.line([(xx,.777,.12),(xx,.777,.78)],width=2)
        s.box(1.42,.24,.88,.19,.19,.04)
        s.box(1.47,.29,.92,.09,.09,.32)
        s.box(2.0,.2,.88,.15,.15,.22)
        s.box(2.55,.18,.88,.33,.27,.09)
        s.box(3.3,.14,.88,.5,.4,.13)
        # Slender adult-scale effigy construction, intentionally not a Q character.
        s.box(.75,.85,0,.42,.4,.04)
        for xx in [.85,1.02]: s.box(xx,.98,.04,.045,.045,.76)
        s.box(.8,.89,.8,.32,.17,.5)
        s.box(.86,.91,1.36,.19,.17,.25)
        for xx in [.73,1.13]: s.box(xx,.94,.84,.035,.035,.44)
        s.table(2.0,3.1,1.9,1.05,.8,'foreground_workbench')
        s.box(2.13,3.24,.8,.37,.33,.37,'paper_house')
        for xx in [2.17,2.32]:
            for zz in [.89,1.03]: s.box(xx,3.576,zz,.07,.01,.07)
        s.box(2.55,3.65,.8,.16,.3,.02,'paper_phone')
        s.box(3.25,3.5,.8,.33,.35,.025,'paper_stack')
        for xx in [2.78,3.02]: s.box(xx,3.25,.8,.12,.26,.065)
        s.table(2.9,1.5,.52,.55,.44,'chair_seat')
        s.box(2.9,1.5,.44,.52,.055,.5,'chair_back')
        s.box(.15,3.0,0,.62,.7,.55,'box_stack')
        s.box(.18,3.03,.55,.55,.6,.3)
    else:
        for i,x in enumerate([1.15,2.4]):
            s.box(x,.07,.05,1.12,.88,1.02,'washer_'+str(i))
            s.ring((x+.56,.957,.54),.31,'xz',width=2)
            s.ring((x+.56,.96,.54),.255,'xz',width=1)
            s.line([(x+.06,.959,.9),(x+1.06,.959,.9)],width=2)
            s.box(x+.8,.968,.94,.17,.015,.055)
        s.box(1.4,.02,1.85,1.85,.12,.11,'fluorescent_fixture')
        s.box(1.42,.15,1.07,.43,.35,.2)
        s.box(2.6,.18,1.07,.58,.4,.15)
        s.table(2.1,3.0,1.8,1.0,.8,'folding_table')
        s.box(2.24,3.1,.8,.5,.42,.1,'clothes_bundle')
        s.box(3.1,3.1,.8,.52,.45,.16,'towel_stack')
        s.box(2.7,3.63,.8,.3,.21,.06,'token_box')
        s.box(.2,3.15,0,.65,.75,.58,'laundry_bin')
        s.tray(.9,4.2,.02,.95,.64)
        s.ring((1.13,4.35,.24),.2,'xz',width=2)
        s.table(3.2,4.1,.4,.4,.42,'stool')
        s.box(2.65,4.5,0,.48,.4,.12,'tool_pouch')
    return s

for name in ['hospital','paper_shop','laundry']:
    folder=ROOT/name; folder.mkdir(parents=True,exist_ok=True)
    empty=Scene(); empty.render(folder/'01-perspective-guide.png',True)
    scene=build(name); scene.render(folder/'02-structure-corrected.png')
    for item in scene.checks:
        q=item['top_corners']; slopes=[]
        for i in range(4):
            a,b=q[i],q[(i+1)%4]; slopes.append((b[1]-a[1])/(b[0]-a[0]))
        item['slopes']=slopes
        assert max(abs(abs(v)-.5) for v in slopes)<1e-8
    (folder/'construction-checks.json').write_text(json.dumps({'elevation':30,'azimuth':45,'ground_slopes':[.5,-.5],'projected_furniture':scene.checks,'scope':'Only original construction geometry is numerically verified, not generated artwork.'},indent=2),encoding='utf-8')
print('Created three original furniture-level orthographic structures and coordinate checks.')
