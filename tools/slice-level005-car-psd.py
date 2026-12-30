"""Cut original car props on one uniformly enlarged canvas and author an editable PSD."""
from pathlib import Path
import argparse,collections,csv,hashlib,json,math,runpy,sys
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[1];sys.path.append(str(R/'.tmp/ui_psd_libs'))
from psd_tools import PSDImage
from psd_tools.api.layers import Group,PixelLayer
O=R/'outputs/Level005_雨夜车厢_双图切图';N=1254;W=H=2000
arg=argparse.ArgumentParser();arg.add_argument('--stage-only',action='store_true');args=arg.parse_args()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
native=Image.open(O/'图1_堆叠原图.png').convert('RGB');empty=Image.open(O/'图2_空场景原图.png').convert('RGB');assert native.size==empty.size==(N,N)
source=np.array(native);background=np.array(empty);delta=np.max(np.abs(source.astype(int)-background.astype(int)),axis=2);S=native.resize((W,H),Image.Resampling.LANCZOS);BG=empty.resize((W,H),Image.Resampling.LANCZOS);S.save(O/'图1_堆叠2000.png');BG.save(O/'图2_空场景2000.png')
plans=runpy.run_path(str(R/'tools/level005-car-cut-plan.py'))['PLANS'];path=O/'Level005_雨夜车厢_2000分层切图.psd'
if path.exists():
    previous=json.loads((O/'切图校验.json').read_text(encoding='utf-8'));assert sha(path)==previous['psdSHA256'],'PSD edited by user: do not overwrite it.'
def polygon_mask(outline,holes=(),lines=(),parts=()):
    im=Image.new('L',(N*3,N*3));d=ImageDraw.Draw(im);points=lambda pp:[(round(x*3),round(y*3)) for x,y in pp]
    d.polygon(points(outline),fill=255)
    for part in parts:d.polygon(points(part),fill=255)
    for hole in holes:d.polygon(points(hole),fill=0)
    for pp,width in lines:d.line(points(pp),fill=255,width=round(width*3),joint='curve')
    a=np.array(im.resize((N,N),Image.Resampling.LANCZOS));a[a<24]=0;return a
