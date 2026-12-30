"""Extract 126 complete repaints and pack 18 alpha atlases at native resolution."""
from pathlib import Path
import hashlib,json,math
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[1];O=R/'outputs/Level006_产科失物招领_完整道具重绘'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
plan=read(O/'重绘分组与尺寸策略.json');font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',16)
items=[];issues=[];atlases=[];sources=[];REPAIRS={92,116,130}
for key,job in plan['jobs'].items():
    path=O/(key+'_完整重绘.png')
    if not path.exists():issues.append(dict(batch=key,issue='generation-pending'));continue
    image=Image.open(path).convert('RGBA');array=np.array(image);alpha=array[:,:,3]
    assert alpha.min()==0,(key,'actual alpha required')
    columns,rows=(1,1) if job.get('single') else (3,3)
    cw,ch=image.width/columns,image.height/rows
    n,labels,stats,centers=cv2.connectedComponentsWithStats(np.uint8(alpha>180),8)
    assigned={cell:[] for cell in range(columns*rows)}
    for label in range(1,n):
        if stats[label,cv2.CC_STAT_AREA]<5:continue
        x,y=centers[label];cell=min(rows-1,int(y/ch))*columns+min(columns-1,int(x/cw));assigned[cell].append(label)
    for cell in range(job['count'],columns*rows):
        if sum(stats[label,cv2.CC_STAT_AREA] for label in assigned[cell])>200:issues.append(dict(batch=key,issue='unexpected-object',cell=cell))
    sources.append(dict(job=key,**read(O/(key+'_生成来源.json')),references=[str(O/(key+'_原图局部参考.jpg')),str(O/(key+'_原切片参考.png')),str(R/'outputs/Level006_雨夜车厢_双图切图/图1_堆叠原图.png')]))
    board=Image.new('RGB',(1500,math.ceil(job['count']/3)*300),(230,234,239));draw=ImageDraw.Draw(board)
    for slot in job['slots']:
        cell=0 if job.get('single') else slot['cell'];parts=assigned[cell];rawpath=path
        if slot['index'] in REPAIRS:
            rawpath=O/f'repair_{slot["index"]:03d}_完整重绘.png'
            if not rawpath.exists():issues.append(dict(batch=key,index=slot['index'],issue='repair-pending'));continue
            a=np.array(Image.open(rawpath).convert('RGBA'));aa=a[:,:,3]
            nn,ll,ss,cc=cv2.connectedComponentsWithStats(np.uint8(aa>180),8)
            parts=[label for label in range(1,nn) if ss[label,cv2.CC_STAT_AREA]>=5]
        else:a,aa,ll,ss=array,alpha,labels,stats
        if not parts:issues.append(dict(batch=key,index=slot['index'],issue='empty-object'));continue
        largest=max(ss[label,cv2.CC_STAT_AREA] for label in parts)
        keep=np.uint8(np.isin(ll,[label for label in parts if ss[label,cv2.CC_STAT_AREA]>=max(6,largest*.0007)]))
        contours,_=cv2.findContours(keep,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
        for contour in contours:cv2.drawContours(keep,[contour],-1,1,-1)
        keep=cv2.dilate(keep,np.ones((3,3),np.uint8))
        # Some generated backgrounds carry low-alpha gray haze. Remove that
        # alpha only; keep source object RGB and all substantial components.
        cutoff=90
        fringe=(a[:,:,0]>230)&(a[:,:,1]<50)&(a[:,:,2]<50)&(aa<=90)
        result=a.copy();result[:,:,3][(keep==0)|(aa<cutoff)|fringe]=0;result[result[:,:,3]==0]=0
        rgba=Image.fromarray(result);box=rgba.getchannel('A').getbbox()
        if not box:issues.append(dict(batch=key,index=slot['index'],issue='empty-cleanup'));continue
        if rawpath==path and not job.get('single'):
            col,row=cell%columns,cell//columns
            if box[0]<col*cw-cw*.08 or box[1]<row*ch-ch*.08 or box[2]>(col+1)*cw+cw*.08 or box[3]>(row+1)*ch+ch*.08:
                issues.append(dict(batch=key,index=slot['index'],issue='silhouette-crosses-cell',box=list(box)))
        tight=rgba.crop(box);master=Image.new('RGBA',(tight.width+8,tight.height+8));master.alpha_composite(tight,(4,4))
        filename=f'{slot["index"]:03d}_{slot["name"]}.png';mp=O/'完整母版PNG'/slot['kind']/filename;mp.parent.mkdir(parents=True,exist_ok=True);master.save(mp,optimize=True)
        tw,th=slot['targetFitBox'];scale=min(tw/tight.width,th/tight.height)
        size=(max(1,round(tight.width*scale)),max(1,round(tight.height*scale)))
        resized=tight.resize(size,Image.Resampling.LANCZOS);native=Image.new('RGBA',(size[0]+4,size[1]+4));native.alpha_composite(resized,(2,2))
        npth=O/'项目尺寸PNG'/slot['kind']/filename;npth.parent.mkdir(parents=True,exist_ok=True);native.save(npth,optimize=True)
        item=dict(**slot,masterPNG=mp.relative_to(R).as_posix(),png=npth.relative_to(R).as_posix(),atlas=rawpath.relative_to(R).as_posix(),atlasSHA256=sha(rawpath),atlasCrop=list(box),masterPixelSize=list(master.size),pixelSize=list(native.size),assetKey=f'props/{slot["kind"]}/complete-v2/{filename[:-4]}',originalPixelsPasted=0,completeRedraw=True,alphaCleanupThreshold=cutoff,group=key)
        items.append(item)
        old=Image.open(O/'替换前快照/level-maternity/textures'/(slot['oldAssetKey']+'.png')).convert('RGBA')
        x=slot['cell']%3*500;y=slot['cell']//3*300
        if job.get('single'):x=y=0
        for j,part in enumerate((old,master)):
            scale=min(225/part.width,230/part.height);thumb=part.resize((max(1,round(part.width*scale)),max(1,round(part.height*scale))),Image.Resampling.LANCZOS);board.paste(thumb,(x+j*250+(250-thumb.width)//2,y+(240-thumb.height)//2),thumb)
        draw.text((x+7,y+247),f'{slot["index"]:03d} {slot["name"]}',font=font,fill=(25,35,40));draw.text((x+7,y+274),'左：原切片   右：完整重绘',font=font,fill=(60,80,90))
    board.save(O/(key+'_重绘前后检查.png'))
for index in sorted(REPAIRS):
    rp=O/f'repair_{index:03d}_生成来源.json'
    if rp.exists():sources.append(dict(job=f'repair_{index:03d}',**read(rp)))
groups=[(k,3,3) for k,j in plan['jobs'].items() if not j.get('single')]+[('large-props_01',2,2)]
folder=O/'透明图集';folder.mkdir(exist_ok=True)
for key,cols,rows in groups:
    selected=[i for i in items if (i['group']==key if key!='large-props_01' else i['index'] in plan['largeMasterIDs'])]
    if not selected:continue
    pitch=max(512,max(max(i['masterPixelSize'])+32 for i in selected));packed=Image.new('RGBA',(pitch*cols,pitch*rows));frames={}
    for ordinal,i in enumerate(selected):
        master=Image.open(R/i['masterPNG']).convert('RGBA');cell=ordinal if key=='large-props_01' else i['cell']
        x=cell%cols*pitch+(pitch-master.width)//2;y=cell//cols*pitch+(pitch-master.height)//2;packed.alpha_composite(master,(x,y))
        frames[f'{i["index"]:03d}']=dict(name=i['name'],frame=[x,y,*master.size],rotated=False,trimmed=True)
        i.update(packedAtlas=(folder/(key+'.png')).relative_to(R).as_posix(),packedFrame=[x,y,*master.size])
    p=folder/(key+'.png');packed.save(p,optimize=True);write(folder/(key+'.json'),dict(image=p.name,size=list(packed.size),frames=frames));atlases.append(dict(batch=key,file=p.relative_to(R).as_posix(),count=len(selected),size=list(packed.size)))
manifest=dict(version='maternity-complete-v2',sceneSize=plan['sceneSize'],items=sorted(items,key=lambda i:i['index']),atlases=atlases,issues=issues,originalPixelsPasted=0,provider='built-in imagegen',prompts=(O/'全部生成提示词与来源.json').relative_to(R).as_posix())
write(O/'完整重绘切图清单.json',manifest);write(O/'全部生成提示词与来源.json',dict(provider='built-in imagegen',jobs=sources))
print(json.dumps(dict(props=len(items),atlases=len(atlases),issues=issues),ensure_ascii=False),flush=True)
