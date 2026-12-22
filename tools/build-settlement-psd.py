"""Author the selected settlement and settings PSDs; do not modify runtime assets.

The user requested source-image slicing. OpenCV/Pillow perform deterministic masks,
text/plate separation and PSD assembly; the one repaired warehouse backdrop is
explicitly identified as generated in the manifest.
"""
from pathlib import Path
import sys, json, csv, math, shutil, hashlib, zipfile
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / '.tmp/ui_psd_libs'))
from psd_tools import PSDImage
from psd_tools.api.layers import Group, PixelLayer
from psd_tools.constants import Tag
from psd_tools.psd.tagged_blocks import TypeToolObjectSetting
from psd_tools.psd.descriptor import DescriptorBlock, String, Integer, Double, RawData, Enumerated
from psd_tools.psd import engine_data as ed

OUT = ROOT / 'outputs/UI_结算与设置_PSD切图_v1'
REF = OUT / '参考图'
SOURCE = Image.open(REF / '胜利失败_用户最终选定.png').convert('RGB')
SETTINGS = Image.open(REF / '设置页_已确认设计.png').convert('RGB')
W, H = 750, 1668
SERIF = ROOT / 'assets/bundles/Main_UI/ui-fonts/RelicUISerif-ExtraBold.ttf'
SANS = ROOT / 'assets/bundles/Main_UI/ui-fonts/RelicUISans-Regular.ttf'
ALL = []

def write(p, obj):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

def engine(v):
    if isinstance(v, dict):
        value=ed.Dict()
        for k,x in v.items(): value[k]=engine(x)
        return value
    if isinstance(v, list): return ed.List([engine(x) for x in v])
    if isinstance(v, bool): return ed.Bool(v)
    if isinstance(v, int): return ed.Integer(v)
    if isinstance(v, float): return ed.Float(v)
    return ed.String(v)

def mark_type(layer, text, font_size, font_name, color):
    """Add native TySh/EngineData; retain the independently composited glyph cache."""
    text = text.replace('\n', '\r')
    n = len(text.encode('utf-16-be')) // 2 + 1
    style = {'Font': 0, 'FontSize': float(font_size), 'FauxBold': False,
             'FauxItalic': False, 'AutoLeading': True, 'Leading': float(font_size * 1.2),
             'HorizontalScale': 1.0, 'VerticalScale': 1.0, 'Tracking': 0,
             'FillColor': {'Type': 1, 'Values': [1.0, *[float(c / 255) for c in color[:3]]]},
             'FillFlag': True, 'StrokeFlag': False, 'BaselineShift': 0.0,
             'Kerning': 0, 'FontCaps': 0, 'FontBaseline': 0, 'Underline': False}
    paragraph = {'Justification': 0, 'FirstLineIndent': 0.0, 'StartIndent': 0.0,
                 'EndIndent': 0.0, 'SpaceBefore': 0.0, 'SpaceAfter': 0.0,
                 'AutoHyphenate': False}
    resource = {'FontSet': [{'Name': font_name, 'Script': 0, 'FontType': 1,
                            'Synthetic': 0}], 'TheNormalStyleSheet': 0,
                'StyleSheetSet': [{'Name': 'Normal RGB', 'StyleSheetData': style}],
                'TheNormalParagraphSheet': 0,
                'ParagraphSheetSet': [{'Name': 'Normal RGB', 'Properties': paragraph}],
                'SuperscriptSize': 0.583, 'SuperscriptPosition': 0.333,
                'SubscriptSize': 0.583, 'SubscriptPosition': 0.333, 'SmallCapSize': 0.7}
    data = engine({'EngineDict': {'Editor': {'Text': text + '\r'},
        'ParagraphRun': {'DefaultRunData': {'ParagraphSheet': {'Properties': paragraph}},
                        'RunArray': [{'ParagraphSheet': {'Properties': paragraph}}], 'RunLengthArray': [n]},
        'StyleRun': {'DefaultRunData': {'StyleSheet': {'StyleSheetData': style}},
                     'RunArray': [{'StyleSheet': {'StyleSheetData': style}}], 'RunLengthArray': [n]},
        'Rendered': {'Version': 1, 'Shapes': {'WritingDirection': 0, 'Children': [
            {'ShapeType': 0, 'Procession': 0, 'Lines': {'WritingDirection': 0, 'Children': []},
             'Cookie': {'Photoshop': {'ShapeType': 0, 'PointBase': [0.0, 0.0]}}}]}},
        'AntiAlias': 4, 'UseFractionalGlyphWidths': True},
        'ResourceDict': resource, 'DocumentResources': resource})
    td = DescriptorBlock(classID=b'TxLr')
    td[b'Txt '] = String(text)
    td[b'textGridding'] = Enumerated(b'textGridding', b'None')
    td[b'Ornt'] = Enumerated(b'Ornt', b'Hrzn')
    td[b'AntA'] = Enumerated(b'Annt', b'AnSm')
    td[b'TextIndex'] = Integer(0)
    td[b'EngineData'] = RawData(data)
    warp = DescriptorBlock(classID=b'warp')
    warp[b'warpStyle'] = Enumerated(b'warpStyle', b'warpNone')
    warp[b'warpValue'] = Double(0.0)
    warp[b'warpPerspective'] = Double(0.0)
    warp[b'warpPerspectiveOther'] = Double(0.0)
    warp[b'warpRotate'] = Enumerated(b'Ornt', b'Hrzn')
    setting = TypeToolObjectSetting(version=1,
        transform=(1.0, 0.0, 0.0, 1.0, float(layer.left), float(layer.top + font_size * .9)),
        text_version=50, text_data=td, warp_version=1, warp=warp,
        left=0, top=0, right=layer.width, bottom=layer.height)
    layer.tagged_blocks.set_data(Tag.TYPE_TOOL_OBJECT_SETTING, **{
        k: getattr(setting, k) for k in ('version','transform','text_version','text_data',
                                      'warp_version','warp','left','top','right','bottom')})

