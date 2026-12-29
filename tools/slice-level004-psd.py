"""Native scene cutouts on a single uniformly enlarged 2000x2000 source canvas."""
from pathlib import Path
import collections,csv,hashlib,json,math,runpy,sys
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[1];sys.path.append(str(R/'.tmp/ui_psd_libs'))
from psd_tools import PSDImage
from psd_tools.api.layers import Group,PixelLayer
O=R/'outputs/Level004_雨夜厨房_原图分层PSD';W=H=2000;N=1254
S=Image.open(O/'图2_堆叠2000.png').convert('RGB');BG=Image.open(O/'图1_空场景2000.png').convert('RGB')
assert S.size==BG.size==(W,H)
source=np.array(Image.open(O/'图2_堆叠原图.png').convert('RGB'));background=np.array(Image.open(O/'图1_空场景原图.png').convert('RGB'))
plans=runpy.run_path(str(R/'tools/level004-cut-plan.py'))['PLANS'];path=O/'Level004_雨夜厨房_2000原尺寸分层.psd'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
if path.exists():
    previous=json.loads((O/'切图校验.json').read_text(encoding='utf-8'))
    assert sha(path)==previous['psdSHA256'],'User PSD changed; preserve it and import the edited document instead.'
def mask(outline,holes=(),lines=()):
    image=Image.new('L',(N*3,N*3));draw=ImageDraw.Draw(image);points=lambda pp:[(round(x*3),round(y*3)) for x,y in pp]
    draw.polygon(points(outline),fill=255)
    for hole in holes:draw.polygon(points(hole),fill=0)
    for line,width in lines:draw.line(points(line),fill=255,width=round(width*3),joint='curve')
    a=np.array(image.resize((N,N),Image.Resampling.LANCZOS));a[a<24]=0;return a
fixed=np.zeros((N,N),np.uint8)
for outline in ['354,350 373,347 382,357 390,379 387,399 375,410 359,407 350,395 349,376',
                '400,345 419,333 442,345 442,384 422,400 400,388',
                '946,402 953,396 968,391 984,394 995,404 1002,408 998,419 992,433 974,439 957,432 950,417']:
    fixed=np.maximum(fixed,mask([tuple(map(float,p.split(','))) for p in outline.split()]))
