"""Extract two generated individual garments and fit them into the original footprint."""
from pathlib import Path
import hashlib,json
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[1];O=R/'outputs/Level003_预设清理与衣物拆分'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def write(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
inv=read(O/'当前预设与素材清单.json');old=next(r for r in inv['rows'] if r['id']=='level003-023');report=read(R/'docs/generated/livestream-import.json');newindex=max(r['index'] for r in report['layers'])+1
assert old['textureSize']==[244,238]
specs=[dict(code='gray',id='level003-023',index=23,name='深灰折叠毛衣',targetWidth=206,top=3),dict(code='beige',id=f'level003-{newindex:03d}',index=newindex,name='米色折叠针织衫',targetWidth=232,top=70)]
items=[];masters=[]
for spec in specs:
    source=O/(spec['code']+'_单件重绘.png');im=Image.open(source).convert('RGBA');a=np.array(im);alpha=a[:,:,3];assert alpha.min()==0
    n,labels,stats,_=cv2.connectedComponentsWithStats(np.uint8(alpha>90),8);biggest=max(stats[1:,cv2.CC_STAT_AREA]);keep=np.uint8(np.isin(labels,[i for i in range(1,n) if stats[i,cv2.CC_STAT_AREA]>=max(10,biggest*.0007)]));contours,_=cv2.findContours(keep,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
    for c in contours:cv2.drawContours(keep,[c],-1,1,-1)
    keep=cv2.dilate(keep,np.ones((3,3),np.uint8));fringe=(a[:,:,0]>230)&(a[:,:,1]<50)&(a[:,:,2]<50)&(alpha<=90);a[:,:,3][(keep==0)|(alpha<12)|fringe]=0;a[a[:,:,3]==0]=0;clean=Image.fromarray(a);box=clean.getchannel('A').getbbox();assert box
    tight=clean.crop(box);master=Image.new('RGBA',(tight.width+8,tight.height+8));master.alpha_composite(tight,(4,4));filename=f'{spec["index"]:03d}_{spec["name"]}.png';masterpath=O/'单件衣物母版'/filename;masterpath.parent.mkdir(exist_ok=True);master.save(masterpath,optimize=True)
    # Uniformly scale to each source garment's width, not the height of the old pile.
    ratio=spec['targetWidth']/tight.width;scaled=tight.resize((spec['targetWidth'],round(tight.height*ratio)),Image.Resampling.LANCZOS);x=(244-scaled.width)//2;y=spec['top'];assert x>=2 and y>=2 and x+scaled.width<=242 and y+scaled.height<=236
    native=Image.new('RGBA',(244,238));native.alpha_composite(scaled,(x,y));path=O/'项目尺寸PNG'/filename;path.parent.mkdir(exist_ok=True);native.save(path,optimize=True)
    items.append(dict(**spec,kind='textile',assetKey='props/textile/split-v4/'+filename[:-4],png=path.relative_to(R).as_posix(),masterPNG=masterpath.relative_to(R).as_posix(),textureSize=[244,238],alphaBounds=list(native.getchannel('A').getbbox()),registrationOffset=[x,y],uniformScale=ratio,source=source.relative_to(R).as_posix(),sourceSHA256=hashlib.sha256(source.read_bytes()).hexdigest(),sourceCrop=list(box)))
    masters.append(master)
pitch=max(max(m.size)+32 for m in masters);atlas=Image.new('RGBA',(pitch*2,pitch));frames={}
for j,(m,item) in enumerate(zip(masters,items)):
    x=j*pitch+(pitch-m.width)//2;y=(pitch-m.height)//2;atlas.alpha_composite(m,(x,y));frames[item['id']]=dict(name=item['name'],frame=[x,y,*m.size],rotated=False);item['atlasFrame']=[x,y,*m.size]
atlas.save(O/'两件衣物_透明图集.png',optimize=True);write(O/'两件衣物_透明图集.json',dict(image='两件衣物_透明图集.png',size=list(atlas.size),frames=frames))
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',21);board=Image.new('RGB',(1500,500),(232,237,241));d=ImageDraw.Draw(board)
for j,(p,label) in enumerate([(R/old['asset']['masterPNG'],'原衣物组'),(R/items[0]['masterPNG'],'独立深灰毛衣'),(R/items[1]['masterPNG'],'独立米色针织衫')]):
    im=Image.open(p).convert('RGBA');s=min(450/im.width,390/im.height);im=im.resize((round(im.width*s),round(im.height*s)),Image.Resampling.LANCZOS);board.paste(im,(j*500+(500-im.width)//2,(410-im.height)//2),im);d.text((j*500+45,440),label,font=font,fill=(30,40,45))
board.save(O/'衣物拆分前后对比.png');write(O/'拆分衣物清单.json',dict(version='prefab-authority-livingroom-clothes-v4',provider='built-in imagegen',oldAssetKey=old['assetKey'],oldFrame=old['frame'],oldFile=old['file'],oldNodeIndex=old['nodeIndex'],items=items,atlas=(O/'两件衣物_透明图集.png').relative_to(R).as_posix(),originalStackRetained=False))
write(O/'生成工具与提示词全集.json',dict(provider='built-in imagegen',calls=[read(O/(s['code']+'_生成来源.json')) for s in specs]))
print(json.dumps(dict(garments=len(items),newId=items[-1]['id'],nativeCanvas=[244,238],alphaBounds=[i['alphaBounds'] for i in items]),ensure_ascii=True),flush=True)