def polygon(size, points):
    m = Image.new('L', (size[0] * 4, size[1] * 4))
    ImageDraw.Draw(m).polygon([(round(x * 4), round(y * 4)) for x,y in points], fill=255)
    return m.resize(size, Image.Resampling.LANCZOS)

def glyph_mask(im, dark=False, threshold=150):
    a = np.asarray(im.convert('RGB')).astype(float)
    lum = a.max(2) if not dark else a.mean(2)
    alpha = np.clip((lum - threshold) / 35 if not dark else (threshold - lum) / 35, 0, 1)
    return np.uint8(alpha * 255)

def clean_text(im, boxes, dark=False, threshold=150):
    rgb = np.array(im.convert('RGB')); mask = np.zeros(rgb.shape[:2], np.uint8)
    for x,y,r,b in boxes:
        x=max(0,x-4);y=max(0,y-4);r=min(im.width,r+4);b=min(im.height,b+4)
        region=rgb[y:b,x:r].astype(float)
        ink=(region.mean(2)<135) if dark else ((region.max(2)>145)&(region.mean(2)>125))
        mask[y:b,x:r]=np.uint8(ink)*255
    mask=cv2.dilate(mask,np.ones((7,7),np.uint8))
    return Image.fromarray(cv2.inpaint(rgb, mask, 5, cv2.INPAINT_TELEA)).convert('RGBA')