masks=[];rows=[]
for i,plan in enumerate(plans,1):
    alpha=polygon_mask(plan['points'],plan['holes'],plan['lines'],plan['parts']);bbox=Image.fromarray(alpha).getbbox();assert bbox,plan['name'];x,y,right,bottom=bbox;x=max(0,x-4);y=max(0,y-4);right=min(N,right+4);bottom=min(N,bottom+4)
    if plan['refine'] and not plan['lines']:
        prior=alpha[y:bottom,x:right]>90;distance=cv2.distanceTransform(np.uint8(prior),cv2.DIST_L2,3);gc=np.full(prior.shape,cv2.GC_BGD,np.uint8);gc[prior]=cv2.GC_PR_FGD;change=delta[y:bottom,x:right];gc[prior&(change<18)]=cv2.GC_PR_BGD;gc[(distance>4)&(change>35)]=cv2.GC_FGD
        if np.count_nonzero(gc==cv2.GC_FGD)>5:
            try:
                cv2.grabCut(source[y:bottom,x:right,::-1].copy(),gc,None,np.zeros((1,65)),np.zeros((1,65)),2,cv2.GC_INIT_WITH_MASK);keep=np.uint8((gc==cv2.GC_FGD)|(gc==cv2.GC_PR_FGD));cs,_=cv2.findContours(keep,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
                for c in cs:cv2.drawContours(keep,[c],-1,1,-1)
                part=np.uint8(cv2.GaussianBlur(keep.astype(float),(3,3),.4)*255);part[part<24]=0;alpha[y:bottom,x:right]=np.minimum(alpha[y:bottom,x:right],part)
            except cv2.error:pass
    name=plan['name'];rr,gg,bb=[source[:,:,j].astype(float) for j in range(3)]
    rule=None
    if name=='前排灰色折叠衣物':rule=(abs(rr-gg)<24)&(abs(gg-bb)<20)&(rr>65)&(delta>24)
    elif name=='儿童安全座椅后彩色积木组':rule=((rr-gg>38)&(rr-bb>50))|((gg-rr>15)&(gg-bb>10))
    elif name=='米色兔子布偶':rule=(rr>155)&(gg>115)&(rr>bb*1.15)&(delta>22)
    elif name=='棕色蝴蝶结玩具熊':rule=(rr>bb*1.45)&(gg>bb*1.12)&(rr>100)
    elif name=='彩色圆环牙胶':rule=((gg>rr*1.03)&(bb>rr*.95)&(rr>80))|((rr>gg*1.08)&(gg>bb*1.5)&(gg>90))|((rr>180)&(gg>120)&(bb>80))
    elif name=='座椅蓝色U形颈枕':rule=(bb>rr*.99)&(gg>rr*.90)
    elif name=='后排透明小喷雾瓶':rule=bb>=rr*.85
    elif name=='蓝白牛奶纸盒':rule=(bb>=rr*.67)|(rr-gg<50)
    elif name in ('后袋浅色报纸','后袋棕色线圈本','后袋浅色手机'):rule=(rr>85)&(rr>bb*.90)
    if rule is not None:
        keep=np.uint8(rule&(alpha>90));keep=cv2.morphologyEx(keep,cv2.MORPH_CLOSE,np.ones((3,3),np.uint8));cs,_=cv2.findContours(keep,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
        clean=np.zeros_like(keep)
        if name=='彩色圆环牙胶':clean=keep
        else:
            for c in cs:
                if cv2.contourArea(c)>3:cv2.drawContours(clean,[c],-1,1,-1)
        clean=cv2.dilate(clean,np.ones((3,3),np.uint8));alpha[clean==0]=0
    if name in ('儿童黄色小熊围兜','粉色奶嘴与彩色珠链','安全座椅侧蓝白拖鞋'):
        alpha[delta<20]=0
    if i<=9:alpha[(delta<25)&(rr>70)&(rr>bb)&(abs(gg-bb)<22)]=0
    masks.append(alpha);rows.append(dict(index=i,id=f'level005-{i:03d}',name=plan['name'],group=plan['group'],partial=plan['partial'],boundaryCropped=any(x<=0 or x>=N or y<=0 or y>=N for x,y in plan['points'])))
original=[a.copy() for a in masks];higher=np.zeros((N,N),np.uint8)
book_order=next(i for i,r in enumerate(rows) if r['name']=='棕色蝴蝶结玩具熊')-.5
order=sorted(range(len(rows)),key=lambda i:book_order if rows[i]['name'] in ('后排下层红色绘本','后排上层小熊绘本') else i)
for i in reversed(order):
    hidden=higher>200;n=int(np.count_nonzero((masks[i]>0)&hidden));masks[i][hidden]=0;rows[i].update(occludedPixelsExcluded=n,partial=rows[i]['partial'] or rows[i]['boundaryCropped'] or n>12);higher=np.maximum(higher,original[i])
coverage=np.zeros((N,N),np.uint8);canvas=BG.convert('RGBA');expected=set();pixel_parity=0
for row,alpha in zip(rows,masks):
    assert np.count_nonzero(alpha)>4,('Empty cutout',row['name']);coverage=np.maximum(coverage,alpha);enlarged=Image.fromarray(alpha).resize((W,H),Image.Resampling.LANCZOS);enlarged=np.array(enlarged);enlarged[enlarged<12]=0;enlarged=Image.fromarray(enlarged);bbox=enlarged.getbbox();assert bbox
    x,y,r,b=bbox;im=S.crop(bbox).convert('RGBA');im.putalpha(enlarged.crop(bbox));png=O/'透明PNG'/row['group']/f'{row["index"]:03d}_{row["name"]}.png';png.parent.mkdir(parents=True,exist_ok=True);im.save(png,optimize=True);expected.add(png.resolve());a=np.array(im);visible=a[:,:,3]>0;assert np.array_equal(a[:,:,:3][visible],np.array(S.crop(bbox))[visible]);pixel_parity+=1
    row.update(box=[x,y,r-x,b-y],nativeBox=list(Image.fromarray(alpha).getbbox()),png=png.relative_to(R).as_posix(),image=im,visiblePixels=int(visible.sum()));canvas.alpha_composite(im,(x,y))
exportroot=(O/'透明PNG').resolve()
for png in exportroot.rglob('*.png'):
    if png.resolve() not in expected:assert png.resolve().is_relative_to(exportroot);png.unlink()
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',16)
for group in dict.fromkeys(r['group'] for r in rows):
    selected=[r for r in rows if r['group']==group];board=Image.new('RGB',(1500,math.ceil(len(selected)/5)*245),(231,236,241));d=ImageDraw.Draw(board)
    for j,row in enumerate(selected):
        im=row['image'].copy();im.thumbnail((275,185));x=j%5*300;y=j//5*245;board.paste(im,(x+(300-im.width)//2,y+(185-im.height)//2),im);d.text((x+5,y+193),f'{row["index"]:03d} '+row['name'][:17],font=font,fill=(25,35,40));d.text((x+5,y+220),'可见部分／待补全' if row['partial'] else '原图独立切片',font=font,fill=(140,65,40) if row['partial'] else (65,85,85))
    board.save(O/(group+'_切图检查.png'))
location=S.copy();d=ImageDraw.Draw(location)
for row in rows:
    x,y,w,h=row['box'];d.rectangle((x,y,x+w,y+h),outline=(245,95,55));d.text((x,y),str(row['index']),font=font,fill=(255,255,190),stroke_width=1,stroke_fill=(0,0,0))
location.save(O/'全部物件编号定位.png');canvas.convert('RGB').save(O/'图2背景_原位切图拼回.png')
delta=np.max(np.abs(source.astype(int)-background.astype(int)),axis=2);diagnostic=source.copy();diagnostic[coverage>0]=diagnostic[coverage>0]*.4+np.array([40,205,85])*.6;miss=(coverage==0)&(delta>55);diagnostic[miss]=diagnostic[miss]*.4+np.array([235,40,30])*.6;Image.fromarray(diagnostic).save(O/'内部检查_绿色已切红色差异.png')
manifest=dict(canvas=[W,H],originalCanvas=[N,N],uniformSourceScale=W/N,sourceForeground='图1_堆叠2000.png',sourceBackground='图2_空场景2000.png',backgroundUnmodifiedAfterUniformResize=True,hiddenPartsReconstructed=False,rows=[{k:v for k,v in r.items() if k!='image'} for r in rows]);write(O/'图层坐标与切图清单.json',manifest)
if args.stage_only:print(json.dumps(dict(staged=True,props=len(rows),categories=dict(collections.Counter(r['group'] for r in rows))),ensure_ascii=True),flush=True);raise SystemExit(0)
psd=PSDImage.new('RGB',(W,H));PixelLayer.frompil(BG,psd,name='00_图2空场景_2000完整保留');fg=Group.new(psd,'20_图1新增道具_2000原位置');groups={}
for row in rows:
    if row['group'] not in groups:groups[row['group']]=Group.new(fg,row['group'])
    PixelLayer.frompil(row['image'],groups[row['group']],name=f'{row["index"]:03d}_{row["name"]}'+('__可见部分_待补全' if row['partial'] else ''),left=row['box'][0],top=row['box'][1])
ref=Group.new(psd,'99_堆叠原图对照_隐藏');ref.visible=False;PixelLayer.frompil(S,ref,name='图1_2000整体等比放大对照')
for layer in psd.descendants():layer.name=layer.name
psd.save(path);opened=PSDImage.open(path);opened.composite(ignore_preview=True).convert('RGB').save(O/'PSD默认拼回预览.png');layers={l.name:l for l in opened.descendants() if not l.is_group()};PSDpixelparity=0
for row in rows:
    name=f'{row["index"]:03d}_{row["name"]}'+('__可见部分_待补全' if row['partial'] else '');layer=layers[name];im=layer.topil().convert('RGBA');im.putalpha(layer.composite(viewport=layer.bbox,force=True).getchannel('A'));assert np.array_equal(np.array(im),np.array(row['image'])),name;assert list(layer.bbox)==[row['box'][0],row['box'][1],row['box'][0]+row['box'][2],row['box'][1]+row['box'][3]];PSDpixelparity+=1
for layer in opened:
    if layer.name.startswith(('20_','99_')):layer.visible=False
bg=opened.composite(ignore_preview=True).convert('RGB');assert np.array_equal(np.array(bg),np.array(BG));bg.save(O/'关闭道具_空场景校验.png')
with (O/'2000图层坐标清单.csv').open('w',encoding='utf-8-sig',newline='') as f:
    writer=csv.writer(f);writer.writerow(['ID','名称','分类','X','Y','宽','高','可见部分待补全','PNG'])
    for row in rows:writer.writerow([row['id'],row['name'],row['group'],*row['box'],row['partial'],row['png']])
partial=[r for r in rows if r['partial']];(O/'原图遮挡待补全清单.md').write_text('这些道具只含原图可见部分；原图遮挡或画面边缘截断的结构尚未补绘。\n\n'+'\n'.join('- '+f'{r["index"]:03d} '+r['name'] for r in partial)+'\n',encoding='utf-8')
check=dict(passed=True,canvas=[W,H],originalCanvas=[N,N],sourceScale=W/N,propLayers=len(rows),partialLayers=len(partial),categories=dict(collections.Counter(r['group'] for r in rows)),backgroundPixelParity=True,sourcePixelCutouts=pixel_parity,PSDPixelParity=PSDpixelparity,authoredCoordinatesVerified=len(rows),individualCutoutResize=False,projectRuntimeModified=False,hiddenPartsRedrawn=False,psd=path.relative_to(R).as_posix(),psdSHA256=sha(path),sourceSHA256={n:sha(O/n) for n in ['图1_堆叠原图.png','图2_空场景原图.png','图1_堆叠2000.png','图2_空场景2000.png']});write(O/'切图校验.json',check)
print(json.dumps(check,ensure_ascii=True),flush=True)
