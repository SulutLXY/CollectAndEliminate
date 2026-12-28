"""Prepare complete-object repaint references and native-size policies for 117 props."""
from pathlib import Path
import collections,json,math,shutil
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[1];O=R/'outputs/Level003_新版客厅_完整道具重绘';O.mkdir(exist_ok=True)
def read(p):return json.loads(p.read_text(encoding='utf-8'))
report=read(R/'docs/generated/livestream-import.json');assert report['sourceMode']=='native-livingroom-psd-v2'
B=R/'assets/bundles/LevelPart/level-livestream';snapshot=O/'替换前快照'
if not snapshot.exists():
    snapshot.mkdir();shutil.copytree(B,snapshot/'level-livestream')
    for name in ['docs/generated/livestream-import.json','configs/levels/chapters/chapter-03.json','configs/levels/livestream-collection.json','configs/art/livestream-sprite-revision.json','configs/campaigns/human-unclaimed-v2/assets.json']:
        path=snapshot/name;path.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(R/name,path)
    shutil.copytree(R/'configs/campaigns/human-unclaimed-v2/levels/level-003',snapshot/'production-level-003')
assets={a['assetKey']:a for a in report['assets']};prefab=read(B/'prefabs/chapters/Level003.prefab')
bindings={b['id']:b for b in prefab if b.get('role')=='item'}
assert set(bindings)=={r['id'] for r in report['layers']}
specs=(R/'tools/livingroom-complete-v3-specs.txt').read_text(encoding='utf-8').splitlines();assert len(specs)==117
size_overrides={3:(110,170),5:(335,240),6:(230,100),7:(240,105),18:(120,100),21:(132,95),
24:(235,200),29:(145,145),34:(85,140),35:(90,100),36:(86,145),38:(95,145),42:(120,165),
43:(150,210),48:(220,180),62:(220,235),66:(220,145),69:(190,100),71:(110,80),
72:(200,220),73:(160,85),76:(150,140),79:(165,115),80:(200,170),84:(110,105),
88:(240,160),93:(345,165),96:(180,120),104:(175,210),107:(190,125),116:(100,80)}
source=Image.open(R/'outputs/Level003_新版客厅_双图切图/图1_堆叠原图.png').convert('RGB')
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',17);jobs={}
for kind in ['package','paper','textile','kitchen','tool','pet']:
    rr=sorted((r for r in report['layers'] if r['kind']==kind),key=lambda r:r['index'])
    batches=math.ceil(len(rr)/9);n,extra=divmod(len(rr),batches);start=0
    for batch in range(batches):
        count=n+(batch<extra);chunk=rr[start:start+count];start+=count;key=f'{kind}_{batch+1:02d}'
        board=Image.new('RGBA',(1200,1200));context=Image.new('RGB',(1200,1200),(235,230,220));draw=ImageDraw.Draw(context);slots=[]
        for cell,row in enumerate(chunk):
            im=Image.open(R/assets[row['assetKey']]['file']).convert('RGBA');im.thumbnail((330,330))
            ox,oy=cell%3*400,cell//3*400;board.alpha_composite(im,(ox+(400-im.width)//2,oy+(400-im.height)//2))
            x,y,w,h=row['box'];pad=max(20,.16*max(w,h));box=(max(0,int((x-pad)*1254/2000)),max(0,int((y-pad)*1254/2000)),min(1254,int((x+w+pad)*1254/2000)),min(1254,int((y+h+pad)*1254/2000)))
            crop=source.crop(box);crop.thumbnail((380,345));context.paste(crop,(ox+(400-crop.width)//2,oy+28+(350-crop.height)//2));draw.text((ox+7,oy+5),f'{row["index"]:03d} {row["name"]}',font=font,fill=(45,35,30))
            binding=bindings[row['id']];node=prefab[binding['node']['__id__']]
            target=size_overrides.get(row['index'],tuple(row['box'][2:]))
            slots.append(dict(index=row['index'],id=row['id'],name=row['name'],kind=kind,oldAssetKey=row['assetKey'],
                cell=cell,description=specs[row['index']-1],referenceBox=row['box'],targetFitBox=list(target),
                targetSizeReason='complete physical silhouette estimated from original scene' if row['index'] in size_overrides else 'original PSD object footprint',
                liveCenter=[node['_lpos']['x'],node['_lpos']['y']],liveAngle=node['_euler']['z']))
        board.save(O/(key+'_原切片参考.png'));context.save(O/(key+'_原图局部参考.jpg'),quality=94)
        prompt='''Use case: precise-object-edit. Asset type: complete isolated hand-painted game prop sprite atlas.
Repaint EVERY listed object fully from scratch using the supplied old cutout atlas only for identity/color/pose, the matching context sheet to understand the original structure, and the whole living room only for STYLE. Restore all previously hidden sides, bottoms, pages, rims, handles, fabric hems and coherent construction. Disregard the scene's occlusion and do not reproduce holes shaped like neighboring objects. Each item is a COMPLETE freestanding object or the coherent set specified, with no other scene content. Keep original warm muted cream, terracotta, olive and charcoal palette, fine dark brown variable-weight outlines, soft painted volume, subtle worn fabric/ceramic/paper textures and the original elevated three-quarter isometric viewpoint. NOT photorealistic, NOT glossy 3D, NOT thick uniform cartoon outlines.
Output a SQUARE high-resolution 2048x2048 PNG master sprite sheet, EXACTLY 3 equal columns and 3 equal rows, row-major slot order below. One centered complete object/set per occupied cell. Each silhouette fits inside the central 76% of its cell, with wide clear gutters. Do not copy the old cropped silhouette: restore a convincing WHOLE object. Different cells must never touch. Empty cells stay fully transparent. NO labels, NO numbers, NO grid lines, NO background, NO room, NO floor, NO floor shadows, NO checkerboard pixels. Genuine alpha transparency throughout all empty space and handle/cord gaps. Consistent scale for detail clarity; in-scene scaling is handled separately. Only the listed  objects.\n'''
        prompt+='\n'.join(f'Cell {s["cell"]+1} (ID {s["index"]:03d}, {s["name"]}): {s["description"]}' for s in slots)
        if count<9:prompt+=f'\nCells {count+1} through 9 must be EMPTY and fully transparent.'
        (O/(key+'_prompt.txt')).write_text(prompt,encoding='utf-8')
        jobs[key]=dict(kind=kind,columns=3,rows=3,count=count,slots=slots,prompt=prompt)
(O/'重绘分组与尺寸策略.json').write_text(json.dumps(dict(version='livingroom-complete-v3',sceneSize=[2000,2000],items=117,jobs=jobs),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('Prepared',len(jobs),'atlas jobs,',sum(j['count'] for j in jobs.values()),'props')