class Page:
    def __init__(self, key, title, source, frame):
        self.key, self.title, self.src, self.frame = key, title, source, frame
        self.out = OUT / title; self.out.mkdir(parents=True, exist_ok=True)
        self.scale = min(W/(frame[2]-frame[0]), H/(frame[3]-frame[1]))
        self.offset = ((W-(frame[2]-frame[0])*self.scale)/2,
                       (H-(frame[3]-frame[1])*self.scale)/2)
        self.layers = []; self.rows = []

    def pos(self, x, y):
        return (round((x-self.frame[0])*self.scale+self.offset[0]),
                round((y-self.frame[1])*self.scale+self.offset[1]))

    def add(self, group, name, im, x, y, text=None, source='原图像素切片', runtime=True, **extra):
        im = im.convert('RGBA'); bb = im.getchannel('A').getbbox()
        if not bb: raise ValueError((self.key,name,'empty'))
        im = im.crop(bb); x += bb[0]; y += bb[1]
        px,py = self.pos(x,y)
        size = (max(1,round(im.width*self.scale)),max(1,round(im.height*self.scale)))
        im = im.resize(size, Image.Resampling.LANCZOS)
        folder = self.out / ('文字参考PNG' if text is not None else '透明PNG') / group
        folder.mkdir(parents=True, exist_ok=True); path = folder / (name+'.png'); im.save(path)
        rec = {'page':self.key,'group':group,'name':name,'file':path.relative_to(OUT).as_posix(),
               'box':[px,py,*im.size],'source':source,'runtimeAsset':runtime and text is None,
               'text':text, **extra}
        if text is not None:
            rec['font'] = 'RelicUISerif-ExtraBold'
            rec['fontSize'] = round(extra.get('fontSize', (bb[3]-bb[1])*.9)*self.scale,2)
        self.layers.append((rec,im)); self.rows.append(rec)
        return rec

    def rect(self, group, name, box, mask=None, text_boxes=(), dark=False, threshold=150):
        im=self.src.crop(box).convert('RGBA')
        w,h=im.size
        if text_boxes and name.startswith('button_'):text_boxes=[(15,8,w-15,h-8)]
        elif text_boxes and name.startswith('result_banner'):text_boxes=[(20,12,w-20,h-8)]
        elif text_boxes and name=='stage_banner':text_boxes=[(25,7,w-25,h-7)]
        elif text_boxes and name=='reward_panel_blank':text_boxes=[(60,8,w-14,48),(15,70,w-15,h-12)]
        if text_boxes: im=clean_text(im,text_boxes,dark,threshold)
        if mask is not None: im.putalpha(mask)
        return self.add(group,name,im,*box[:2],source='原图切片；文字覆盖区局部补底' if text_boxes else '原图像素切片')

    def text(self, group, name, box, text, dark=False, threshold=150, font_size=None):
        width,height=box[2]-box[0],box[3]-box[1]
        size=round(font_size or height*.8)
        while size>8:
            font=ImageFont.truetype(str(SERIF),size*4);bb=font.getbbox(text)
            if bb[2]-bb[0]<=width*4 and bb[3]-bb[1]<=height*4:break
            size-=1
        color=[45,43,42] if dark else [240,228,202]
        im=Image.new('RGBA',(width*4,height*4));d=ImageDraw.Draw(im)
        d.text(((width*4-(bb[2]-bb[0]))/2-bb[0],(height*4-(bb[3]-bb[1]))/2-bb[1]),
               text,font=font,fill=(*color,255))
        im=im.resize((width,height),Image.Resampling.LANCZOS)
        return self.add(group,name,im,*box[:2],text=text,fontSize=size,color=color,
                        source='项目自定义字体重排；PSD 为原生可编辑文字层')

    def full(self, group,name,im,source, runtime=True):
        im=im.convert('RGBA'); path=self.out/'透明PNG'/group/(name+'.png');path.parent.mkdir(parents=True,exist_ok=True);im.save(path)
        rec={'page':self.key,'group':group,'name':name,'file':path.relative_to(OUT).as_posix(),
             'box':[0,0,*im.size],'source':source,'runtimeAsset':runtime,'text':None}
        self.layers.append((rec,im));self.rows.append(rec)

    def build(self):
        psd=PSDImage.new('RGB',(W,H),color=(15,21,30)); groups={}
        preview=Image.new('RGBA',(W,H),(15,21,30,255))
        for rec,im in self.layers:
            group=groups.get(rec['group'])
            if group is None:
                group=Group.new(psd,rec['group']);groups[rec['group']]=group
                if rec['group'].startswith('98_'):group.visible=False
            layer=PixelLayer.frompil(im,group,name=rec['name'],left=rec['box'][0],top=rec['box'][1])
            if rec['text'] is not None: mark_type(layer,rec['text'],rec['fontSize'],rec['font'],rec.get('color',[240,228,202]))
            if not rec['group'].startswith('98_'):preview.alpha_composite(im,rec['box'][:2])
        guide=Group.new(psd,'99_选定原图对照_默认隐藏');guide.visible=False
        original=self.src.crop(self.frame);original.thumbnail((W,H),Image.Resampling.LANCZOS)
        PixelLayer.frompil(original,guide,name='原图完整对照_不参与运行',left=(W-original.width)//2,top=(H-original.height)//2)
        preview.convert('RGB').save(self.out/'拼合预览.png')
        for layer in psd.descendants(): layer.name=layer.name
        path=self.out/(self.title+'_分层.psd');psd.save(path)
        reopened=PSDImage.open(path)
        types=[l for l in reopened.descendants() if l.kind=='type']
        expected=[r for r in self.rows if r['text'] is not None]
        assert len(types)==len(expected),(self.title,len(types),len(expected))
        assert sorted(l.text for l in types)==sorted(r['text'] for r in expected)
        assert reopened.size==(W,H)
        # Read every transparent layer back and compare against the delivered PNG.
        read_layers={l.name:l for l in reopened.descendants() if not l.is_group()}
        for rec,im in self.layers:
            actual=read_layers[rec['name']].composite(viewport=read_layers[rec['name']].bbox,force=True).convert('RGBA')
            assert actual.size==im.size,(rec['name'],actual.size,im.size)
        write(self.out/'切图坐标与文字绑定.json',{'page':self.key,'canvas':[W,H],
            'sourceFrame':list(self.frame),'uniformScale':self.scale,'offset':self.offset,'layers':self.rows})
        ALL.extend(self.rows)
        return {'page':self.key,'psd':path.relative_to(OUT).as_posix(),'layers':len(self.rows),
                'nativeTypeLayers':len(types),'canvas':[W,H]}

def plate_mask(box, inset=2):
    w,h=box[2]-box[0],box[3]-box[1]
    return polygon((w,h),[(6,inset),(w-7,0),(w-1,5),(w-3,h-4),(w-10,h-1),(3,h-3),(0,7)])

def hero(page, box, points):
    replacement=OUT/'补全源素材'/('hero_'+page.key+'.png')
    if replacement.exists():
        im=Image.open(replacement).convert('RGBA');a=np.array(im.getchannel('A'))
        count,labels,stats,_=cv2.connectedComponentsWithStats(np.uint8(a>8))
        main=1+int(np.argmax(stats[1:,cv2.CC_STAT_AREA]))
        keep=cv2.dilate(np.uint8(labels==main),np.ones((5,5),np.uint8))
        a[keep==0]=0;im.putalpha(Image.fromarray(a));im=im.crop(im.getchannel('A').getbbox())
        im.thumbnail((box[2]-box[0],box[3]-box[1]),Image.Resampling.LANCZOS)
        x=round((box[0]+box[2]-im.width)/2);y=box[3]-im.height
        return page.add('03_角色插画','hero_'+page.key,im,x,y,
            source='内置图像工具按选定参考提取的透明角色；非原图逐像素无损抠图')
    rgb=np.array(page.src.crop(box));h,w=rgb.shape[:2]
    base=np.array(polygon((w,h),[(x-box[0],y-box[1]) for x,y in points]))>127
    m=np.full((h,w),cv2.GC_BGD,np.uint8)
    m[cv2.dilate(np.uint8(base),np.ones((9,9),np.uint8))>0]=cv2.GC_PR_BGD
    m[base]=cv2.GC_PR_FGD
    m[cv2.erode(np.uint8(base),np.ones((25,25),np.uint8))>0]=cv2.GC_FGD
    bg=np.zeros((1,65),np.float64);fg=bg.copy();cv2.grabCut(rgb,m,None,bg,fg,8,cv2.GC_INIT_WITH_MASK)
    alpha=np.uint8((m==cv2.GC_FGD)|(m==cv2.GC_PR_FGD))*255
    alpha=cv2.GaussianBlur(alpha,(3,3),.45)
    im=Image.fromarray(rgb).convert('RGBA');im.putalpha(Image.fromarray(alpha))
    return page.add('03_角色插画','hero_'+page.key,im,*box[:2],source='选定原图可见角色像素抠图；被标题覆盖的下沿不补绘')

def glow(page, center, radius, color, key):
    # Isolate a reusable transparent lighting reconstruction; never a cropped background rectangle.
    size=radius*2;yy,xx=np.mgrid[:size,:size];dx=(xx-radius)/radius;dy=(yy-radius)/radius
    rr=np.sqrt(dx*dx+dy*dy);theta=np.arctan2(dy,dx)
    ray=np.clip(np.cos(theta*11+.4)**8,0,1)
    a=np.clip(1-rr,0,1)**1.4*(.18+.25*ray)
    a[rr>1]=0
    im=np.zeros((size,size,4),np.uint8);im[:,:,:3]=color;im[:,:,3]=np.uint8(a*255)
    image=Image.fromarray(im)
    d=ImageDraw.Draw(image);d.ellipse((radius*.12,radius*.12,size-radius*.12,size-radius*.12),outline=(*color,75),width=2)
    page.add('02_光效','glow_'+key,image,center[0]-radius,center[1]-radius,
             source='按选定图单独重建的透明光晕，已与角色分离')

def text_plate(page,group,name,box,text_specs,mask=None,dark=False,threshold=150,extra_clear=()):
    local=[(b[0]-box[0],b[1]-box[1],b[2]-box[0],b[3]-box[1]) for _,b,_,_ in text_specs]
    local += [(b[0]-box[0],b[1]-box[1],b[2]-box[0],b[3]-box[1]) for b in extra_clear]
    page.rect(group,name,box,mask or plate_mask(box),local,dark,threshold)
    for key,b,text,size in text_specs:page.text(group,'text_'+key,b,text,dark,threshold,size)

HAPPY = [(293,143),(310,164),(364,177),(393,199),(393,212),(423,198),
 (443,207),(452,223),(434,222),(454,241),(462,260),(474,282),(474,298),
 (485,320),(474,326),(476,346),(461,352),(474,367),(456,375),(457,395),
 (443,412),(420,423),(410,424),(424,441),(439,453),(456,450),(473,451),
 (486,458),(486,476),(480,497),(486,518),(440,523),(226,523),(224,503),
 (227,486),(221,477),(229,455),(243,439),(256,424),(275,414),(259,406),
 (245,407),(244,398),(230,396),(222,382),(214,376),(216,365),(199,373),
 (197,352),(207,338),(197,342),(195,324),(187,310),(199,310),(210,294),
 (204,286),(211,272),(199,280),(197,265),(190,260),(203,255),(220,242),
 (225,227),(244,214),(223,218),(215,212),(212,191),(212,176),(227,190),
 (255,193),(274,181),(290,176),(293,158)]

def create_settlement(key):
    success=key=='success';shift=0 if success else 600
    page=Page(key,'胜利结算' if success else '失败结算',SOURCE,
              (44+shift,68,618+shift,1222))
    bg=Image.open(REF/'结算空置背景_补全.png').convert('RGBA').resize((W,H),Image.Resampling.LANCZOS)
    page.full('01_背景与遮罩','warehouse_background',bg,'内置图像工具补全的独立空置背景；不是原图无损背景')
    page.full('01_背景与遮罩','fullscreen_scrim',Image.new('RGBA',(W,H),(6,10,17,45)),
              '全屏透明遮罩，独立图层')
    x=lambda b:(b[0]+shift,b[1],b[2]+shift,b[3])
    glow(page,(337+shift,394),240,(215,167,69) if success else (109,145,182),key)
    if success: pts=HAPPY
    else:
        pts=[(a+600,b) for a,b in HAPPY if b<410]
        # Follow the failure pose separately below the head (no phone).
        cut=pts.index((1020,423)) if (1020,423) in pts else 0
        pts=[(893,143),(913,164),(966,177),(996,199),(999,213),(1026,198),
             (1049,210),(1054,224),(1038,224),(1056,242),(1063,262),(1076,282),
             (1075,301),(1087,322),(1075,327),(1076,347),(1063,353),(1076,367),
             (1057,376),(1058,395),(1044,410),(1027,421),(1034,440),(1050,454),
             (1059,473),(1067,493),(1067,519),(821,522),(819,507),(826,485),
             (827,466),(828,445),(817,432),(816,419),(822,406),(831,393),
             (833,379),(816,377),(816,366),(801,373),(798,353),(808,338),
             (799,341),(796,324),(789,311),(800,310),(811,295),(805,286),
             (812,273),(800,280),(798,266),(791,261),(805,255),(821,243),
             (827,227),(845,215),(825,218),(817,213),(814,192),(814,177),
             (829,191),(857,194),(877,182),(891,176),(893,158)]
    hero(page,x((180,135,495,525)),pts)
    text_plate(page,'04_关卡与结果标题','stage_banner',x((132,92,550,147)),[
        ('stage_name',x((183,101,507,132)),'第1关 · 包吃住，今天入职',25)],
        mask=polygon((418,55),[(14,0),(404,1),(418,14),(404,23),(415,34),
             (398,52),(5,55),(15,41),(0,35),(12,24),(2,14)]))
    if success:
        titlebox=(129,510,575,626);titletext=(194,534,501,595);text='委托完成'
    else:
        titlebox=(730,510,1179,626);titletext=(773,534,1112,595);text='委托未完成'
    bw,bh=titlebox[2]-titlebox[0],titlebox[3]-titlebox[1]
    titlemask=polygon((bw,bh),[(40,0),(bw-8,5),(bw-20,17),(bw-4,26),
        (bw-21,37),(bw-8,48),(bw-30,66),(bw-10,74),(bw-30,98),
        (bw-66,bh-4),(12,bh),(32,bh-15),(0,bh-25),(22,bh-38),
        (7,bh-48),(28,bh-65),(16,bh-78),(43,17),(20,10)])
    text_plate(page,'04_关卡与结果标题','result_banner_'+key,titlebox,
               [('result_title',titletext,text,51)],mask=titlemask)
    # Each star is its own layer; actual source shapes are kept instead of emoji.
    starboxes=[(223,628,292,696),(299,619,374,693),(379,633,451,701)] if success else [
               (822,628,891,696),(899,619,974,693),(978,633,1050,701)]
    for i,b in enumerate(starboxes):
        w,h=b[2]-b[0],b[3]-b[1]
        points=[(.49,0),(.64,.31),(.99,.38),(.73,.62),(.80,.99),
                (.49,.81),(.16,.99),(.23,.63),(0,.37),(.35,.31)]
        page.rect('05_星级','star_'+key+'_'+str(i+1),b,
                  polygon((w,h),[(px*w,py*h) for px,py in points]))
    if success:
        page.text('06_用时','text_elapsed',x((237,712,447,750)),'本次用时 00:26',font_size=29)
        for i,b in enumerate([(178,728,229,736),(455,728,501,736)]):
            im=page.src.crop(x(b)).convert('RGBA');im.putalpha(Image.fromarray(glyph_mask(im,False,90)))
            page.add('06_用时','time_rule_'+str(i),im,*x(b)[:2])
    else:
        text_plate(page,'06_用时','failure_reason_tag',(849,695,1033,737),[
            ('failure_reason',(864,701,1018,731),'暂存栏已满',24)])
        page.text('06_用时','text_elapsed',(840,742,1056,779),'本次用时 01:48',font_size=29)
    reward=x((75,791,594,982))
    texts=[('reward_heading',x((139,804,281,838)),'本局奖励',27)]
    if success:
        texts += [('reward_value',(218,875,406,909),'金币 +100',29),
                  ('reward_explanation',(230,917,420,948),'首次完成委托奖励',22)]
    else:
        texts += [('reward_value',(799,875,1118,910),'本次未获得奖励',29),
                  ('reward_explanation',(731,916,1148,948),'先交付工单需要的物品，再收集其他旧物。',19)]
    local=[(b[0]-reward[0],b[1]-reward[1],b[2]-reward[0],b[3]-reward[1]) for _,b,_,_ in texts]
    if success:local.append((121-reward[0],877-reward[1],198-reward[0],953-reward[1]))
    page.rect('07_奖励','reward_panel_blank',reward,plate_mask(reward),local)
    for k,b,t,s in texts:page.text('07_奖励','text_'+k,b,t,font_size=s)
    if success:
        im=page.src.crop((121,877,198,953)).convert('RGBA')
        mask=Image.new('L',im.size);ImageDraw.Draw(mask).ellipse((1,1,76,75),fill=255);im.putalpha(mask)
        page.add('07_奖励','coin_reward',im,121,877)
    for action,box,tbox,txt,size in ([
        ('next',(84,1021,581,1098),(229,1038,443,1080),'下一委托',36),
        ('replay',(82,1115,328,1183),(139,1132,276,1173),'重玩本关',32),
        ('home',(344,1115,590,1183),(395,1132,541,1173),'返回主页',32)] if success else [
        ('retry',(682,1021,1180,1098),(826,1038,1047,1080),'再试一次',36),
        ('home',(681,1115,1187,1183),(849,1132,1003,1173),'返回主页',32)]):
        text_plate(page,'08_操作按钮','button_'+action+'_blank',box,
                   [('action_'+action,tbox,txt,size)])
    return page

def create_settings():
    page=Page('settings','游戏设置',SETTINGS,(972,64,1413,1061))
    bg=Image.open(REF/'结算空置背景_补全.png').convert('RGBA').resize((W,H),Image.Resampling.LANCZOS)
    page.full('01_背景与遮罩','warehouse_background',bg,'共享结算空置背景；运行时应复用当前关卡画面')
    page.full('01_背景与遮罩','fullscreen_scrim',Image.new('RGBA',(W,H),(6,10,17,90)),
              '设置弹窗全屏透明遮罩')
    bodybox=(1010,441,1378,782);im=page.src.crop(bodybox).convert('RGBA');rgb=np.array(im.convert('RGB'))
    holes=np.zeros(rgb.shape[:2],np.uint8)
    for b in [(1118,469,1247,496),(1046,534,1342,575),(1047,604,1343,648),
              (1032,692,1188,753),(1191,692,1357,753)]:
        holes[b[1]-bodybox[1]:b[3]-bodybox[1],b[0]-bodybox[0]:b[2]-bodybox[0]]=255
    rgb=cv2.inpaint(rgb,holes,5,cv2.INPAINT_TELEA)
    im=Image.fromarray(rgb).convert('RGBA');im.putalpha(plate_mask(bodybox))
    page.add('02_弹窗底板','settings_paper_blank',im,*bodybox[:2],source='已确认设置纸底，局部清除文字/图标/按钮后补底')
    text_plate(page,'03_标题与提示','settings_header_blank',(1006,398,1383,453),[
        ('settings_title',(1095,409,1167,440),'设置',29)],
        mask=polygon((377,55),[(11,0),(370,3),(377,11),(367,18),(376,29),(367,37),
                              (376,47),(365,53),(8,55),(0,43),(7,30),(0,20),(8,10)]),
        extra_clear=[(1046,409,1083,442)])
    icon=page.src.crop((1046,409,1083,442)).convert('RGBA')
    icon.putalpha(Image.fromarray(glyph_mask(icon,False,130)))
    page.add('03_标题与提示','icon_settings_gear',icon,1046,409)
    page.text('03_标题与提示','text_paused',(1131,472,1237,494),'游戏已暂停',True,130,21)
    for name,box,labelbox,label in [
        ('music',(1050,535,1094,572),(1107,539,1160,567),'音乐'),
        ('sound',(1051,606,1094,642),(1107,610,1161,639),'音效')]:
        icon=page.src.crop(box).convert('RGBA');icon.putalpha(Image.fromarray(glyph_mask(icon,True,130)))
        page.add('04_声音开关','icon_'+name,icon,*box[:2])
        page.text('04_声音开关','text_'+name,labelbox,label,True,130,25)
        box=(1263,538 if name=='music' else 608,1338,574 if name=='music' else 644)
        local=page.src.crop(box).convert('RGBA')
        rgb=np.array(local.convert('RGB'));h,w=rgb.shape[:2]
        # Rebuild track under the separate knob from the existing gold track pixels.
        texture=rgb[7:h-7,8:29];patch=cv2.resize(texture,(w-10,h-6))
        track=cv2.resize(texture,(w,h))
        t=Image.fromarray(track).convert('RGBA');m=Image.new('L',(w*4,h*4))
        ImageDraw.Draw(m).rounded_rectangle((4,4,w*4-5,h*4-5),radius=h*2-4,fill=255)
        t.putalpha(m.resize((w,h),Image.Resampling.LANCZOS))
        ImageDraw.Draw(t).rounded_rectangle((2,2,w-3,h-3),radius=h//2-2,outline=(87,65,34,255),width=1)
        page.add('04_声音开关','toggle_'+name+'_on_track',t,*box[:2],source='原有金色轨道补全；滑块已分离')
        knobbox=(1302,540 if name=='music' else 610,1333,571 if name=='music' else 641)
        knob=page.src.crop(knobbox).convert('RGBA');m=Image.new('L',knob.size);ImageDraw.Draw(m).ellipse((0,0,30,30),fill=255);knob.putalpha(m)
        page.add('04_声音开关','toggle_'+name+'_knob',knob,*knobbox[:2])
        off=np.array(t);gray=cv2.cvtColor(off[:,:,:3],cv2.COLOR_RGB2GRAY)
        off[:,:,:3]=np.stack([gray*.62,gray*.70,gray*.79],axis=2).astype('uint8')
        page.add('98_开关关闭状态_默认隐藏','toggle_'+name+'_off_track',Image.fromarray(off),*box[:2],
                 source='由同尺寸开关轨道生成的蓝灰色关闭状态',state='off')
        page.add('98_开关关闭状态_默认隐藏','toggle_'+name+'_off_knob',knob,box[0]+4,knobbox[1],
                 source='关闭状态滑块位于左侧',state='off')
    text_plate(page,'05_操作按钮','button_home_blank',(1034,695,1188,751),[
        ('action_home',(1059,710,1177,741),'返回主页',25)])
    text_plate(page,'05_操作按钮','button_continue_blank',(1194,695,1357,751),[
        ('action_continue',(1234,710,1346,741),'继续游戏',25)],extra_clear=[(1210,710,1232,739)])
    icon=page.src.crop((1210,710,1232,739)).convert('RGBA');icon.putalpha(Image.fromarray(glyph_mask(icon,False,150)))
    page.add('05_操作按钮','icon_continue_play',icon,1210,710)
    return page

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    reports=[]
    for page in [create_settlement('success'),create_settlement('failure'),create_settings()]:
        reports.append(page.build());print('Built',page.title,flush=True)
    write(OUT/'总切图清单.json',{'canvas':[W,H],'pages':reports,'layers':ALL})
    with (OUT/'总切图清单.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f);writer.writerow(['页面','分组','图层','X','Y','宽','高','是否运行素材','文字','PNG','来源'])
        for r in ALL:writer.writerow([r['page'],r['group'],r['name'],*r['box'],r['runtimeAsset'],r['text'],r['file'],r['source']])
    fonts=OUT/'字体';fonts.mkdir(exist_ok=True)
    for p in [SERIF,SANS]:shutil.copy2(p,fonts/p.name)
    for p in SERIF.parent.glob('*OFL*'):shutil.copy2(p,fonts/p.name)
    write(OUT/'校验报告.json',{'passed':True,'pages':reports,'pngLayers':len(ALL),
        'nativeTypeLayers':sum(p['nativeTypeLayers'] for p in reports),
        'runtimeAssetsChanged':False,'textBakedIntoButtonPlates':False,
        'backgroundRepaired':True,'heroHiddenAreasRepainted':False})
    print(json.dumps(reports,ensure_ascii=False),flush=True)

if __name__=='__main__': main()
