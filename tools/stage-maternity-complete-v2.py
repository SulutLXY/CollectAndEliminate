"""Prepare the current 126 maternity props for complete-object atlas repainting."""
from pathlib import Path
import collections,hashlib,json,math,shutil
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[1];O=R/'outputs/Level006_产科失物招领_完整道具重绘';O.mkdir(exist_ok=True)
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def write(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
report=read(R/'docs/generated/maternity-import.json');assert report['sourceMode']=='prefab-authority-maternity-cleanup-v1';B=R/'assets/bundles/LevelPart/level-maternity';PF=B/'prefabs/chapters/Level006.prefab';snapshot=O/'替换前快照'
if not snapshot.exists():
    snapshot.mkdir();shutil.copytree(B,snapshot/'level-maternity')
    for name in ['docs/generated/maternity-import.json','docs/generated/campaign-100/audit.json','configs/levels/chapters/chapter-06.json','configs/levels/maternity-collection.json','configs/art/maternity-sprite-revision.json','configs/campaigns/human-unclaimed-v2/assets.json']:
        path=snapshot/name;path.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(R/name,path)
    shutil.copytree(R/'configs/campaigns/human-unclaimed-v2/levels/level-006',snapshot/'production-level-006')
assert sha(PF)==sha(snapshot/'level-maternity/prefabs/chapters/Level006.prefab'),'Prefab changed after this repaint snapshot; preserve and inventory the new edit.'
assets={a['assetKey']:a for a in report['assets']};pf=read(PF);bindings={b['id']:b for b in pf if b.get('role')=='item'};assert len(bindings)==126 and set(bindings)=={r['id'] for r in report['layers']}
specs={}
for line in (R/'tools/maternity-complete-v2-specs.txt').read_text(encoding='utf-8').splitlines():
    index,size,desc=line.split('|',2);specs[int(index)]=dict(target=None if size=='-' else [int(v) for v in size.split('x')],description=desc)
assert set(specs)=={r['index'] for r in report['layers']};assert sha(R/report['sourcePSD'])==report['sourceSHA256']
original=read(snapshot/'docs/generated/maternity-import.json');orig={r['index']:r for r in original['layers']};source=Image.open(R/'outputs/Level006_产科失物招领_PSD导入/附件_堆叠图.png').convert('RGB');font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',17);jobs={};hero={138,167,186,188};groups=[]
for kind in ['package','bedding','textile','paper','food','toy','care','tool']:
    rr=sorted([r for r in report['layers'] if r['kind']==kind and r['index'] not in hero],key=lambda r:r['index']);batches=math.ceil(len(rr)/9);n,extra=divmod(len(rr),batches);start=0
    for batch in range(batches):
        count=n+(batch<extra);groups.append((f'{kind}_{batch+1:02d}',kind,rr[start:start+count],3,3));start+=count
for index in sorted(hero):
    row=next(r for r in report['layers'] if r['index']==index);groups.append((f'large_{index:03d}',row['kind'],[row],1,1))
base='''Use case: precise-object-edit. Asset: complete isolated game prop sprites for the existing maternity lost-and-found game.
Image 1 = original numbered scene close-ups, identity/color/material/heading reference. Image 2 = OLD cutouts, identity only, NEVER a silhouette to copy. Image 3 = whole source scene for STYLE ONLY; do not include its furniture or neighboring objects.
REPAINT every listed object as a COMPLETE standalone object or exactly the coherent SET described. Reconstruct hidden sides, bottom faces, corners, bag panels, straps, full zippers, cuffs/hems, page blocks, rims, cables and connectors. Ignore the scene overlaps entirely. No neighbor-shaped holes, missing slices, frame cutoffs, floor or seat scraps. A formerly hidden face must be actual painted object surface. Keep source identity, muted colors, broad orientation and folded state. Make mechanically sensible assemblies; cords and limbs connect, both sides/corners and complete edges exist.
Match the original stylized hand-painted Q game art: clean broad painted tones, restrained soft highlights, delicate dark-brown varied ink contours, muted navy/teal blue, dusty pink, warm cream, pale mustard and restrained charcoal. Subtle material texture, NOT photographic fibers, NOT glossy CGI, NOT thick uniform cartoon outlines. Elevated orthographic three-quarter view around 30 degrees above horizontal, parallel opposite box edges and coherent low elliptical horizontal rims. Do not tilt a whole object toward the viewer simply to expose more surface. No branding or extra accessories. Genuine alpha transparency in all empty space and real handle/ring/cord gaps. No floor/cast shadows, room, white backdrop, gray haze or checkerboard pixels. Empty pixels must be alpha=0; paint the opaque fabric, bags, paper and toy surfaces solidly, preserving translucency only inside genuinely transparent bottles.
'''
for key,kind,rr,cols,nrows in groups:
    single=cols==1;cw=1200 if single else 400;board=Image.new('RGBA',(1200,1200));context=Image.new('RGB',(1200,1200),(234,230,222));draw=ImageDraw.Draw(context);slots=[]
    for cell,row in enumerate(rr):
        ox,oy=(0,0) if single else (cell%3*400,cell//3*400);im=Image.open(R/assets[row['assetKey']]['file']).convert('RGBA');fit=(1050,1010) if single else (330,320);s=min(fit[0]/im.width,fit[1]/im.height);im=im.resize((max(1,round(im.width*s)),max(1,round(im.height*s))),Image.Resampling.LANCZOS);board.alpha_composite(im,(ox+(cw-im.width)//2,oy+(cw-im.height)//2))
        x,y,w,h=orig[row['index']]['box'];pad=max(20,.15*max(w,h));crop=source.crop((max(0,int((x-pad)*1254/2000)),max(0,int((y-pad)*1254/2000)),min(1254,int((x+w+pad)*1254/2000)),min(1254,int((y+h+pad)*1254/2000))));fit=(1150,1090) if single else (380,345);s=min(fit[0]/crop.width,fit[1]/crop.height);crop=crop.resize((max(1,round(crop.width*s)),max(1,round(crop.height*s))),Image.Resampling.LANCZOS);context.paste(crop,(ox+(cw-crop.width)//2,oy+32+(cw-55-crop.height)//2));draw.text((ox+7,oy+6),f'{row["index"]:03d} {row["name"]}',font=font,fill=(40,32,25))
        b=bindings[row['id']];node=pf[b['node']['__id__']];ui=next(pf[c['__id__']] for c in node['_components'] if pf[c['__id__']]['__type__']=='cc.UITransform');target=specs[row['index']]['target'] or [ui['_contentSize']['width'],ui['_contentSize']['height']]
        slots.append(dict(index=row['index'],id=row['id'],name=row['name'],kind=kind,cell=cell,description=specs[row['index']]['description'],oldAssetKey=row['assetKey'],oldFile=assets[row['assetKey']]['file'],referenceBox=row['box'],originalSceneBox=orig[row['index']]['box'],targetFitBox=target,targetSizeReason='full physical silhouette estimated from original object, not its occluded fragment' if specs[row['index']]['target'] else 'current PSD/prefab physical footprint',liveCenter=[node['_lpos']['x'],node['_lpos']['y']],liveAngle=node['_euler']['z'],liveScale=node['_lscale']))
    board.save(O/(key+'_原切片参考.png'));context.save(O/(key+'_原图局部参考.jpg'),quality=94)
    if single:prompt=base+'\nOUTPUT ONE square high-resolution transparent PNG containing exactly ONE whole object, centered, occupying the central 80% with clear alpha margins, no clipping. This is a large-prop master, not a grid or contact sheet. No labels, IDs, captions or guides.\n'
    else:prompt=base+f'\nOUTPUT one square high-resolution transparent PNG atlas, EXACTLY 3 equal columns and 3 equal rows, row-major order. One whole object/set centered in each specified cell, fitting within the central 74% of its cell. Wide clear gutters, no touching or overlap between cells, no clipping. Similar cell occupancy for readable details; final scene scale is handled separately. No numbers, captions, labels, grid lines or guides.\n'
    prompt+='\n'.join(f'{"OBJECT" if single else "CELL "+str(s["cell"]+1)} / ID {s["index"]:03d} / {s["name"]}: {s["description"]}' for s in slots)
    if not single and len(slots)<9:prompt+=f'\nCells {len(slots)+1} through 9 completely EMPTY/transparent.'
    (O/(key+'_prompt.txt')).write_text(prompt,encoding='utf-8');jobs[key]=dict(kind=kind,columns=cols,rows=nrows,count=len(slots),single=single,slots=slots,prompt=prompt)
for job in jobs.values():
    for slot in job['slots']:
        if slot['index']==41:slot['kind']='package';slot['kindOverrideReason']='Source shows a rigid plastic case despite the original cloth label.'
        if slot['index'] in (71,114):
            name='米色小熊围兜_床上' if slot['index']==71 else '粉色发圈_左下';job['prompt']=job['prompt'].replace('/ '+slot['name']+':','/ '+name+':');slot['name']=name
    (O/(next(k for k,v in jobs.items() if v is job)+'_prompt.txt')).write_text(job['prompt'],encoding='utf-8')
plan=dict(version='maternity-complete-v2',sceneSize=report['designSize'],items=126,sourcePSD=report['sourcePSD'],sourceSHA256=report['sourceSHA256'],prefabSHA256=sha(PF),snapshot=snapshot.relative_to(R).as_posix(),jobs=jobs,expectedFinalAtlases=18,largeMasterIDs=sorted(hero),excludedByPrefabIDs=sorted({r['id'] for r in original['layers']}-{r['id'] for r in report['layers']}));write(O/'重绘分组与尺寸策略.json',plan)
print(json.dumps(dict(jobs=len(jobs),atlasJobs=sum(not j['single'] for j in jobs.values()),largeMasters=4,props=sum(j['count'] for j in jobs.values()),finalAtlases=18,keys=list(jobs)),ensure_ascii=True),flush=True)
