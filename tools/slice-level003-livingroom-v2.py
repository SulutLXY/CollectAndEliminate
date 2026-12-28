"""Cut the new living-room pair at native resolution, without editing runtime assets."""
from pathlib import Path
import collections,csv,hashlib,json,math,runpy,sys
import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[1];sys.path.append(str(R/'.tmp/ui_psd_libs'))
from psd_tools import PSDImage
from psd_tools.api.layers import Group,PixelLayer
O=R/'outputs/Level003_新版客厅_双图切图';O.mkdir(exist_ok=True)
S=Image.open(O/'图1_堆叠原图.png').convert('RGB');BG=Image.open(O/'图2_固定背景原图.png').convert('RGB')
assert S.size==BG.size==(1254,1254)
source=np.array(S);background=np.array(BG);W,H=S.size
plans=runpy.run_path(str(R/'tools/level003-livingroom-v2-cut-plan.py'))['PLANS']
font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',15)

def points(text):return [tuple(map(float,v.split(','))) for v in text.split()]
def polygon_mask(outline,holes=(),lines=()):
    im=Image.new('L',(W*4,H*4));d=ImageDraw.Draw(im)
    scale=lambda pp:[(round(x*4),round(y*4)) for x,y in pp]
    d.polygon(scale(outline),fill=255)
    for hole in holes:d.polygon(scale(hole),fill=0)
    for pp,width in lines:d.line(scale(pp),fill=255,width=round(width*4),joint='curve')
    alpha=np.array(im.resize((W,H),Image.Resampling.LANCZOS));alpha[alpha<24]=0
    return alpha

