"""Inventory the reachable user-authored Level003 hierarchy before art cleanup."""
from pathlib import Path
import collections,hashlib,json,math,shutil
import numpy as np
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[1];B=R/'assets/bundles/LevelPart/level-livestream';PF=B/'prefabs/chapters/Level003.prefab';O=R/'outputs/Level003_预设清理与衣物拆分';O.mkdir(exist_ok=True)
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def write(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
report=read(R/'docs/generated/livestream-import.json');pf=read(PF);root=pf[pf[0]['data']['__id__']];ui=next(pf[r['__id__']] for r in root['_components'] if pf[r['__id__']]['__type__']=='cc.UITransform');W,H=[ui['_contentSize'][k] for k in ('width','height')]
snapshot=O/('用户当前预设快照_'+sha(PF)[:12])
if not snapshot.exists():
    snapshot.mkdir();shutil.copytree(B,snapshot/'level-livestream')
    for name in ['docs/generated/livestream-import.json','docs/generated/campaign-100/audit.json','configs/levels/chapters/chapter-03.json','configs/levels/livestream-collection.json','configs/art/livestream-sprite-revision.json','configs/campaigns/human-unclaimed-v2/assets.json']:
        dest=snapshot/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(R/name,dest)
    shutil.copytree(R/'configs/campaigns/human-unclaimed-v2/levels/level-003',snapshot/'production-level-003')
known={a['spriteFrame']:a for a in report['assets']};oldrows={r['id']:r for r in report['layers']};meta={}
for png in (B/'textures').rglob('*.png'):
    m=read(Path(str(png)+'.meta'));meta[m['uuid']+'@f9941']=png
visited=set();rows=[];canvas=Image.new('RGBA',(W,H))
def walk(i,parent,active=True):
    assert i not in visited;visited.add(i);n=pf[i];active=active and n.get('_active',True);cs=[pf[r['__id__']] for r in n['_components']];t=next((c for c in cs if c['__type__']=='cc.UITransform'),None);b=next((c for c in cs if c.get('role')),None);sprite=next((c for c in cs if c['__type__']=='cc.Sprite'),None)
    angle=math.radians(n['_euler']['z']);c,s=math.cos(angle),math.sin(angle);pos=n['_lpos'];scale=n['_lscale'];local=np.array([[c*scale['x'],-s*scale['y'],pos['x']],[s*scale['x'],c*scale['y'],pos['y']],[0,0,1.] ]);transform=parent@local
    if sprite and sprite.get('_spriteFrame'):
        frame=sprite['_spriteFrame']['__uuid__'];png=meta[frame];im=Image.open(png).convert('RGBA');w,h=[t['_contentSize'][k] for k in ('width','height')];anchor=t['_anchorPoint'];tolocal=np.array([[w/im.width,0,-anchor['x']*w],[0,-h/im.height,(1-anchor['y'])*h],[0,0,1.] ]);matrix=np.array([[1,0,W/2],[0,-1,H/2],[0,0,1.]])@transform@tolocal
        corners=matrix@np.array([[0,im.width,im.width,0],[0,0,im.height,im.height],[1,1,1,1]]);box=[float(corners[0].min()),float(corners[1].min()),float(np.ptp(corners[0])),float(np.ptp(corners[1]))]
        a=known.get(frame,dict(assetKey=b['assetKey'] if b else png.stem,file=png.relative_to(R).as_posix(),spriteFrame=frame,textureSize=list(im.size)))
        row=dict(id=b['id'] if b else None,role=b['role'] if b else 'decoration',assetKey=b['assetKey'] if b else a['assetKey'],nodeName=n['_name'],nodeIndex=i,active=active,frame=frame,file=png.relative_to(R).as_posix(),textureSize=list(im.size),size=[w,h],box=box,matrix=matrix.tolist(),position=pos,rotation=n['_euler'],scale=scale,asset=a,prior=oldrows.get(b['id'],{}) if b else {});rows.append(row)
        if active:
            inv=np.linalg.inv(matrix);canvas.alpha_composite(im.transform((W,H),Image.Transform.AFFINE,tuple(inv[:2,:].ravel()),Image.Resampling.BICUBIC))
    for child in n['_children']:walk(child['__id__'],transform,active)
walk(pf[0]['data']['__id__'],np.eye(3));canvas.convert('RGB').save(O/'用户当前预设_实际摆放.png');items=[r for r in rows if r['role']=='item'];stock=dict(collections.Counter(r['assetKey'].split('/')[1] for r in items));font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',16)
for kind in stock:
    members=[r for r in items if r['assetKey'].split('/')[1]==kind];board=Image.new('RGB',(1500,math.ceil(len(members)/5)*240),(232,237,241));d=ImageDraw.Draw(board)
    for j,r in enumerate(members):
        im=Image.open(R/r['file']).convert('RGBA');im.thumbnail((275,185));x=j%5*300;y=j//5*240;board.paste(im,(x+(300-im.width)//2,y+(190-im.height)//2),im);d.text((x+5,y+198),r['nodeName'][:20],font=font,fill=(30,40,45))
    board.save(O/f'当前保留道具_{kind}.png')
write(O/'当前预设与素材清单.json',dict(prefab=PF.relative_to(R).as_posix(),prefabSHA256=sha(PF),snapshot=snapshot.relative_to(R).as_posix(),sceneSize=[W,H],reachableNodes=len(visited),rows=rows,collectibles=len(items),stock=stock))
print(json.dumps(dict(collectibles=len(items),PNGReferences=len(rows),roles=dict(collections.Counter(r['role'] for r in rows)),stock=stock,clothes=[r for r in items if '023' in r['id']],reportAssets=len(report['assets']),runtimePNGs=len(meta),prefabSHA256=sha(PF),sourceMode=report['sourceMode']),ensure_ascii=False,indent=2),flush=True)