yy,xx=np.indices((N,N));green=(source[:,:,1]>source[:,:,0]*.86)&(source[:,:,1]>source[:,:,2]*1.2)&(xx<122)&(yy>884)&(yy<1070)
contours,_=cv2.findContours(np.uint8(green),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
for contour in contours:
    if cv2.contourArea(contour)>55:cv2.drawContours(fixed,[contour],-1,255,-1)
masks=[];rows=[]
for i,plan in enumerate(plans,1):
    alpha=mask(plan['points'],plan['holes'],plan['lines']);bbox=Image.fromarray(alpha).getbbox();assert bbox,plan['name']
    x,y,right,bottom=bbox;x=max(0,x-3);y=max(0,y-3);right=min(N,right+3);bottom=min(N,bottom+3)
    if plan['refine'] and not plan['lines']:
        prior=alpha[y:bottom,x:right]>90;distance=cv2.distanceTransform(np.uint8(prior),cv2.DIST_L2,3)
        gc=np.full(prior.shape,cv2.GC_BGD,np.uint8);gc[prior]=cv2.GC_PR_FGD;gc[distance>3]=cv2.GC_FGD
        if np.count_nonzero(gc==cv2.GC_FGD)>5:
            try:
                cv2.grabCut(source[y:bottom,x:right,::-1].copy(),gc,None,np.zeros((1,65)),np.zeros((1,65)),2,cv2.GC_INIT_WITH_MASK)
                keep=np.float32((gc==cv2.GC_FGD)|(gc==cv2.GC_PR_FGD));part=np.uint8(cv2.GaussianBlur(keep,(3,3),.4)*255);part[part<24]=0
                alpha[y:bottom,x:right]=np.minimum(alpha[y:bottom,x:right],part)
            except cv2.error:pass
    n=int(np.count_nonzero((alpha>0)&(fixed>200)));alpha[fixed>200]=0
    assert np.count_nonzero(alpha)>4,(i,plan['name'],'empty after fixed-foreground exclusion')
    masks.append(alpha);rows.append(dict(index=i,id=f'level004-{i:03d}',name=plan['name'],group=plan['group'],role='furniture' if plan['group']=='固定家具' else 'item',partial=plan['partial'] or n>10,fixedPixelsExcluded=n))
higher=np.zeros((N,N),np.uint8)
for i in range(len(rows)-1,-1,-1):
    original=masks[i].copy();hidden=higher>200;n=int(np.count_nonzero((original>0)&hidden));masks[i][hidden]=0
    rows[i].update(occludedPixelsExcluded=n,partial=rows[i]['partial'] or n>10);higher=np.maximum(higher,original)
canvas=BG.convert('RGBA');coverage=np.zeros((N,N),np.uint8);expected=set()
for row,alpha in zip(rows,masks):
    coverage=np.maximum(coverage,alpha)
    # Resize the full mask on the common canvas, never each cutout independently.
    enlarged=Image.fromarray(alpha).resize((W,H),Image.Resampling.LANCZOS);bbox=enlarged.getbbox()
    assert bbox,(row['name'],'fully occluded')
    x,y,right,bottom=bbox;image=S.crop(bbox).convert('RGBA');image.putalpha(enlarged.crop(bbox))
    folder=O/'透明PNG'/row['group'];folder.mkdir(parents=True,exist_ok=True);png=folder/f'{row["index"]:03d}_{row["name"]}.png';image.save(png,optimize=True);expected.add(png.resolve())
    row.update(box=[x,y,right-x,bottom-y],png=png.relative_to(R).as_posix(),image=image,visiblePixels=int(np.count_nonzero(np.array(image.getchannel('A')))))
    canvas.alpha_composite(image,(x,y))
exportroot=(O/'透明PNG').resolve()
for png in exportroot.rglob('*.png'):
    if png.resolve() not in expected:assert png.resolve().is_relative_to(exportroot);png.unlink()
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',15)
for group in dict.fromkeys(row['group'] for row in rows):
    selected=[row for row in rows if row['group']==group];board=Image.new('RGB',(1500,math.ceil(len(selected)/5)*235),(231,236,241));draw=ImageDraw.Draw(board)
    for j,row in enumerate(selected):
        im=row['image'].copy();im.thumbnail((270,180));x=j%5*300;y=j//5*235;board.paste(im,(x+(300-im.width)//2,y+(180-im.height)//2),im)
        draw.text((x+5,y+188),f'{row["index"]:03d} '+row['name'][:16],font=font,fill=(20,30,40));draw.text((x+5,y+210),'可见部分／待补全' if row['partial'] else '原图独立切片',font=font,fill=(140,65,40) if row['partial'] else (60,80,85))
    board.save(O/(group+'_切图检查.png'))
loc=S.copy();draw=ImageDraw.Draw(loc)
for row in rows:
    x,y,w,h=row['box'];draw.rectangle((x,y,x+w,y+h),outline=(245,100,60));draw.text((x,y),str(row['index']),font=font,fill=(255,255,190),stroke_width=1,stroke_fill=(0,0,0))
loc.save(O/'全部物件编号定位.png')
diagnostic=source.copy();diagnostic[coverage>0]=diagnostic[coverage>0]*.4+np.array([40,205,85])*.6
delta=np.max(np.abs(source.astype(int)-background.astype(int)),axis=2);miss=(coverage==0)&(delta>65)&(fixed<200);diagnostic[miss]=diagnostic[miss]*.4+np.array([235,40,30])*.6
Image.fromarray(diagnostic).save(O/'内部检查_绿色已切红色差异.png')
psd=PSDImage.new('RGB',(W,H));PixelLayer.frompil(BG,psd,name='00_图1固定背景_2000完整保留')
foreground=Group.new(psd,'20_图2新增物件_2000原位置');groups={}
for row in rows:
    if row['group'] not in groups:groups[row['group']]=Group.new(foreground,row['group'])
    PixelLayer.frompil(row['image'],groups[row['group']],name=f'{row["index"]:03d}_{row["name"]}'+('__可见部分_待补全' if row['partial'] else ''),left=row['box'][0],top=row['box'][1])
reference=Group.new(psd,'99_堆叠原图对照_隐藏');reference.visible=False;PixelLayer.frompil(S,reference,name='图2_2000整体等比放大对照')
for layer in psd.descendants():layer.name=layer.name
psd.save(path);opened=PSDImage.open(path);opened.composite(ignore_preview=True).convert('RGB').save(O/'PSD默认拼回预览.png')
for layer in opened:
    if layer.name.startswith(('20_','99_')):layer.visible=False
empty=opened.composite(ignore_preview=True).convert('RGB');assert np.array_equal(np.array(empty),np.array(BG));empty.save(O/'关闭物件背景校验.png')
manifest=dict(canvas=[W,H],originalCanvas=[N,N],uniformSourceScale=W/N,sourceForeground='图2_堆叠2000.png',sourceBackground='图1_空场景2000.png',backgroundUnmodifiedAfterUniformResize=True,hiddenPartsReconstructed=False,rows=[{k:v for k,v in row.items() if k!='image'} for row in rows])
(O/'图层坐标与切图清单.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
with (O/'2000图层坐标清单.csv').open('w',encoding='utf-8-sig',newline='') as f:
    writer=csv.writer(f);writer.writerow(['ID','名称','分类','X','Y','宽','高','可见部分待补全','PNG'])
    for row in rows:writer.writerow([row['id'],row['name'],row['group'],*row['box'],row['partial'],row['png']])
partial=[row for row in rows if row['partial']]
(O/'原图遮挡待补全清单.md').write_text('以下图层仅含原图可见部分，未补画隐藏表面：\n\n'+'\n'.join('- '+f'{r["index"]:03d} '+r['name'] for r in partial)+'\n',encoding='utf-8')
collectibles=[row for row in rows if row['role']=='item']
report=dict(passed=True,canvas=[W,H],originalCanvas=[N,N],sourceScale=W/N,visibleObjectLayers=len(rows),collectibleLayers=len(collectibles),fixedFurnitureLayers=len(rows)-len(collectibles),partialLayers=sum(row['partial'] for row in collectibles),categories=dict(collections.Counter(row['group'] for row in collectibles)),backgroundPixelParity=True,sourcePixelCutouts=True,individualCutoutResize=False,psd=path.relative_to(R).as_posix(),psdSHA256=sha(path),sourceSHA256={name:sha(O/name) for name in ['图1_空场景原图.png','图2_堆叠原图.png','图1_空场景2000.png','图2_堆叠2000.png']})
(O/'切图校验.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(O/'交付说明.md').write_text(f'第四关雨夜厨房：2000原尺寸切图\n\n两幅1254原图先整体等比放大至2000×2000，再按统一画布采样切片。图一为空场景背景，图二为堆叠道具来源。道具{len(collectibles)}层、分7类，另有固定家具{len(rows)-len(collectibles)}层。保留原图可见RGB、位置和相对尺寸。\n\n{len(partial)}个图层涉及遮挡，名称及清单保留“可见部分／待补全”标记，本阶段未重绘隐藏表面。两张输入的共同场景存在色彩和细节差异，因此采用图一底图的拼回不等于图二整体逐像素一致。\n\nPSD包含固定背景、新增物件与默认隐藏的堆叠原图对照。CSV采用左上原点，X向右、Y向下；坐标与宽高均为2000画布像素。\n',encoding='utf-8')
print(json.dumps(report,ensure_ascii=False),flush=True)
