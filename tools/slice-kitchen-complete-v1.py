"""Cut generated full-object atlases; preserve genuine alpha and native scene scale."""
from pathlib import Path
import hashlib,json,math
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[1];O=R/'outputs/Level004_雨夜厨房_完整道具重绘'
plan=json.loads((O/'重绘分组与尺寸策略.json').read_text(encoding='utf-8'))
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',16)
items=[];issues=[];atlases=[]
for key,job in plan['jobs'].items():
    path=O/(key+'_完整重绘.png')
    if not path.exists():issues.append(dict(batch=key,issue='generation-pending'));continue
    image=Image.open(path).convert('RGBA');array=np.array(image);alpha=array[:,:,3]
    assert alpha.min()==0,(key,'actual transparent background required')
    n,labels,stats,centers=cv2.connectedComponentsWithStats(np.uint8(alpha>90),8)
    cw,ch=image.width/3,image.height/3;assigned={cell:[] for cell in range(9)}
    for label in range(1,n):
        if stats[label,cv2.CC_STAT_AREA]<5:continue
        x,y=centers[label];cell=min(2,int(y/ch))*3+min(2,int(x/cw));assigned[cell].append(label)
    for cell in range(job['count'],9):
        if sum(stats[label,cv2.CC_STAT_AREA] for label in assigned[cell])>200:
            issues.append(dict(batch=key,issue='unexpected-object-in-empty-cell',cell=cell))
    board=Image.new('RGB',(1500,math.ceil(job['count']/3)*300),(230,234,239));draw=ImageDraw.Draw(board)
    cleaned=np.zeros_like(array);frames={}
    for slot in job['slots']:
        cell=slot['cell'];parts=assigned[cell]
        if not parts:issues.append(dict(batch=key,index=slot['index'],issue='empty-object'));continue
        largest=max(stats[label,cv2.CC_STAT_AREA] for label in parts)
        keep=np.uint8(np.isin(labels,[label for label in parts if stats[label,cv2.CC_STAT_AREA]>=max(6,largest*.0007)]))
        contours,_=cv2.findContours(keep,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
        for contour in contours:cv2.drawContours(keep,[contour],-1,1,-1)
        keep=cv2.dilate(keep,np.ones((3,3),np.uint8))
        result=array.copy();fringe=(array[:,:,0]>230)&(array[:,:,1]<50)&(array[:,:,2]<50)&(alpha<=90)
        result[:,:,3][(keep==0)|(alpha<12)|fringe]=0;result[result[:,:,3]==0]=0
        rgba=Image.fromarray(result);box=rgba.getchannel('A').getbbox()
        if not box:issues.append(dict(batch=key,index=slot['index'],issue='empty-cleanup'));continue
        col,row=cell%3,cell//3
        # Component extraction preserves complete silhouettes that slightly exceed
        # the model's nominal grid. Repack them below with real, measured gutters.
        if box[0]<col*cw-cw*.08 or box[1]<row*ch-ch*.08 or box[2]>(col+1)*cw+cw*.08 or box[3]>(row+1)*ch+ch*.08:
            issues.append(dict(batch=key,index=slot['index'],issue='silhouette-crosses-cell-edge',box=list(box)))
        selected=result[:,:,3]>0;cleaned[selected]=result[selected]
        tight=rgba.crop(box);master=Image.new('RGBA',(tight.width+8,tight.height+8));master.alpha_composite(tight,(4,4))
        folder=O/'完整母版PNG'/job['kind'];folder.mkdir(parents=True,exist_ok=True)
        filename=f'{slot["index"]:03d}_{slot["name"]}.png';master_path=folder/filename;master.save(master_path,optimize=True)
        tw,th=slot['targetFitBox'];scale=min(tw/tight.width,th/tight.height)
        scaled=tight.resize((max(1,round(tight.width*scale)),max(1,round(tight.height*scale))),Image.Resampling.LANCZOS)
        native=Image.new('RGBA',(scaled.width+4,scaled.height+4));native.alpha_composite(scaled,(2,2))
        native_path=O/'项目尺寸PNG'/job['kind']/filename;native_path.parent.mkdir(parents=True,exist_ok=True);native.save(native_path,optimize=True)
        item=dict(**slot,masterPNG=master_path.relative_to(R).as_posix(),png=native_path.relative_to(R).as_posix(),
            atlas=path.relative_to(R).as_posix(),atlasSHA256=hashlib.sha256(path.read_bytes()).hexdigest(),
            atlasCrop=list(box),masterPixelSize=list(master.size),pixelSize=list(native.size),
            assetKey=f'props/{job["kind"]}/complete-v1/{filename[:-4]}',originalPixelsPasted=0,completeRedraw=True)
        items.append(item);frames[f'{slot["index"]:03d}']=dict(name=slot['name'],frame=[box[0],box[1],box[2]-box[0],box[3]-box[1]],rotated=False,trimmed=True)
        old=Image.open(O/'替换前快照/level-kitchen/textures'/(slot['oldAssetKey']+'.png')).convert('RGBA')
        x=cell%3*500;y=cell//3*300
        for j,part in enumerate([old,master]):
            thumb=part.copy();thumb.thumbnail((225,230));board.paste(thumb,(x+j*250+(250-thumb.width)//2,y+(240-thumb.height)//2),thumb)
        draw.text((x+7,y+247),f'{slot["index"]:03d} {slot["name"]}',font=font,fill=(25,35,40))
        draw.text((x+7,y+274),'左：原切片   右：完整重绘',font=font,fill=(60,80,90))
    folder=O/'透明图集';folder.mkdir(exist_ok=True)
    # Pack unscaled complete source pixels, with at least 16px of true alpha
    # around each object, rather than trusting generated tile alignment.
    selected=[i for i in items if i['atlas']==path.relative_to(R).as_posix()]
    pitch=max(512,max(max(i['masterPixelSize'])+32 for i in selected));packed=Image.new('RGBA',(pitch*3,pitch*3));frames={}
    for i in selected:
        master=Image.open(R/i['masterPNG']).convert('RGBA');cell=i['cell'];x=cell%3*pitch+(pitch-master.width)//2;y=cell//3*pitch+(pitch-master.height)//2
        packed.alpha_composite(master,(x,y));frames[f'{i["index"]:03d}']=dict(name=i['name'],frame=[x,y,*master.size],rotated=False,trimmed=True)
        i.update(packedAtlas=(folder/(key+'.png')).relative_to(R).as_posix(),packedFrame=[x,y,*master.size])
    clean_path=folder/(key+'.png');packed.save(clean_path,optimize=True)
    (folder/(key+'.json')).write_text(json.dumps(dict(image=clean_path.name,size=list(packed.size),frames=frames),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    atlases.append(dict(batch=key,file=clean_path.relative_to(R).as_posix(),count=job['count'],size=list(packed.size)))
    board.save(O/(key+'_重绘前后检查.png'))
manifest=dict(version='kitchen-complete-v1',sceneSize=plan['sceneSize'],items=items,atlases=atlases,issues=issues,
              originalPixelsPasted=0,provider='built-in imagegen',prompts='*_prompt.txt')
(O/'完整重绘切图清单.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(dict(props=len(items),atlases=len(atlases),issues=issues),ensure_ascii=False),flush=True)