# Fixed foreground already present in image 2 must not leak into newly cut props.
fixed=np.zeros((H,W),np.uint8)
green=(source[:,:,1]>source[:,:,0]*.97)&(source[:,:,1]>source[:,:,2]*1.17)
yy,xx=np.indices((H,W));region=(xx<340)&(yy>810)
seeds=np.uint8(green&region);seeds=cv2.morphologyEx(seeds,cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))
contours,_=cv2.findContours(seeds,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
for contour in contours:
    if cv2.contourArea(contour)>70:cv2.drawContours(fixed,[contour],-1,255,-1)
bg_leaves=(background[:,:,1]>background[:,:,0]*.84)&(background[:,:,1]>background[:,:,2]*1.18)&region
bg_contours,_=cv2.findContours(np.uint8(bg_leaves),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
for contour in bg_contours:
    if cv2.contourArea(contour)>200:cv2.drawContours(fixed,[contour],-1,255,-1)
fixed=cv2.dilate(fixed,np.ones((2,2),np.uint8))
for text in [
 '1080,663 1088,647 1104,637 1125,633 1144,638 1162,650 1173,670 1175,680 1162,689 1142,694 1116,693 1091,684 1078,674',
 '1095,921 1110,914 1134,914 1155,921 1170,932 1162,943 1144,949 1116,945 1097,936',
 '301,923 307,909 320,901 338,899 356,905 369,915 373,935 370,968 369,1027 363,1055 355,1066 343,1060 328,1055 313,1043 303,1024',
 '251,922 288,933 315,959 321,997 298,999 258,976',
 '366,973 389,958 426,970 422,1004 378,1023 365,1011',
]:
    fixed=np.maximum(fixed,polygon_mask(points(text)))
f=Image.fromarray(fixed);d=ImageDraw.Draw(f)
for pp,width in [('1125,690 1127,919',6),('244,915 291,936',10),('247,969 247,1052',8),('356,968 356,1101',10),('365,976 449,932',10),('442,945 442,1040',10)]:
    d.line(points(pp),fill=255,width=width,joint='curve')
fixed=np.array(f)

masks=[];rows=[];coarse_coverage=np.zeros((H,W),np.uint8)
for index,plan in enumerate(plans,1):
    alpha=polygon_mask(plan['points'],plan['holes'],plan['lines'])
    coarse_coverage=np.maximum(coarse_coverage,alpha)
    original_alpha=alpha.copy();bounds=Image.fromarray(alpha).getbbox();assert bounds
    x,y,right,bottom=bounds;x=max(0,x-5);y=max(0,y-5);right=min(W,right+5);bottom=min(H,bottom+5)
    if plan['refine'] and not plan['lines']:
        prior=alpha[y:bottom,x:right]>90
        distance=cv2.distanceTransform(np.uint8(prior),cv2.DIST_L2,3)
        gc=np.full(prior.shape,cv2.GC_BGD,np.uint8)
        gc[prior]=cv2.GC_PR_FGD
        gc[distance>7.25]=cv2.GC_FGD
        # Preserve long thin solid shapes even if erosion leaves few seeds.
        if np.count_nonzero(gc==cv2.GC_FGD)>5:
            try:
                cv2.grabCut(source[y:bottom,x:right,::-1].copy(),gc,None,np.zeros((1,65)),np.zeros((1,65)),2,cv2.GC_INIT_WITH_MASK)
                keep=np.uint8((gc==cv2.GC_FGD)|(gc==cv2.GC_PR_FGD))
                refined=cv2.GaussianBlur(keep.astype(float),(3,3),.4)
                part=np.uint8(np.clip(refined*255,0,255));part[part<24]=0
                alpha[y:bottom,x:right]=np.minimum(alpha[y:bottom,x:right],part)
            except cv2.error:
                pass
    # A fixed lamp, chair, scarf and foreground leaves sit in front of loose props.
    fixed_excluded=0
    if index<90:
        fixed_excluded=int(np.count_nonzero((alpha>0)&(fixed>200)))
        alpha[fixed>200]=0
    if plan['name'] in ('左侧头戴耳机','左侧插排含插头电线','右侧充电器及线缆'):
        base=polygon_mask(plan['points'],plan['holes'])
        wire=(original_alpha>0)&(base==0)
        bright=cv2.morphologyEx(source[:,:,1],cv2.MORPH_TOPHAT,np.ones((11,11),np.uint8))
        white=(source[:,:,1]>115)&(source[:,:,2]>95)&(bright>12)
        white=cv2.morphologyEx(np.uint8(white),cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))>0
        near_white=cv2.dilate(np.uint8(white),np.ones((3,3),np.uint8))>0
        alpha[wire&~near_white]=0
    if plan['name']=='前景白色有线耳机':
        white=(source[:,:,1]>132)&(source[:,:,2]>105)&(source[:,:,0]<source[:,:,1]*1.45)
        near=cv2.dilate(np.uint8(white),np.ones((3,3),np.uint8))>0
        alpha[~near]=0
    if plan['name']=='左地面斜放漏盆':
        grey=(source[:,:,0]<145)&(source[:,:,1]<145)&(source[:,:,2]<145)
        interior=((xx-307)/24)**2+((yy-740)/36)**2<1
        holes=np.uint8(grey&interior&(alpha>180));n,lab,stats,_=cv2.connectedComponentsWithStats(holes,8)
        for label in range(1,n):
            if 1<=stats[label,cv2.CC_STAT_AREA]<=40:alpha[lab==label]=0
    if np.count_nonzero(alpha)>4:
        masks.append(alpha)
        rows.append(dict(index=index,id=f'level003-new-{index:03d}',name=plan['name'],group=plan['group'],
                         partial=bool(plan['partial'] or fixed_excluded>8),fixedOccluderPixelsExcluded=fixed_excluded))
    else:
        raise AssertionError(('Empty source cutout',index,plan['name']))

raw_masks=[a.copy() for a in masks];higher=np.zeros((H,W),np.uint8)
occlusion_order=sorted(range(len(rows)),key=lambda i:31.5 if rows[i]['name']=='左侧灰色圆形收纳盒' else i+1)
for index in reversed(occlusion_order):
    hidden=higher>200;n=int(np.count_nonzero((masks[index]>0)&hidden));masks[index][hidden]=0
    rows[index].update(occludedPixelsExcluded=n,partial=rows[index]['partial'] or n>10)
    higher=np.maximum(higher,raw_masks[index])
coverage=np.zeros((H,W),np.uint8);canvas=BG.convert('RGBA');expected_paths=set()
for row,alpha in zip(rows,masks):
    bb=Image.fromarray(alpha).getbbox();assert bb,(row['name'],'occluded completely')
    x,y,right,bottom=bb;image=S.crop(bb).convert('RGBA');image.putalpha(Image.fromarray(alpha[y:bottom,x:right]))
    png=O/'透明PNG'/row['group']/f'{row["index"]:03d}_{row["name"]}.png';png.parent.mkdir(parents=True,exist_ok=True);image.save(png,optimize=True);expected_paths.add(png.resolve())
    pixels=np.array(image);on=pixels[:,:,3]>0;assert np.array_equal(pixels[:,:,:3][on],source[y:bottom,x:right][on])
    row.update(box=[x,y,right-x,bottom-y],png=png.relative_to(R).as_posix(),visiblePixels=int(on.sum()),image=image)
    coverage=np.maximum(coverage,alpha);canvas.alpha_composite(image,(x,y))
export_root=(O/'透明PNG').resolve()
for path in export_root.rglob('*.png'):
    if path.resolve() not in expected_paths:
        assert path.resolve().is_relative_to(export_root);path.unlink()
canvas.convert('RGB').save(O/'图2背景_原位切图拼回.png')
for group in dict.fromkeys(row['group'] for row in rows):
    rr=[row for row in rows if row['group']==group];board=Image.new('RGB',(1500,math.ceil(len(rr)/5)*245),(232,236,240));draw=ImageDraw.Draw(board)
    for j,row in enumerate(rr):
        im=row['image'].copy();im.thumbnail((270,190));x=j%5*300;y=j//5*245
        board.paste(im,(x+(300-im.width)//2,y+(195-im.height)//2),im)
        draw.text((x+5,y+201),f'{row["index"]:03d} '+row['name'][:16],font=font,fill=(20,30,40))
        draw.text((x+5,y+224),'可见部分｜待补全' if row['partial'] else '原图独立切片',font=font,fill=(145,60,40) if row['partial'] else (55,75,65))
    board.save(O/(group+'_切图检查.png'))
location=S.copy();draw=ImageDraw.Draw(location)
for row in rows:
    x,y,w,h=row['box'];draw.rectangle((x,y,x+w,y+h),outline=(240,70,40),width=1);draw.text((x,y),str(row['index']),font=font,fill=(255,255,180),stroke_width=1,stroke_fill=(0,0,0))
location.save(O/'全部物件编号定位.png')
delta=np.max(np.abs(source.astype(int)-background.astype(int)),axis=2)
diagnostic=source.copy();diagnostic[coverage>0]=diagnostic[coverage>0]*.45+np.array([35,205,80])*.55
uncovered=(delta>60)&(coverage==0)&(fixed<200);diagnostic[uncovered]=diagnostic[uncovered]*.45+np.array([235,40,30])*.55
Image.fromarray(diagnostic).save(O/'内部核对_绿色已切红色差异.png')

psd=PSDImage.new('RGB',(W,H));PixelLayer.frompil(BG,psd,name='00_图2固定背景_原像素保留')
foreground=Group.new(psd,'20_图1新增道具_原尺寸原位置');groups={}
for row in rows:
    if row['group'] not in groups:groups[row['group']]=Group.new(foreground,row['group'])
    PixelLayer.frompil(row['image'],groups[row['group']],name=f'{row["index"]:03d}_{row["name"]}'+('__可见部分_待补全' if row['partial'] else ''),left=row['box'][0],top=row['box'][1])
reference=Group.new(psd,'99_堆叠原图对照_默认隐藏');reference.visible=False;PixelLayer.frompil(S,reference,name='图1_原始堆叠对照')
for layer in psd.descendants():layer.name=layer.name
path=O/'Level003_新版客厅_原尺寸分层.psd';psd.save(path)
reopened=PSDImage.open(path);assert reopened.size==(W,H)
reopened.composite(ignore_preview=True).convert('RGB').save(O/'PSD默认拼回预览.png')
for group in reopened:
    if group.name.startswith(('20_','99_')):group.visible=False
assert np.array_equal(np.array(reopened.composite(ignore_preview=True).convert('RGB')),background)
reopened.composite(ignore_preview=True).convert('RGB').save(O/'关闭道具_图2背景校验.png')
partial=[row for row in rows if row['partial']]
manifest=dict(canvas=[W,H],backgroundUnmodified=True,foregroundResized=False,
              foregroundVisibleRGBUnchanged=True,hiddenPartsReconstructed=False,
              sourceForeground='图1_堆叠原图.png',sourceBackground='图2_固定背景原图.png',
              rows=[{k:v for k,v in row.items() if k!='image'} for row in rows])
(O/'图层坐标与切图清单.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
with (O/'原生图层坐标清单.csv').open('w',encoding='utf-8-sig',newline='') as f:
    writer=csv.writer(f);writer.writerow(['ID','名称','分类','X','Y','宽','高','可见部分待补全','PNG'])
    for row in rows:writer.writerow([row['id'],row['name'],row['group'],*row['box'],row['partial'],row['png']])
(O/'遮挡待补全清单.md').write_text('以下切片仅含原图可见部分，未生成被遮挡的表面：\n\n'+'\n'.join(f'- {row["index"]:03d} {row["name"]}' for row in partial)+'\n',encoding='utf-8')
check=dict(passed=True,canvas=[W,H],propLayers=len(rows),partialLayers=len(partial),
           categories=dict(collections.Counter(row['group'] for row in rows)),
           backgroundRGBExactlyRetained=True,foregroundVisibleRGBExactlyRetained=True,
           foregroundResized=False,projectRuntimeModified=False,
           scenePixelMeanDifferenceFromImage1=float(np.abs(np.array(canvas.convert('RGB')).astype(int)-source.astype(int)).mean()),
           sourceSHA256={name:hashlib.sha256((O/name).read_bytes()).hexdigest() for name in ('图1_堆叠原图.png','图2_固定背景原图.png')},psd=path.relative_to(R).as_posix())
(O/'切图校验.json').write_text(json.dumps(check,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(O/'交付说明.md').write_text(f'第三关新版客厅原图切图\n\n原始尺寸1254×1254，背景图二原像素保留。新增道具{len(rows)}个切图片层，分6类，位置和像素尺寸不变。书堆、衣物叠、嵌套餐具与成对物件按逻辑组合切图；耳机、相机、钥匙、工具等独立拆分。\n\n被遮挡的图层已标记“可见部分_待补全”，未生成隐藏部分。图一、图二共有的家具、灯、电视、固定摆件、租赁单和星星杯留在背景，不作为新增收集道具重复切分。两张输入的固定背景本身存在色彩和细节差异，拼回采用图二底图，不宣称与图一整体逐像素一致。\n\n交付透明PNG、原位分层PSD、CSV/JSON坐标、编号定位及检查图。本次只输出切图交付文件，没有替换旧第三关运行资源、预设或配置。\n',encoding='utf-8')
print(json.dumps(check,ensure_ascii=False),flush=True)
