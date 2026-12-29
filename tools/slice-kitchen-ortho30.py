"""Cut selective generated art and register it onto unchanged runtime canvases."""
from pathlib import Path
import hashlib,json,math
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[1];O=R/'outputs/Level004_预设整理与30度正交修正'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def write(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
plan=read(O/'透视修正计划.json');jobs=plan['jobs'];font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',16)
oldmasters={r['id']:r['asset'].get('masterPNG',r['file']) for r in read(O/'当前预设与素材清单.json')['rows']}
repair=[dict(s,cell=i) for i,idx in enumerate((217,213)) for j in jobs.values() for s in j['slots'] if s['index']==idx]
jobs={key:dict(job,slots=[s for s in job['slots'] if s['index'] not in (217,213)],source=key+'_透视修正.png') for key,job in jobs.items()}
jobs['paper-tools_02']=dict(columns=2,rows=1,count=2,slots=repair,source='paper-tools_02_补正.png')
items=[];issues=[];atlases=[]
for key,job in jobs.items():
    source=O/job['source'];im=Image.open(source).convert('RGBA');a=np.array(im);alpha=a[:,:,3];assert alpha.min()==0
    cols,rows=job['columns'],job['rows'];cw,ch=im.width/cols,im.height/rows
    n,labels,stats,centers=cv2.connectedComponentsWithStats(np.uint8(alpha>90),8);parts={c:[] for c in range(cols*rows)}
    for label in range(1,n):
        if stats[label,cv2.CC_STAT_AREA]<5:continue
        x,y=centers[label];cell=min(rows-1,int(y/ch))*cols+min(cols-1,int(x/cw));parts[cell].append(label)
    used={s['cell'] for s in job['slots']}
    for cell in range(job['count'],cols*rows):
        if sum(stats[label,cv2.CC_STAT_AREA] for label in parts[cell])>200:issues.append(dict(batch=key,cell=cell,issue='nonempty-extra-cell'))
    selected=[]
    for slot in job['slots']:
        cell=slot['cell'];members=parts[cell];assert members,(key,cell)
        largest=max(stats[label,cv2.CC_STAT_AREA] for label in members)
        keep=np.uint8(np.isin(labels,[label for label in members if stats[label,cv2.CC_STAT_AREA]>=max(6,largest*.0007)]))
        contours,_=cv2.findContours(keep,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
        for c in contours:cv2.drawContours(keep,[c],-1,1,-1)
        keep=cv2.dilate(keep,np.ones((3,3),np.uint8))
        result=a.copy();fringe=(a[:,:,0]>230)&(a[:,:,1]<50)&(a[:,:,2]<50)&(alpha<=90)
        result[:,:,3][(keep==0)|(alpha<12)|fringe]=0;result[result[:,:,3]==0]=0
        image=Image.fromarray(result);box=image.getchannel('A').getbbox();assert box
        col,row=cell%cols,cell//cols
        if box[0]<col*cw-cw*.08 or box[1]<row*ch-ch*.08 or box[2]>(col+1)*cw+cw*.08 or box[3]>(row+1)*ch+ch*.08:issues.append(dict(batch=key,index=slot['index'],issue='crosses-cell',box=list(box)))
        tight=image.crop(box);master=Image.new('RGBA',(tight.width+8,tight.height+8));master.alpha_composite(tight,(4,4))
        name=f'{slot["index"]:03d}_{slot["name"]}.png';master_path=O/'修正母版PNG'/slot['kind']/name;master_path.parent.mkdir(parents=True,exist_ok=True);master.save(master_path,optimize=True)
        old=Image.open(R/slot['oldFile']).convert('RGBA');assert list(old.size)==slot['oldTextureSize'];oldbox=old.getchannel('A').getbbox();assert oldbox
        x0,y0,x1,y1=oldbox;scale=min((x1-x0)/tight.width,(y1-y0)/tight.height)
        scaled=tight.resize((max(1,round(tight.width*scale)),max(1,round(tight.height*scale))),Image.Resampling.LANCZOS)
        x=round((x0+x1-scaled.width)/2);y=y1-scaled.height if slot['registration']=='baseline' else round((y0+y1-scaled.height)/2)
        native=Image.new('RGBA',old.size);native.alpha_composite(scaled,(x,y))
        native_path=O/'项目尺寸PNG'/slot['kind']/name;native_path.parent.mkdir(parents=True,exist_ok=True);native.save(native_path,optimize=True)
        item=dict(**slot,masterPNG=master_path.relative_to(R).as_posix(),png=native_path.relative_to(R).as_posix(),assetKey=f'props/{slot["kind"]}/ortho30-v2/{name[:-4]}',
            atlas=source.relative_to(R).as_posix(),atlasSHA256=hashlib.sha256(source.read_bytes()).hexdigest(),atlasCrop=list(box),masterPixelSize=list(master.size),pixelSize=list(native.size),
            oldAlphaBounds=list(oldbox),registrationOffset=[x,y],uniformFitScale=scale,originalPixelsPasted=0)
        items.append(item);selected.append(item)
    pitch=max(512,max(max(i['masterPixelSize'])+32 for i in selected));packed=Image.new('RGBA',(pitch*cols,pitch*rows));frames={}
    for i in selected:
        master=Image.open(R/i['masterPNG']).convert('RGBA');cell=i['cell'];x=cell%cols*pitch+(pitch-master.width)//2;y=cell//cols*pitch+(pitch-master.height)//2;packed.alpha_composite(master,(x,y))
        frames[f'{i["index"]:03d}']=dict(id=i['id'],name=i['name'],frame=[x,y,*master.size],rotated=False);i.update(packedAtlas=(O/'修正透明图集'/(key+'.png')).relative_to(R).as_posix(),packedFrame=[x,y,*master.size])
    p=O/'修正透明图集'/(key+'.png');p.parent.mkdir(exist_ok=True);packed.save(p,optimize=True);write(p.with_suffix('.json'),dict(image=p.name,size=list(packed.size),frames=frames))
    atlases.append(dict(batch=key,file=p.relative_to(R).as_posix(),count=len(selected),size=list(packed.size)))
    board=Image.new('RGB',(1500,math.ceil(len(selected)/3)*330),(232,237,241));d=ImageDraw.Draw(board)
    for j,i in enumerate(selected):
        x=j%3*500;y=j//3*330
        for k,p in enumerate((R/oldmasters[i['id']],R/i['masterPNG'])):
            part=Image.open(p).convert('RGBA');part.thumbnail((230,245));board.paste(part,(x+k*250+(250-part.width)//2,y+(255-part.height)//2),part)
        d.text((x+5,y+267),f'{i["index"]:03d} {i["name"]}',font=font,fill=(30,40,45));d.text((x+5,y+296),'左：修改前    右：30度正交修正',font=font,fill=(65,80,90))
    board.save(O/(key+'_修正前后对比.png'))
assert len(items)==29 and len({i['id'] for i in items})==29 and not issues,issues
write(O/'透视修正切图清单.json',dict(version='kitchen-ortho30-v2',provider='built-in imagegen',prompts='*_prompt.txt / *_生成来源.json',items=items,atlases=atlases,issues=issues,canvasSizesPreserved=True))
print(json.dumps(dict(props=len(items),atlases=len(atlases),issues=issues),ensure_ascii=False),flush=True)
