"""Read the live prefab, render its authored geometry and prepare visual review boards."""
from pathlib import Path
import collections,hashlib,json,math,shutil
import numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[1];B=R/'assets/bundles/LevelPart/level-kitchen'
PF=B/'prefabs/chapters/Level004.prefab';O=R/'outputs/Level004_预设整理与30度正交修正';O.mkdir(exist_ok=True)
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def write(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
report=read(R/'docs/generated/kitchen-import.json');pf=read(PF);root=pf[pf[0]['data']['__id__']]
snapshot=O/('用户当前预设快照_'+sha(PF)[:12])
if not snapshot.exists():
    snapshot.mkdir();shutil.copytree(B,snapshot/'level-kitchen')
    for name in ['docs/generated/kitchen-import.json','configs/levels/chapters/chapter-04.json','configs/levels/kitchen-collection.json','configs/art/kitchen-sprite-revision.json','configs/campaigns/human-unclaimed-v2/assets.json']:
        dest=snapshot/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(R/name,dest)
    shutil.copytree(R/'configs/campaigns/human-unclaimed-v2/levels/level-004',snapshot/'production-level-004')
meta={}
for png in (B/'textures').rglob('*.png'):
    m=read(Path(str(png)+'.meta'));meta[m['uuid']+'@f9941']=png
known={a['spriteFrame']:a for a in report['assets']};oldrows={r['id']:r for r in report['layers']+report.get('furniture',[])}
rows=[];visited=set();canvas=Image.new('RGBA',(2000,2000));font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',16)
def walk(index,parent,active=True):
    assert index not in visited;visited.add(index);node=pf[index];active=active and node.get('_active',True)
    cs=[pf[r['__id__']] for r in node['_components']];t=next((c for c in cs if c['__type__']=='cc.UITransform'),None)
    angle=math.radians(node['_euler']['z']);c,s=math.cos(angle),math.sin(angle);sc=node['_lscale'];pos=node['_lpos']
    local=np.array([[c*sc['x'],-s*sc['y'],pos['x']],[s*sc['x'],c*sc['y'],pos['y']],[0,0,1.]])
    transform=parent@local;b=next((c for c in cs if c.get('role')),None);sprite=next((c for c in cs if c['__type__']=='cc.Sprite'),None)
    if sprite and sprite.get('_spriteFrame'):
        frame=sprite['_spriteFrame']['__uuid__'];png=meta[frame];asset=known[frame];im=Image.open(png).convert('RGBA');w,h=t['_contentSize']['width'],t['_contentSize']['height'];anchor=t['_anchorPoint']
        # Pixel coordinates of each sprite to 2000px screen coordinates.
        tolocal=np.array([[w/im.width,0,-anchor['x']*w],[0,-h/im.height,(1-anchor['y'])*h],[0,0,1.]])
        toscreen=np.array([[1,0,1000],[0,-1,1000],[0,0,1.]])@transform@tolocal
        corners=toscreen@np.array([[0,im.width,im.width,0],[0,0,im.height,im.height],[1,1,1,1]])
        box=[float(corners[0].min()),float(corners[1].min()),float(np.ptp(corners[0])),float(np.ptp(corners[1]))]
        if active:
            inverse=np.linalg.inv(toscreen);warped=im.transform((2000,2000),Image.Transform.AFFINE,tuple(inverse[:2,:].ravel()),Image.Resampling.BICUBIC);canvas.alpha_composite(warped)
        row=dict(id=b['id'] if b else None,role=b['role'] if b else 'decoration',assetKey=b['assetKey'] if b else asset['assetKey'],nodeName=node['_name'],nodeIndex=index,active=active,
            frame=frame,file=png.relative_to(R).as_posix(),textureSize=list(im.size),size=[w,h],box=box,matrix=toscreen.tolist(),
            position=node['_lpos'],rotation=node['_euler'],scale=node['_lscale'],asset=asset,prior=oldrows.get(b['id'],{}) if b else {})
        rows.append(row)
    for child in node['_children']:walk(child['__id__'],transform,active)
walk(pf[0]['data']['__id__'],np.eye(3));canvas.convert('RGB').save(O/'用户当前预设_实际摆放.png')
items=[r for r in rows if r['role']=='item'];grouped=collections.defaultdict(list)
for row in items:grouped[row['assetKey'].split('/')[1]].append(row)
for kind,members in grouped.items():
    for batch in range(math.ceil(len(members)/12)):
        rr=members[batch*12:(batch+1)*12];board=Image.new('RGB',(1400,math.ceil(len(rr)/4)*290),(232,237,241));d=ImageDraw.Draw(board)
        for j,r in enumerate(rr):
            im=Image.open(R/r['file']).convert('RGBA');s=min(285/im.width,205/im.height);im=im.resize((round(im.width*s),round(im.height*s)),Image.Resampling.LANCZOS);x=j%4*350;y=j//4*290;board.paste(im,(x+(350-im.width)//2,y+(215-im.height)//2),im)
            d.text((x+7,y+223),r['nodeName'][:22],font=font,fill=(25,35,40));d.text((x+7,y+250),f"{r['id']} | {r['size'][0]:.0f}×{r['size'][1]:.0f}",font=font,fill=(80,90,100))
        board.save(O/f'当前道具检查_{kind}_{batch+1:02d}.png')
    sheet=Image.new('RGB',(1500,math.ceil(len(members)/5)*230),(232,237,241));d=ImageDraw.Draw(sheet)
    for j,r in enumerate(members):
        im=Image.open(R/r['file']).convert('RGBA');im.thumbnail((280,175));x=j%5*300;y=j//5*230;sheet.paste(im,(x+(300-im.width)//2,y+(180-im.height)//2),im);d.text((x+5,y+187),r['nodeName'][:19],font=font,fill=(30,40,45))
    sheet.save(O/f'保留素材_{kind}_总览.png')
write(O/'当前预设与素材清单.json',dict(prefab=PF.relative_to(R).as_posix(),prefabSHA256=sha(PF),snapshot=snapshot.relative_to(R).as_posix(),sceneSize=[2000,2000],rows=rows,
    collectibles=len(items),stock=dict(collections.Counter(r['assetKey'].split('/')[1] for r in items))))
print(json.dumps(dict(prefabProps=len(items),textureRefs=len(rows),stock=dict(collections.Counter(r['assetKey'].split('/')[1] for r in items)),snapshot=snapshot.relative_to(R).as_posix()),ensure_ascii=False),flush=True)
